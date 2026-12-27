#!/usr/bin/env python3
"""Helper for the guide ZOTERO-GUIDE.md. It runs inside the Quire container:

    docker exec -i quire python3 /data/quire-tool.py COMMAND

It signs in with the container's own QUIRE_PASSWORD and never prints a password or key.
Only the commands marked * change anything, and copy, uncopy and restore only with --write.

  status                    version, shelves, Zotero, Claude; ends with OK or PROBLEM lines
  books [SHELF]             every book: id, kind, shelf, highlights, title
  marks BOOK                the highlights of a book
  snapshot NAME             remember every highlight and where each book is (/data/guide/NAME.json)
  compare NAME              what is different now; "nothing lost" when all is still there
  waiting                   Zotero papers whose PDF Quire couldn't get, and why
  collections               Zotero's collections with their keys
* follow KEY on|off         bring the papers of a Zotero collection into Quire by themselves
* sync                      look at Zotero now instead of in a few minutes
  zotero-check BOOK         each highlight of a paper: is it in Zotero, and on the right words of the PDF?
* shelf-create NAME
* shelf-rename OLD NEW
* move SHELF BOOK...        move books to a shelf
* copy FROM TO [--write]    copy highlights from an old copy of a paper (a book id, or a .json file in /data/guide)
                            to the PDF from Zotero; without --write it only shows what it would do
* uncopy TO [--write]       take back what copy wrote on that paper, here and in Zotero
* restore [--write]         bring back highlights from a highlights.db on the standard input; without --write it only counts
  strays                    highlights of books whose file Quire doesn't have
  fonts BOOK PAGE           fonts of a PDF page and the signs read from each (for wrong signs)
  backup                    everything worth keeping of /data, as a .tar.gz on the standard output
  verify-backup             reads such a file from the standard input and tests it
"""
import collections
import datetime
import difflib
import hashlib
import io
import json
import logging
import os
import re
import sqlite3
import sys
import tarfile
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

logging.disable(logging.CRITICAL)
URL = f"http://127.0.0.1:{os.environ.get('QUIRE_PORT', '8787')}"
DATA = os.environ.get("QUIRE_DATA", "/data")
KEEP = os.path.join(DATA, "guide")
SECRET = os.environ.get("QUIRE_PASSWORD") or os.environ.get("QUIRE_KOSYNC_PASSWORD") or os.environ.get("QUIRE_TOKEN") or ""


class Stop(Exception):
    pass


def api(path, body=None, raw=False):
    req = urllib.request.Request(URL + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + SECRET, "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=300) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        try:
            why = json.loads(e.read())["detail"]
        except Exception:
            why = e.reason
        raise Stop(f"Quire says no ({e.code}): {why}")
    except OSError as e:
        raise Stop(f"Quire doesn't answer on {URL}: {e}")
    return data if raw else json.loads(data)


def db():
    con = sqlite3.connect(f"file:{DATA}/quire.db?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def one(v, n=90):
    v = " ".join(str(v or "").split())
    return v if len(v) <= n else v[:n - 1] + "…"


def books():
    return {b["id"]: b for b in api("/api/books")["books"]}


def book(bid):
    b = books().get(bid)
    if not b:
        raise Stop(f"There is no book with the id {bid}. Get the id from: books")
    return b


def marks(bid=None, deleted=False):
    got = api(f"/api/books/{urllib.parse.quote(bid, safe='')}/annotations" if bid else "/api/annotations")["annotations"]
    return [a for a in got if a["type"] == "highlight" and (deleted or not a["deleted_at"])]


# ---------------------------------------------------------------- looking
def status():
    bad = []
    try:
        from quire import zotdav
        with open(os.path.join(os.path.dirname(zotdav.__file__), "app.py")) as f:
            new = hasattr(zotdav, "_HomeOnly") and "highlights.db" in f.read()     # WebDAV, and the file with all highlights
    except (ImportError, OSError):
        new = False
    print("Quire answers:", api("/api/health")["ok"])
    print("Has what this guide needs:", new)
    if not new:
        bad.append("This Quire is too old for the guide. Do the update step first.")
    where = collections.Counter(b["category"] or "Unsorted" for b in books().values())
    print("Shelves:")
    for name in sorted({*api("/api/categories")["categories"], *where}):
        print(f"  {name}: {where[name]} books")
    if not where:
        bad.append("Quire sees no books at all. Is the drive with the Books folder mounted?")
    print("Highlights:", len(marks()))
    ai = api("/api/ai")
    off = os.environ.get("QUIRE_AI_OFF") or "nothing"
    print(f"Claude in Quire: {'on, by ' + ai['mode'] if ai['enabled'] else 'off'}; turned off by QUIRE_AI_OFF: {off}")
    if ai.get("problem"):
        bad.append("Claude in Quire: " + ai["problem"])
    if new:
        z = api("/api/zotero")
        print(f"Zotero: {'connected' if z['connected'] else 'not connected'}; may write: {z['write']}; papers from it: {z['papers']}")
        print("  WebDAV storage:", z["storage"]["url"] if z["storage"] else "none entered")
        print("  collections followed:", ", ".join(z["follow"]) or "none")
        print("  last looked:", datetime.datetime.fromtimestamp(z["synced_at"] / 1000).strftime("%Y-%m-%d %H:%M") if z["synced_at"] else "not yet")
        if z["problem"]:
            bad.append("Zotero: " + z["problem"])
        if z["connected"] and not z["write"]:
            bad.append("The Zotero key may only read. Highlights from Quire will not reach Zotero.")
        for h in z["unsent"]["stuck"]:
            bad.append(f"highlight only in Quire, not in Zotero: “{one(h['text'], 60)}” in {one(h['title'], 50)}. {h['why']}")
        if z["unsent"]["waiting"]:
            print(f"  highlights that go to Zotero with the next sync: {z['unsent']['waiting']}")
        try:
            con = sqlite3.connect(f"file:{DATA}/highlights.db?mode=ro", uri=True)
            in_file, now = con.execute("SELECT COUNT(*) FROM highlights").fetchone()[0], len(marks())
            con.close()
            print(f"highlights.db: {in_file} highlights")
            if in_file != now:
                bad.append(f"highlights.db has {in_file} highlights, Quire {now}. Wait 20 seconds and look again; if it stays so, look at: docker logs")
        except sqlite3.Error as e:
            bad.append(f"highlights.db can't be read: {e}")
        for r in db().execute("SELECT problem, COUNT(*) n FROM zotero_links WHERE book_id IS NULL AND problem IS NOT NULL GROUP BY problem"):
            bad.append(f"{r['n']} Zotero paper(s) without a file: {r['problem']} (which ones: waiting)")
    for x in bad:
        print("PROBLEM:", x)
    if not bad:
        print("OK")
    return 1 if bad else 0


def list_books(shelf=None):
    n = collections.Counter(a["book_id"] for a in marks())
    rows = [b for b in books().values() if shelf is None or (b["category"] or "Unsorted") == shelf]
    for b in sorted(rows, key=lambda b: (b["category"] or "", b["title"] or "")):
        print(f"{b['id']}  {b['format']:4}  {b['category'] or 'Unsorted'}  [{n[b['id']]} highlights]  {one(b['title'], 80)} | {one(b['author'], 40)}")
    print(len(rows), "books")


def list_marks(bid):
    print(one(book(bid)["title"]))
    got = marks(bid)
    for a in sorted(got, key=lambda a: a["created_at"] or 0):
        print(f"- from {a['origin'] or '?'}, page {a['pageno'] or '?'}, {a['color'] or 'yellow'}: “{one(a['text'], 120)}”" + (f"  NOTE: {one(a['note'], 80)}" if a["note"] else ""))
    print(len(got), "highlights")


def state():
    return {"books": {i: {"title": b["title"], "shelf": b["category"] or "Unsorted"} for i, b in books().items()},
            "marks": {a["id"]: [a["book_id"], a["text"], a["note"], a["color"], a["pos0"], a["pos1"]] for a in marks()}}


def name_ok(name):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name):
        raise Stop("Use only letters, digits, - and _ in the name.")
    return os.path.join(KEEP, name + ".json")


def snapshot(name):
    path = name_ok(name)
    if os.path.exists(path):
        raise Stop(f"There is a snapshot {name} already. Take another name.")
    os.makedirs(KEEP, exist_ok=True)
    s = state()
    with open(path, "w") as f:
        json.dump(s, f)
    print(f"Remembered as {name}: {len(s['books'])} books, {len(s['marks'])} highlights")


def compare(name):
    try:
        with open(name_ok(name)) as f:
            old = json.load(f)
    except FileNotFoundError:
        raise Stop(f"There is no snapshot {name}.")
    new, lost = state(), 0
    for i, b in old["books"].items():
        now = new["books"].get(i)
        if not now:
            lost += 1
            print(f"GONE book {i}: {one(b['title'])}")
        elif now["shelf"] != b["shelf"]:
            print(f"moved: {one(b['title'], 60)}: {b['shelf']} -> {now['shelf']}")
    for i, a in old["marks"].items():
        now = new["marks"].get(i)
        if now is None:
            lost += 1
            print(f"GONE highlight in {one(old['books'].get(a[0], {}).get('title') or a[0], 40)}: “{one(a[1])}”")
        elif now != a:
            print(f"changed highlight: “{one(a[1], 60)}”")
    print(f"new: {len(new['books'].keys() - old['books'].keys())} books, {len(new['marks'].keys() - old['marks'].keys())} highlights")
    print(f"LOST: {lost}" if lost else "nothing lost")
    return 1 if lost else 0


def strays():
    have, n = books(), collections.Counter()
    for a in marks():
        if a["book_id"] not in have:
            n[a["book_id"]] += 1
    names = {r["id"]: r["title"] for r in db().execute("SELECT id,title FROM books")}
    for i, k in n.most_common():
        print(f"{i}  {k} highlights  {one(names.get(i) or 'unknown title')}")
    print(len(n), "books whose file Quire doesn't have")


# ---------------------------------------------------------------- Zotero
def collections_():
    for c in api("/api/zotero/collections")["collections"]:
        print(f"{c['key']}  {'  ' * c['depth']}{c['name']} ({c['count']} items)")


def follow(key, on):
    if on not in ("on", "off"):
        raise Stop("Say on or off.")
    if on == "on" and key not in {c["key"] for c in api("/api/zotero/collections")["collections"]}:
        raise Stop("Zotero has no collection with this key. Get it from: collections")
    print("followed now:", ", ".join(api(f"/api/zotero/collections/{key}/follow", {"on": on == "on"})["follow"]) or "none")


def sync():
    """A change of the followed collections that changes nothing wakes the server's own sync."""
    z = api("/api/zotero")
    if not z["connected"]:
        raise Stop("Zotero isn't connected.")
    if not z["follow"]:
        raise Stop("No collection is followed yet, so this can't hurry it. Quire looks by itself every 3 minutes.")
    api(f"/api/zotero/collections/{z['follow'][0]}/follow", {"on": True})
    for _ in range(40):
        time.sleep(3)
        now = api("/api/zotero")
        if now["synced_at"] != z["synced_at"] or now["problem"]:
            print("PROBLEM: " + now["problem"] if now["problem"] else "synced")
            return 1 if now["problem"] else 0
    print("PROBLEM: no sync within two minutes. Look at: docker logs --tail 50 quire")
    return 1


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s or "").lower() if c.isalnum())


def client():
    from quire import zotero as Z
    try:
        with open(os.path.join(DATA, "zotero.json")) as f:
            conf = json.load(f)
        return Z.Client(conf["key"], conf["user"])
    except (OSError, KeyError):
        raise Stop("Zotero isn't connected.")


def waiting():
    rows, z = db().execute("SELECT item,problem FROM zotero_links WHERE book_id IS NULL ORDER BY problem").fetchall(), None
    for r in rows:
        z = z or client()
        _, _, got = z.lib("GET", f"/items/{r['item']}", ok=(200, 404))
        print(f"- {one(got['data'].get('title')) if got else r['item']}: {r['problem'] or 'not tried yet'}")
    print(len(rows), "papers wait for their file")


def zotero_check(bid):
    import pypdfium2
    b, con = book(bid), db()
    link = con.execute("SELECT * FROM zotero_links WHERE book_id=?", (bid,)).fetchone()
    if not link:
        raise Stop("This book isn't linked to Zotero. Papers opened from Zotero or lying in a followed collection are.")
    rows, _ = client().every(f"/items/{link['att']}/children", {"itemType": "annotation"})
    there = {r["key"]: r["data"] for r in rows}
    keys = {r["annotation_id"]: r["key"] for r in con.execute("SELECT * FROM zotero_anns WHERE att=? AND gone=0", (link["att"],))}
    pdf = pypdfium2.PdfDocument(con.execute("SELECT path FROM books WHERE id=?", (bid,)).fetchone()["path"])
    print(one(b["title"]))
    ok = bad = 0
    for a in marks(bid):
        z, say = there.pop(keys.get(a["id"]), None), None
        if not z:
            say = "NOT IN ZOTERO YET"
        else:
            place, under = json.loads(z["annotationPosition"]), ""
            for i, rects in ((place["pageIndex"], place.get("rects") or []), (place["pageIndex"] + 1, place.get("nextPageRects") or [])):
                if rects:
                    tp = pdf[i].get_textpage()
                    under += " ".join(tp.get_text_bounded(*r) for r in rects)
            like = difflib.SequenceMatcher(None, plain(under), plain(a["text"]), autojunk=False).ratio()
            if like < .85:
                say = f"LOOK AT IT (page {place['pageIndex'] + 1}): under the mark in the PDF is “{one(under, 100)}”"
            elif (z.get("annotationComment") or "").strip() != (a["note"] or "").strip():
                say = "THE NOTE DIFFERS (sync, then try again)"
        ok, bad = ok + (not say), bad + bool(say)
        print(f"- {say or 'right place'}: “{one(a['text'], 80)}” (from {a['origin'] or '?'})")
    only = [z for z in there.values() if z.get("annotationType") in ("highlight", "underline")]
    for z in only:
        print(f"- ONLY IN ZOTERO: “{one(z.get('annotationText'), 80)}”")
    print(f"{ok} right, {bad + len(only)} to look at")
    return 1 if bad or only else 0


# ---------------------------------------------------------------- shelves
def shelf_create(name):
    print("created:", api("/api/shelves", {"name": name})["name"])


def shelf_rename(old, new):
    print("its name is now:", api("/api/shelves/rename", {"name": old, "to": new})["name"])


def move(shelf, *ids):
    have = books()
    if unknown := [i for i in ids if i not in have]:
        raise Stop("No such book: " + ", ".join(unknown) + ". Nothing was moved.")
    got = api("/api/shelves/move", {"items": list(ids), "shelf": shelf})
    for p in got["problems"]:
        print("PROBLEM:", p)
    for i in ids:
        print(f"{got['items'].get(i)}: {one(have[i]['title'])}")
    return 1 if got["problems"] else 0


# ---------------------------------------------------------------- old highlights onto the PDF from Zotero
class Text:
    """The text of a PDF as Quire reads it, with the way from each letter to its place on the page."""

    def __init__(self, bid):
        import zipfile
        from quire import kocopy, position
        for _ in range(60):
            st = api(f"/api/books/{bid}/pdf")
            if st["status"] == "ready":
                break
            if st["status"] == "error":
                raise Stop(f"Quire couldn't read this PDF: {st.get('error')}")
            time.sleep(5)
        else:
            raise Stop("Quire is still preparing this PDF. Try again in some minutes.")
        if st["text"] == "none":
            raise Stop("This PDF has no text (a scan). Highlights can't be placed on it.")
        with tempfile.TemporaryDirectory() as d:
            for name, to in (("book.epub", "book.epub"), ("layout.json", "layout.json.gz")):
                with open(os.path.join(d, to), "wb") as f:
                    f.write(api(f"/api/books/{bid}/pdf/{st['version']}/{name}", raw=True))
            self.copy = c = kocopy.Copy(d)
            self.secs = []
            with zipfile.ZipFile(c.epub) as z:
                for sid in re.findall(r'<itemref idref="([^"]+)"', z.read("content.opf").decode()):
                    body = next(e for e in position._parse(z.read(f"{sid}.xhtml")) if kocopy._tag(e) == "body")
                    letters, at = [], []
                    for i, ch in enumerate(self._text(body, kocopy._tag)):
                        for p in plain(ch):
                            letters.append(p)
                            at.append(i)
                    self.secs.append(("".join(letters), at))

    def _text(self, el, tag):
        out = el.text or ""
        for c in el:
            out += (self._text(c, tag) if tag(c) else "") + (c.tail or "")
        return out

    def _all(self, what):
        got = []
        for n, (s, _) in enumerate(self.secs):
            i = s.find(what)
            while i >= 0:
                got.append((n, i))
                i = s.find(what, i + 1)
        return got

    def place(self, text):
        """(how, pos0, pos1, page) or (why not, None, None, None)"""
        t = plain(text)
        if len(t) < 6:
            return "too short to be sure", None, None, None
        got, how = self._all(t), "whole"
        if len(got) > 1:
            return f"stands in the paper {len(got)} times", None, None, None
        if got:
            (n, a), b = got[0], got[0][1] + len(t) - 1
        else:
            k = 30
            if len(t) < 2 * k:
                return "not found", None, None, None
            first, last = self._all(t[:k]), self._all(t[-k:])
            if len(first) != 1 or len(last) != 1 or first[0][0] != last[0][0]:
                return "not found", None, None, None
            n, a, b, how = first[0][0], first[0][1], last[0][1] + k - 1, "by its ends"
            if not .7 * len(t) <= b - a + 1 <= 1.4 * len(t):
                return "not found", None, None, None
        at = self.secs[n][1]
        w0, w1 = self.copy.word_at(n, at[a]), self.copy.word_at(n, at[b])
        if not w0 or not w1:
            return "has no place on a page", None, None, None
        p = lambda w: f"pdf:{w.page}@{(w.x0 + w.x1) / 2:.1f},{(w.y0 + w.y1) / 2:.1f}"
        return how, p(w0), p(w1), w0.page


def restore(write=False):
    data = sys.stdin.buffer.read()
    req = urllib.request.Request(URL + "/api/highlights/restore" + ("?write=true" if write else ""), data=data, headers={"Authorization": "Bearer " + SECRET})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=300) as r:
            got = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise Stop("This isn't a highlights.db." if e.code == 400 else f"Quire says no ({e.code}).")
    print(f"{'brought back' if write else 'would bring back'}: {got['restored']}; Quire has already: {got['there']}; deleted in Quire on purpose: {got['deleted_here']}; "
          f"kept by Zotero, which brings them: {got['in_zotero']}")


def ms(v):
    if isinstance(v, (int, float)):
        return int(v if v > 1e11 else v * 1000)
    try:
        return int(datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp() * 1000)
    except ValueError:
        return None


def copy(src, to, write=False):
    target = book(to)
    if target["format"] != "pdf":
        raise Stop("The second one has to be the PDF from Zotero.")
    if src == to:
        raise Stop("Both are the same book.")
    if src.endswith(".json"):
        try:
            with open(os.path.join(KEEP, os.path.basename(src))) as f:
                old = [{"id": None, **a} for a in json.load(f)]
        except (OSError, ValueError) as e:
            raise Stop(f"{src} in {KEEP} can't be read: {e}")
        title = src
    else:
        old, title = marks(src), book(src)["title"]
    print(f"from: {one(title)}\nto:   {one(target['title'])}")
    if not src.endswith(".json"):
        like = difflib.SequenceMatcher(None, plain(title), plain(target["title"]), autojunk=False).ratio()
        if like < .5:
            print("LOOK: the two titles differ a lot. Make sure that it is the same paper.")
    text, there = Text(to), marks(to, deleted=True)
    have = {a["id"] for a in there}
    live = [a for a in there if not a["deleted_at"]]
    out, n = [], collections.Counter()
    for a in sorted(old, key=lambda a: ms(a.get("created_at")) or 0):
        how, p0, p1, page = text.place(a.get("text"))
        new = "mv" + hashlib.md5(f"{to}|{a['id'] or plain(a.get('text'))}".encode()).hexdigest()[:20]
        if new in have:
            how = "copied before"
        elif p0 and any((x["pos0"], x["pos1"]) == (p0, p1) or plain(x["text"]) == plain(a["text"]) for x in live):
            how = "is there already"
        elif p0:
            out.append({k: v for k, v in {"id": new, "type": "highlight", "pos0": p0, "pos1": p1, "pageno": page, "text": a["text"], "note": a.get("note") or None,
                                          "color": a.get("color") or "yellow", "drawer": a.get("drawer") or "lighten", "created_at": ms(a.get("created_at"))}.items() if v is not None})
        n[how] += 1
        if how != "whole":
            print(f"- {how}{f', page {page}' if p0 else ''}: “{one(a.get('text'), 110)}”")
    print("; ".join(f"{k}: {v}" for k, v in n.most_common()) or "no highlights to copy")
    if not write:
        print(f"Nothing was written. With --write it copies {len(out)}.")
        return
    if out:
        got = api(f"/api/books/{to}/annotations", {"device": "copied", "annotations": out})["results"]
        print(f"copied {sum(r['outcome'] == 'inserted' for r in got)} of {len(out)}")


def uncopy(to, write=False):
    got = [a for a in marks(to) if a["id"].startswith("mv")]
    for a in got:
        print(f"- “{one(a['text'])}”")
    if not write:
        print(f"Nothing was changed. With --write it deletes these {len(got)}, here and in Zotero.")
        return
    now = int(time.time() * 1000)
    if got:
        api(f"/api/books/{to}/annotations", {"device": "copied", "annotations": [{"id": a["id"], "deleted_at": max(now, (a["updated_at"] or 0) + 1)} for a in got]})
    print(f"deleted {len(got)}. A later copy leaves these out; to copy them again, ask for help.")


# ---------------------------------------------------------------- wrong signs
def fonts(bid, page):
    import ctypes
    import pypdfium2
    import pypdfium2.raw as raw
    path = db().execute("SELECT path FROM books WHERE id=?", (book(bid)["id"],)).fetchone()["path"]
    if not path.lower().endswith(".pdf"):
        raise Stop("This is an EPUB. Its signs come from the fonts inside it; send the title and the sentence instead.")
    pdf = pypdfium2.PdfDocument(path)
    if not 1 <= int(page) <= len(pdf):
        raise Stop(f"This PDF has the pages 1 to {len(pdf)}.")
    tp, seen = pdf[int(page) - 1].get_textpage(), {}
    for i in range(tp.count_chars()):
        ch = chr(raw.FPDFText_GetUnicode(tp, i))
        if ch.isspace():
            continue
        buf, flags = ctypes.create_string_buffer(256), ctypes.c_int()
        raw.FPDFText_GetFontInfo(tp, i, buf, 256, flags)
        seen.setdefault(buf.value.decode("utf-8", "replace"), {}).setdefault(ch, i)
    for font, chars in seen.items():
        print(f"{font}: " + " ".join(f"{c}(U+{ord(c):04X})" if not c.isalnum() or ord(c) > 126 else c for c in sorted(chars)))
        if len(chars) <= 12:        # a font of signs only: show where they stand
            for c, i in chars.items():
                near = tp.get_text_range(max(0, i - 25), min(50, tp.count_chars() - max(0, i - 25)))
                print(f"    {c!r} in “{one(near)}”")


# ---------------------------------------------------------------- backup
# made again by Quire when they are missing
LEAVE = {"tts", "voices", "pdf", "ask", "covers", "home/.cache", "split"}


def backup():
    if sys.stdout.isatty():
        raise Stop("Send this into a file: … backup > quire-data.tar.gz")
    with tempfile.TemporaryDirectory() as d, tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz") as tar:
        for top, dirs, files in os.walk(DATA):
            rel = os.path.relpath(top, DATA)
            dirs[:] = sorted(x for x in dirs if os.path.normpath(os.path.join(rel, x)) not in LEAVE)
            for f in sorted(files):
                path, name = os.path.join(top, f), os.path.normpath(os.path.join(rel, f))
                if f.endswith(("-wal", "-shm", "-journal", ".tmp")):
                    continue
                if f.endswith(".db"):       # a copy that is whole, though Quire goes on writing
                    at = os.path.join(d, "copy.db")
                    a, b = sqlite3.connect(f"file:{path}?mode=ro", uri=True), sqlite3.connect(at)
                    a.backup(b)
                    a.close()
                    b.close()
                    tar.add(at, "quire-data/" + name)
                    os.remove(at)
                elif os.path.isfile(path):
                    try:
                        tar.add(path, "quire-data/" + name, recursive=False)
                    except FileNotFoundError:
                        pass


def verify_backup():
    with tempfile.TemporaryDirectory() as d:
        files = 0
        with tarfile.open(fileobj=sys.stdin.buffer, mode="r|gz") as tar:
            for m in tar:
                files += 1
                if m.name == "quire-data/quire.db":
                    with open(os.path.join(d, "quire.db"), "wb") as f:
                        f.write(tar.extractfile(m).read())
        if not os.path.exists(os.path.join(d, "quire.db")):
            raise Stop("There is no quire.db in it. This backup is of no use.")
        con = sqlite3.connect(os.path.join(d, "quire.db"))
        if (said := con.execute("PRAGMA integrity_check").fetchone()[0]) != "ok":
            raise Stop(f"The database in it is damaged: {said}")
        count = lambda c: [c.execute(q).fetchone()[0] for q in ("SELECT COUNT(*) FROM books WHERE missing=0", "SELECT COUNT(*) FROM annotations WHERE deleted_at IS NULL")]
        (b, a), now = count(con), count(db())
        print(f"good: {files} files, {b} books, {a} highlights and bookmarks (Quire has now: {now[0]} and {now[1]})")


COMMANDS = {"status": (status, 0, 0), "books": (list_books, 0, 1), "marks": (list_marks, 1, 1), "snapshot": (snapshot, 1, 1), "compare": (compare, 1, 1),
            "collections": (collections_, 0, 0), "follow": (follow, 2, 2), "sync": (sync, 0, 0), "zotero-check": (zotero_check, 1, 1),
            "shelf-create": (shelf_create, 1, 1), "shelf-rename": (shelf_rename, 2, 2), "move": (move, 2, 999), "copy": (copy, 2, 2),
            "uncopy": (uncopy, 1, 1), "restore": (restore, 0, 0), "strays": (strays, 0, 0), "waiting": (waiting, 0, 0), "fonts": (fonts, 2, 2), "backup": (backup, 0, 0), "verify-backup": (verify_backup, 0, 0)}


def main(args):
    if not args or args[0] not in COMMANDS:
        print(__doc__)
        return 0 if args in ([], ["help"], ["--help"]) else 2
    fn, least, most = COMMANDS[args[0]]
    rest = args[1:]
    more = {}
    if args[0] in ("copy", "uncopy", "restore") and "--write" in rest:
        rest.remove("--write")
        more["write"] = True
    if not least <= len(rest) <= most or any(r.startswith("--") for r in rest):
        print(f"Wrong number of words after {args[0]}. Names with spaces go in quotation marks.\n{__doc__}")
        return 2
    try:
        return fn(*rest, **more) or 0
    except Stop as e:
        print("STOP:", e, file=sys.stderr)
        return 1
    except Exception as e:      # Quire's own errors come with a message for the reader
        print(f"STOP: {type(e).__name__}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
