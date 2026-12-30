# Connect Claude and Quire

There are two separate connections. Each works without the other.

| | What it gives you | What it needs |
|---|---|---|
| **A. Claude reads Quire** (the connector, "MCP"), steps 1 to 3 | In any Claude chat, on the web, computer or phone: "What did I highlight about stroke?", "Suggest my next book" | a public https address for one small part of Quire |
| **B. Quire uses Claude**, step 4 | Inside Quire: Ask, X-Ray, word meanings, appraisal of papers, recall questions | a token from your Claude account; no public address |

**What it costs.** Nothing per use. Both count towards the limits of the Claude plan you already pay for, like any other chat. You pay more only if you turned on paid
extra usage in Claude's settings and go past your limits. A works with every plan (the free plan allows one connector of your own). B needs Pro, Max or a higher plan.
([Connectors](https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors), [Claude Code with a plan](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan))

**What Claude sees.** Through A: titles, your reading log, highlights, notes, looked-up words and Ask chats, when a chat asks for them. It can change one thing, a book's
status, rating or review, and it can't delete anything. Through B, also the text of the book or paper you ask about. What Claude reads goes to Anthropic, as with anything you type into Claude.

**For the person:** open Claude Code on the computer where Quire runs and say:

> Read https://raw.githubusercontent.com/drsuyog1979/quire-android/main/CLAUDE-GUIDE.md completely, then carry it out with me, one step
> at a time. Follow its rules for Claude. Start with step 0.

Your part is small: choose a password, approve one page, copy one token, and press Connect in Claude.

---

## Rules for Claude

Read the whole guide once before the first command. Then:

1. **One step at a time.** Each step ends with a **Gate**. Go on only when every point is true, seen in real output or said by the person. If a gate fails, look in
   [Troubleshooting](#troubleshooting). If that doesn't solve it, stop, tell the person what you saw, and leave things as they are. Don't work around a gate.
2. **Secrets never pass through the chat.** Quire's password and the Claude token are typed by the person, on their own screen. Never ask for them, print them or put them in a
   command. Never show `docker-compose.yml`, `docker inspect` or `docker compose config` unfiltered: they hold both. Use the filtered commands given here. If a secret
   turns up in the chat, don't repeat it, and tell the person to replace it.
3. **This puts something on the internet.** Do step 2 only with the person's clear yes, and make only the connector public, nothing else.
4. **Never delete** containers, volumes, books or data; no `docker compose down -v`. Copy `docker-compose.yml` before every change.
5. **Don't guess.** Text in angle brackets such as `<CONTAINER>` is a placeholder: put in the real value from step 0, without the brackets.
6. Change no container and no address other than those named here. Explain in simple words, one thing at a time.

Commands are for Linux with Docker Compose. If `docker` says "permission denied", ask the person how they usually run it (often `sudo docker`). In this guide

```sh
c settings
```

always stands for `docker exec -i <CONTAINER> python3 /data/claude-tool.py settings`. Shell functions may not last from one command to the next, so define it in each command
that uses it: `c(){ docker exec -i <CONTAINER> python3 /data/claude-tool.py "$@"; }; c settings`. It changes nothing and never prints a secret. It ends with `OK`, or with
lines starting with `PROBLEM:`, which have to be solved before going on.

---

## Step 0. Find out what is there (changes nothing)

1. Quire's container, Compose file and ports:
   ```sh
   docker ps --format '{{.Names}}\t{{.Image}}\t{{.Status}}'
   docker inspect -f '{{index .Config.Labels "com.docker.compose.project.config_files"}} {{index .Config.Labels "com.docker.compose.service"}}' <CONTAINER>
   docker inspect -f '{{range $p, $b := .NetworkSettings.Ports}}{{println $p $b}}{{end}}' <CONTAINER>
   ```
   Quire's image has `quire-server` in its name; the first column is `<CONTAINER>` (usually `quire`). The second command gives the Compose file, `<FILE>`, its folder,
   `<COMPOSE>`, and `<SERVICE>`. If it prints nothing, Quire wasn't started with Compose: stop, and ask the person how it was started.
2. The third command should show `8106/tcp` with a port of this computer behind it. That port is `<CPORT>`, normally 8106. If `8106/tcp` has nothing behind it, step 1 adds it.
3. The helper:
   ```sh
   mkdir -p ~/quire-guide/tools && cd ~/quire-guide/tools
   curl -fsSLO https://raw.githubusercontent.com/drsuyog1979/quire-android/main/tools/claude-tool.py
   docker cp claude-tool.py <CONTAINER>:/data/claude-tool.py
   docker exec -i <CONTAINER> python3 /data/claude-tool.py settings
   ```
   A `PROBLEM:` about the password is fine here; step 1 solves it.
4. Which ways to the internet exist already?
   ```sh
   tailscale version; tailscale funnel status; tailscale status --json | grep -m1 '"DNSName"'
   docker ps --format '{{.Names}} {{.Image}}' | grep -iE 'cloudflared|caddy|nginx|traefik'; systemctl list-units --no-pager 2>/dev/null | grep -iE 'cloudflared|caddy|nginx'
   ```
5. Ask the **PERSON**: do they want A, B or both? Which Claude plan do they have? Do they have a domain name of their own that leads to this computer? If they want only B, go to step 4.

**Gate 0**
- [ ] `<CONTAINER>`, `<SERVICE>`, `<FILE>`, `<COMPOSE>` are known, and `settings` printed its list.
- [ ] The person has said what they want.

---

## Step 1. Choose the address and switch the connector on

The connector needs an address that begins with `https://`, is reachable from the whole internet, and has **no port number**: Claude reaches a connector from Anthropic's
computers, and [only on the standard port 443](https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors). An address that works only at home or only
inside Tailscale isn't enough. Choose one way:

- **Way T, Tailscale Funnel.** For everyone who has Tailscale on this computer and no domain. The address is this computer's Tailscale name, the `DNSName` from step 0 without the dot at the end: `https://my-pc.tailnet.ts.net`.
- **Way D, a domain of their own** that already leads here through a Cloudflare tunnel or a web server such as Caddy. The connector gets a name of its own, for example `https://quire-mcp.example.org`.

This address is `<ADDRESS>`: no `/` and no `/mcp` at the end.

1. **For way T, look at port 443 first** (`tailscale funnel status`, from step 0). Public or private is decided for the whole port, not for each path:
   - Nothing at port 443 (addresses without a port number): fine.
   - Marked `(Funnel on)`: it is public already. Fine, unless the list has `/mcp`, `/oauth` or `/.well-known` for another program. Then use way D.
   - Marked `(tailnet only)`: **stop.** Step 2 would make everything listed there public. Name each entry to the person. If it is only Quire itself, its password protects it, and the person
     may say yes. Anything else: use way D, or let the person move it to another port first.
2. **PERSON: the password.** Quire's password will now guard something on the internet. If `settings` says it is too short, choose four or more random words. Letters, digits and hyphens are safest (in a Compose file, a `$` has to be written `$$`). The new
   password has to be entered again in every app, and on the Kindle: in `quire-reader/server.txt` for Quire Reader, or under *Quire sync* and *Progress sync* in KOReader.
3. Copy the Compose file, then let the **PERSON** open it in an editor on their own screen:
   ```sh
   cp -p "<FILE>" "<FILE>.before-claude"
   ```
   Under `environment:`, at the same indentation as `QUIRE_PASSWORD`, they change the password if needed and add these two lines (or take away the `#` where they are already there):
   ```yaml
         QUIRE_MCP_BASE_URL: "<ADDRESS>"
         QUIRE_READER_NAME: "<their first name>"
   ```
   If step 0 showed no port for 8106, they add this under `ports:`
   ```yaml
         - "127.0.0.1:8106:8106"
   ```
   (Without `127.0.0.1:` if a Cloudflare tunnel or web server on another computer or in another container has to reach it.)
4. Start it with the new settings and look:
   ```sh
   cd "<COMPOSE>" && docker compose config -q && docker compose up -d <SERVICE> && sleep 20
   docker exec -i <CONTAINER> python3 /data/claude-tool.py settings
   curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:<CPORT>/.well-known/oauth-protected-resource
   ```

**Gate 1**
- [ ] `settings` says `it runs: yes`, `it can read Quire: yes` with a plausible number of books, and ends with `OK`.
- [ ] The last command prints `200`.
- [ ] The person can still open Quire in the app, with the new password if they changed it.

---

## Step 2. Make the connector reachable

Ask the **PERSON** for a clear yes: from now on the connector answers on the internet. Without Quire's password it gives nothing away.

### Way T: Tailscale Funnel

1. If `tailscale funnel status` shows port **8443** leading to 8106, that is the old instruction, which Claude no longer accepts. With the person's yes: `tailscale funnel --https=8443 off`.
2. The first path:
   ```sh
   tailscale funnel --bg --set-path=/mcp http://127.0.0.1:<CPORT>/mcp
   ```
   If it shows a link, the **PERSON** opens it and approves Funnel for their network; then run it again. If it says "access denied", use `sudo tailscale …` here and below.
3. The other three. The path stands on both sides on purpose:
   ```sh
   for p in /oauth /.well-known/oauth-protected-resource /.well-known/oauth-authorization-server; do
     tailscale funnel --bg --set-path="$p" "http://127.0.0.1:<CPORT>$p"; done
   tailscale funnel status
   ```
   `--bg` keeps them after a restart. What stood at `/` before, for example Quire, is still there.

### Way D: a domain of their own

Let the whole name, with every path unchanged, lead to port `<CPORT>` of this computer:

- **Cloudflare tunnel set up on Cloudflare's website:** the **PERSON** adds a public hostname to the existing tunnel: the name, type `HTTP`, URL `localhost:<CPORT>`.
- **Cloudflare tunnel with a `config.yml`:** copy the file first. Above the last, general rule under `ingress:` add
  ```yaml
    - hostname: quire-mcp.example.org
      service: http://localhost:<CPORT>
  ```
  then `cloudflared tunnel ingress validate`, `cloudflared tunnel route dns <TUNNEL> quire-mcp.example.org`, and restart cloudflared. The other names of that tunnel are away for some seconds.
- **Caddy:** `quire-mcp.example.org { reverse_proxy 127.0.0.1:<CPORT> }`, then reload it.

If cloudflared or the web server runs in a container, `localhost` means that container: use this computer's address in the home network instead.
**No Cloudflare Access or other sign-in page in front of this name**: Claude can't pass it. Quire's own password does the protecting.

### Both ways: look at it from outside

```sh
docker exec -i <CONTAINER> python3 /data/claude-tool.py outside <ADDRESS>
```

It asks public name servers and goes the way Claude goes, so a success at home isn't mistaken for one on the internet. A new Funnel name can take 10 minutes: if the name isn't known yet, wait and try again.

**Gate 2**
- [ ] `outside` shows `good` five times and ends with `OK`.
- [ ] For way T, `tailscale funnel status` shows the four paths and nothing public that wasn't meant to be.

---

## Step 3. Add it in Claude

**PERSON**, in a browser on a computer, signed in to their own Claude account:

1. Open [claude.ai/customize/connectors](https://claude.ai/customize/connectors), then **+ Add** › **Add custom connector**. (With a Team or Enterprise plan, only an owner can do this, in the organization's settings.)
2. The URL is the address **with `/mcp`** at the end: `<ADDRESS>/mcp`. **Continue**. Name it **Quire**.
3. If asked for a sign-in method: **OAuth**, and as client **Automatic registration (DCR)**. Not "Your own OAuth client". **Add**, then **Connect** if it doesn't connect by itself.
4. A page *Connect Claude to Quire?* opens. Check that the browser shows your own address. Enter Quire's password, **Allow**.
5. In a new chat: **+** › **Connectors** › turn on **Quire**. Ask: *"Use Quire: how many books do I have, and what am I reading now?"* Claude asks whether it may use the tool; allow it.
   For reading, "always allow" is fine. For `set_book_status`, the only tool that changes something, let Claude keep asking.
6. On the phone, the connector is there too, at the latest after signing in to the Claude app again.

Then you, Claude Code: `c connected`.

**Gate 3**
- [ ] `connected` says `yes` and ends with `OK`.
- [ ] The answer in the chat names the person's real books.

---

## Step 4. Claude inside Quire (connection B)

If `settings` says `Claude inside Quire: on, with the Claude subscription`, go straight to point 4.

1. **PERSON**, in a terminal window of their own, as wide as possible, not through Claude Code:
   ```sh
   docker exec -it <CONTAINER> claude setup-token
   ```
   It shows a link. Open it in the browser, sign in to Claude, approve, and paste the code it gives back into the terminal. Then it prints a token that starts with `sk-ant-oat01-`. It is valid for
   [one year](https://code.claude.com/docs/en/authentication#generate-a-long-lived-token) and shown only once. Treat it like a password. If the terminal broke it over two lines, join them without a space.
2. Copy the Compose file (`cp -p "<FILE>" "<FILE>.before-token"`). The **PERSON** adds, under `environment:`
   ```yaml
         QUIRE_AI: "cli"
         CLAUDE_CODE_OAUTH_TOKEN: "sk-ant-oat01-..."
         QUIRE_AI_OFF: "journals, recall"
   ```
   The third line keeps Claude from working unasked. Without it, Claude also reads the abstracts of papers in Journals and writes the questions for daily recall, which uses some of the plan. Leave out one word, or the line, to have these.
   If there is an `ANTHROPIC_API_KEY` line, it isn't needed for this and can go: that one is paid per use.
3. Optional, for answers that fit: `QUIRE_READER: "Asha, a teacher who reads history"` and `QUIRE_TASTE: "Alternates fiction and non-fiction"`.
4. Start and test. The test uses a tiny bit of the plan:
   ```sh
   cd "<COMPOSE>" && docker compose config -q && docker compose up -d <SERVICE> && sleep 20
   c(){ docker exec -i <CONTAINER> python3 /data/claude-tool.py "$@"; }; c settings; c ask
   ```
5. **PERSON:** in Quire, open a book, press **✦** at the top, and ask something.

**Gate 4**
- [ ] `ask` prints an answer and ends with `OK`.
- [ ] The person got an answer in Quire.

---

## From now on

- The computer with Quire has to be on; otherwise Claude says it can't reach Quire. The rest of Claude isn't affected.
- **The connector** stays signed in as long as it is used at least once in 30 days. After that: Connectors › Quire › **Connect**, and the password again.
- **The token** runs out after a year. Quire then shows a notice in the library: do step 4 again, points 1, 2 and 4. Put the date in your calendar.
- After changing Quire's password, a connector that is already signed in stays signed in.

**To take it away again**
- In Claude: Connectors › Quire › **Disconnect**.
- The connector: put a `#` before `QUIRE_MCP_BASE_URL` and run `docker compose up -d`. For way T also take the four paths off the internet:
  ```sh
  for p in /mcp /oauth /.well-known/oauth-protected-resource /.well-known/oauth-authorization-server; do tailscale funnel --https=443 --set-path="$p" off; done
  ```
  For way D remove the name from the tunnel or web server.
- Claude inside Quire: put a `#` before `QUIRE_AI` and the token. Chats and what Claude has written stay.

---

## Troubleshooting

Always first `c settings`, `c outside <ADDRESS>`, `c connected`, and `docker logs --tail 50 <CONTAINER> 2>&1 | grep -v ' 200 OK'`.

| What you see | Why, and what to do |
|---|---|
| Claude: "Couldn't reach the MCP server" | Run `outside`. If it is good, check that the URL in Claude ends with `/mcp` and has no port. |
| Claude doesn't accept the address, or it has `:8443` | Claude takes only port 443. Go back to step 1. |
| `The internet doesn't know this name (yet)` | New Funnel names take up to 10 minutes. Longer: was Funnel approved (step 2, point 2)? For a domain: is the DNS entry there? |
| `… is a private address` | The name leads into the home network or Tailscale. It needs Funnel, or a tunnel. |
| `… doesn't lead to the connector` for some paths | That path is missing: way T, repeat the command for it, with the path on both sides. Way D: the server changes or drops paths. |
| `… is redirected to …` | A sign-in page (Cloudflare Access) stands in front. Take this one name out of it. |
| `… is refused (403)`, or `outside` is good but Claude can't connect | Bot protection or a firewall. In Cloudflare, exempt this one name from bot blocking (Security). Anthropic's addresses are [published](https://platform.claude.com/docs/en/api/ip-addresses): `160.79.104.0/21` and `153.61.208.0/20`. The sign-in page is opened by your own browser, so don't let in *only* these. |
| `the connector behind it doesn't answer` (502 and so on) | Wrong `<CPORT>`, or `localhost` used from inside another container, or the connector is off: `settings`. |
| `The connector doesn't answer inside the container` | `docker logs <CONTAINER> 2>&1 \| grep -i connector`, then `docker restart <CONTAINER>`. |
| `That password didn't work` | It is the password of Quire, not of Claude. |
| `This sign-in link is not valid here` | It is older than 10 minutes, or was opened in another browser. Press **Connect** in Claude again. |
| The sign-in page says `slow_down` | Too many tries. Wait a minute. |
| Claude answers without looking into Quire | Turn it on in this chat (**+** › Connectors), and say "use Quire". |
| `ask`: Claude didn't answer | The token was copied incompletely, or has run out. Make a new one (step 4). |
| Quire: "Claude isn't signed in" | The same. |
| Claude says a limit is reached | The plan's limit. It comes back by itself; `QUIRE_AI_OFF` saves some. |
| Quire doesn't start after a change | Mostly the indentation in the Compose file. `cp -p "<FILE>.before-claude" "<FILE>"` (or `.before-token`) and `docker compose up -d` go back. If the password was changed in between, the old one is valid again. |

## What was tested, and what wasn't

Tested in December 2026 on Linux: the connector with Tailscale's own path handling (version 1.106), beside Quire at the same address; the whole sign-in in a browser, as Claude's documentation describes it, up to reading
the library; and the helper with good and wrong setups. **Not** tested: these exact steps on a real Tailscale Funnel or Cloudflare tunnel of yours, and step 4 with your account. The gates are there for that.
