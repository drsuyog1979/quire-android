#!/usr/bin/env python3
"""Helper for the guide CLAUDE-GUIDE.md. It runs inside the Quire container and changes nothing:

    docker exec -i quire python3 /data/claude-tool.py COMMAND

It never prints a password, key or token. Every command ends with OK or with PROBLEM lines.

  settings       what is set up for Claude in this container, and whether the connector runs and can read Quire
  outside URL    the public address, seen from the internet the way Claude sees it
  connected      whether a Claude account is connected to the connector, and when it was last used
  ask            asks Claude one tiny question from inside Quire (uses a little of the Claude plan)
"""
import datetime
import http.client
import ipaddress
import json
import os
import re
import socket
import sqlite3
import ssl
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

PORT = 8106
bad = []


def problem(text):
    bad.append(text)


def get(url, headers=None, data=None, timeout=20):
    """(status, headers, text), also for an answer that is an error; (None, {}, why) for no answer."""
    req = urllib.request.Request(url, headers=headers or {}, data=data)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")
    except (OSError, http.client.HTTPException) as e:
        return None, {}, str(e)


def base_problem(url):
    """Why Claude can't use this as the connector's address, or None."""
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or not u.hostname:
        return "it has to start with https://"
    try:
        port = u.port
    except ValueError:
        return "its port isn't a number"
    if port not in (None, 443):
        return f"it has the port {port}. Claude accepts only addresses without a port (443)"
    if u.path.strip("/") or u.query or u.fragment:
        return "nothing may follow the name: no /mcp and no other path"
    return None


def settings():
    env = os.environ.get
    if not os.path.exists("/app/mcp/server.py"):
        problem("This Quire has no connector inside. Update Quire first.")
    password = env("QUIRE_PASSWORD") or env("QUIRE_KOSYNC_PASSWORD") or ""
    weak = len(password) < 14 or password == "change-me"
    print("Password long enough for the internet:", "no" if weak else "yes")
    if weak:
        problem("Quire's password is too short for an address on the internet. Use four or more random words.")
    mode, off = (env("QUIRE_AI") or "").strip().lower(), env("QUIRE_AI_OFF") or "nothing"
    print("Claude inside Quire:", {"cli": "on, with the Claude subscription", "api": "on, with an API key (paid per use)"}.get(mode, "off"))
    if mode == "cli":
        token = env("CLAUDE_CODE_OAUTH_TOKEN") or ""
        print("  token from claude setup-token:", "there" if token else "none")
        if token and (not token.startswith("sk-ant-oat") or re.search(r"\s", token)):
            problem("CLAUDE_CODE_OAUTH_TOKEN doesn't look like a token from claude setup-token: it starts with sk-ant-oat and has no spaces or line breaks.")
    if mode == "api" and not env("ANTHROPIC_API_KEY"):
        problem("QUIRE_AI is api, but there is no ANTHROPIC_API_KEY.")
    if mode:
        print("  works unasked: turned off for", off)
    base = (env("QUIRE_MCP_BASE_URL") or "").rstrip("/")
    print("Connector address (QUIRE_MCP_BASE_URL):", base or "none, so the connector is off")
    if base:
        why = base_problem(base)
        if why:
            problem(f"QUIRE_MCP_BASE_URL can't work: {why}.")
        status, _, text = get(f"http://127.0.0.1:{PORT}/.well-known/oauth-protected-resource")
        print("  it runs:", "yes" if status == 200 else "no")
        if status != 200:
            problem("The connector doesn't answer inside the container. Look at: docker logs")
        elif json.loads(text)["resource"] != base + "/mcp":
            problem("The connector runs with another address than the setting. Restart the container.")
        try:
            sys.path.insert(0, "/app/mcp")
            import tools
            seen = tools.call("library_overview", {}, "")
            print(f"  it can read Quire: yes, {seen['books']} books, {seen['highlights_total']} highlights")
        except Exception as e:
            problem(f"The connector can't read Quire: {type(e).__name__}: {e}")


def public_ips(host):
    """Asked over https from public name servers, because on a computer with Tailscale its own name leads to itself."""
    why = ""
    for server in ("https://dns.google/resolve", "https://cloudflare-dns.com/dns-query"):
        status, _, text = get(f"{server}?name={urllib.parse.quote(host)}&type=A", {"Accept": "application/dns-json"})
        if status == 200:
            return [a["data"] for a in json.loads(text).get("Answer", []) if a["type"] == 1]
        why = text[:100]
    raise OSError(f"The public name servers can't be reached: {why}")


class Direct(http.client.HTTPSConnection):
    """https to a chosen IP address, with the certificate checked against the name."""
    def __init__(self, host, ip):
        super().__init__(host, 443, timeout=20, context=ssl.create_default_context())
        self.ip = ip

    def connect(self):
        self.sock = self._context.wrap_socket(socket.create_connection((self.ip, 443), 20), server_hostname=self.host)


def outside(url):
    url = url.rstrip("/")
    why = base_problem(url)
    if why:
        return problem(f"This address can't work: {why}.")
    host = urllib.parse.urlsplit(url).hostname
    ips = public_ips(host)
    print("Public IP addresses:", ", ".join(ips) or "none")
    if not ips:
        return problem("The internet doesn't know this name (yet). A new Tailscale Funnel name can take 10 minutes.")
    private = [ip for ip in ips if not ipaddress.ip_address(ip).is_global]
    if private:
        return problem(f"{', '.join(private)} is a private address, so Claude can't reach it.")

    def ask(method, path, body=None):
        c = Direct(host, ips[0])
        try:
            c.request(method, path, body, {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
            r = c.getresponse()
            return r.status, r.headers, r.read().decode("utf-8", "replace")
        finally:
            c.close()

    def look(name, method, path, status, right, body=None):
        got, headers, text = ask(method, path, body)
        ok = got == status and right(headers, text)
        print(f"{name}: {'good' if ok else f'WRONG, answer {got}'}")
        if ok:
            return
        if 300 <= got < 400:
            problem(f"{path} is redirected to {headers.get('Location', '?').split('?')[0]}. A sign-in page in front, such as Cloudflare Access, has to go.")
        elif got == 403:
            problem(f"{path} is refused (403), probably by a firewall or bot protection in front of the connector.")
        elif got in (502, 503, 504, 530):
            problem(f"{path}: the address works, but the connector behind it doesn't answer.")
        else:
            problem(f"{path} doesn't lead to the connector. Is this path set up?")

    def says(key, value):
        def right(_, text):
            try:
                return json.loads(text).get(key) == value
            except (ValueError, AttributeError):
                return False
        return right

    try:
        look("Connector", "POST", "/mcp", 401, lambda h, _: url + "/.well-known/" in (h.get("WWW-Authenticate") or ""),
             b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}')
        look("Its description", "GET", "/.well-known/oauth-protected-resource", 200, says("resource", url + "/mcp"))
        look("The same, long name", "GET", "/.well-known/oauth-protected-resource/mcp", 200, says("resource", url + "/mcp"))
        look("Sign-in description", "GET", "/.well-known/oauth-authorization-server", 200, says("issuer", url))
        look("Sign-in page", "GET", "/oauth/authorize", 400, says("error", "unsupported_response_type"))
    except ssl.SSLError as e:
        problem(f"The certificate isn't right: {e}. A new Tailscale Funnel needs a minute or two at the first call.")
    except OSError as e:
        problem(f"No answer from the internet side: {e}")


def connected():
    path = os.environ.get("QUIRE_MCP_DB") or "/data/mcp-auth.db"
    if not os.path.exists(path):
        return problem("Nobody has tried to connect yet.")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    tries = db.execute("SELECT COUNT(*) FROM mcp_clients").fetchone()[0]
    valid = db.execute("SELECT MAX(expires_at) FROM mcp_tokens WHERE kind='refresh' AND expires_at > ?", (now.timestamp(),)).fetchone()[0]
    used = db.execute("SELECT MAX(last_used_at) FROM mcp_tokens WHERE kind='access'").fetchone()[0]
    print("Connected to a Claude account:", "yes" if valid else "no")
    if valid:
        print("  lasts without being used until:", datetime.datetime.fromtimestamp(valid).strftime("%Y-%m-%d"))
        if used:
            print("  last used:", int((now - datetime.datetime.fromisoformat(used)).total_seconds() // 60), "minutes ago")
    elif tries:
        problem("Claude reached the connector, but the sign-in wasn't finished. Press Connect again and enter Quire's password.")
    else:
        problem("Claude hasn't reached the connector yet.")


def ask():
    if (os.environ.get("QUIRE_AI") or "").strip().lower() != "cli":
        return problem("QUIRE_AI isn't cli, so Quire doesn't use the Claude subscription.")
    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
    try:
        p = subprocess.run([os.environ.get("QUIRE_CLAUDE_BIN") or "claude", "-p", "--model", "haiku", "--tools", "", "--strict-mcp-config", "--no-session-persistence"],
                           input="Reply with the single word OK.", capture_output=True, text=True, timeout=120, env=env, cwd=os.path.expanduser("~"))
    except subprocess.TimeoutExpired:
        return problem("Claude didn't answer within two minutes.")
    if p.returncode or not p.stdout.strip():
        said = re.sub(r"sk-ant-\S+", "(hidden)", (p.stderr or p.stdout).strip())[-300:]
        return problem(f"Claude didn't answer: {said} (Mostly the token is wrong or has run out: make a new one.)")
    print("Claude answered:", p.stdout.strip()[:60])


def main(args):
    commands = {"settings": (settings, 0), "outside": (outside, 1), "connected": (connected, 0), "ask": (ask, 0)}
    if not args or args[0] not in commands or len(args) - 1 != commands[args[0]][1]:
        print(__doc__)
        return 2
    try:
        commands[args[0]][0](*args[1:])
    except OSError as e:
        problem(str(e))
    for b in bad:
        print("PROBLEM:", b)
    if not bad:
        print("OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
