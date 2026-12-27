#!/usr/bin/env python3
"""Helper for the guide ZOTERO-GUIDE.md: cuts merged journal issues into articles that Zotero can import.
It runs inside the Quire container and never changes or deletes the merged files:

    docker exec -i quire python3 /data/split-tool.py COMMAND

  pages FILE.pdf [FROM TO]    the first lines of each page, to find where articles begin
  check articles.json         tests the list: pages, overlaps, titles in the text, DOIs at Crossref
  build articles.json OUT     makes the folder OUT with one PDF per article and import.ris
        [--only N]            only article number N of the list, for the test import

Everything lies in /data/split: the merged PDFs, articles.json, and OUT. articles.json is a list like
[{"file": "merged.pdf", "first": 5, "last": 12, "title": "…", "authors": ["Byron, Ada"], "journal": "…",
  "year": "2024", "volume": "12", "issue": "3", "pages": "101-108", "doi": "10.1000/xyz"}]
first and last count the pages of the PDF file from 1. Only file, first, last and title must be there;
leave out what isn't known instead of guessing it.
"""
import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

import pypdfium2

ROOT = os.path.join(os.environ.get("QUIRE_DATA", "/data"), "split")


class Stop(Exception):
    pass


def inside(name):
    path = os.path.realpath(os.path.join(ROOT, name))
    if not path.startswith(os.path.realpath(ROOT) + os.sep):
        raise Stop(f"{name} isn't inside {ROOT}")
    return path


def opened(name):
    try:
        return pypdfium2.PdfDocument(inside(name))
    except FileNotFoundError:
        raise Stop(f"There is no {name} in {ROOT}")
    except pypdfium2.PdfiumError as e:
        raise Stop(f"{name} can't be opened: {e}")


def text(pdf, i):
    return pdf[i].get_textpage().get_text_range()


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s or "").lower() if c.isalnum())


def same(a, b):
    return difflib.SequenceMatcher(None, plain(a), plain(b), autojunk=False).ratio()


def articles(name):
    try:
        with open(inside(name), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError) as e:
        raise Stop(f"{name} can't be read: {e}")
    if not isinstance(got, list) or not got:
        raise Stop(f"{name} must be a list of articles.")
    for n, a in enumerate(got, 1):
        if miss := [k for k in ("file", "first", "last", "title") if not a.get(k)]:
            raise Stop(f"Article {n} has no {', '.join(miss)}.")
        if not isinstance(a["first"], int) or not isinstance(a["last"], int):
            raise Stop(f"Article {n}: first and last must be numbers.")
        if not isinstance(a.get("authors", []), list):
            raise Stop(f"Article {n}: authors must be a list, one entry per person.")
    return got


def pages(name, first="1", last=None):
    pdf = opened(name)
    for i in range(max(1, int(first)), min(int(last or len(pdf)), len(pdf)) + 1):
        lines = [" ".join(x.split()) for x in text(pdf, i - 1).splitlines() if x.strip()]
        print(f"--- page {i} of {len(pdf)}\n    " + ("\n    ".join(x[:110] for x in lines[:6]) or "(no text)"))


def crossref(doi):
    """The registered title; None when the DOI isn't known; Stop when Crossref can't be asked."""
    req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe=""), headers={"User-Agent": "split-tool"})
    for wait in (2, 5, None):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                m = json.loads(r.read())["message"]
            return " ".join((m.get("title") or [""]) + (m.get("subtitle") or []))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if wait is None:
                raise Stop(f"Crossref answers with an error ({e.code}). Try again later.")
        except OSError as e:
            if wait is None:
                raise Stop(f"Crossref can't be reached: {e}")
        time.sleep(wait)


def check(name):
    got, bad, pdfs, used = articles(name), 0, {}, {}

    def say(n, what):
        nonlocal bad
        bad += 1
        print(f"LOOK AT article {n} ({got[n - 1]['title'][:60]}): {what}")

    seen = {}
    for n, a in enumerate(got, 1):
        pdf = pdfs.get(a["file"]) or pdfs.setdefault(a["file"], opened(a["file"]))
        if not 1 <= a["first"] <= a["last"] <= len(pdf):
            say(n, f"pages {a['first']} to {a['last']} aren't in the file, which has {len(pdf)}")
            continue
        for p in range(a["first"], a["last"] + 1):
            used.setdefault(a["file"], {}).setdefault(p, []).append(n)
        words, first = plain(a["title"]), plain(text(pdf, a["first"] - 1))
        if words not in first and words[:40] not in first:
            say(n, f"its title isn't in the text of page {a['first']}")
        if not a.get("authors"):
            say(n, "no authors")
        doi = (a.get("doi") or "").strip()
        if not doi:
            say(n, "no DOI")
            continue
        if not re.fullmatch(r"10\.\d{4,9}/\S+", doi):
            say(n, f"“{doi}” isn't a DOI (it begins with 10. and has no https://)")
            continue
        if doi.lower() in seen:
            say(n, f"same DOI as article {seen[doi.lower()]}")
        seen.setdefault(doi.lower(), n)
        there = crossref(doi)
        if there is None:
            say(n, f"Crossref doesn't know the DOI {doi}")
        elif same(there, a["title"]) < .8 and not (len(plain(a["title"])) > 15 and plain(there).startswith(plain(a["title"]))):
            say(n, f"the DOI {doi} belongs to “{there[:120]}”")
        time.sleep(.2)
    for f, by in used.items():
        twice = sorted(p for p, who in by.items() if len(who) > 1)
        free = [p for p in range(1, len(pdfs[f]) + 1) if p not in by]
        print(f"{f}: {len(pdfs[f])} pages; in no article: {', '.join(map(str, free)) or 'none'}" + (f"; in two articles: {', '.join(map(str, twice))}" if twice else ""))
    print(f"{len(got)} articles, {bad} points to look at")
    return 1 if bad else 0


def ris(a, pdf):
    clean = lambda v: " ".join(str(v).split())
    rows = [("TY", "JOUR"), ("TI", a["title"])] + [("AU", x) for x in a.get("authors", [])]
    rows += [(t, a[k]) for t, k in (("T2", "journal"), ("PY", "year"), ("VL", "volume"), ("IS", "issue"), ("DO", "doi")) if a.get(k)]
    if a.get("pages"):
        sp, _, ep = str(a["pages"]).replace("–", "-").partition("-")
        rows += [("SP", sp)] + ([("EP", ep)] if ep else [])
    return "".join(f"{t}  - {clean(v)}\r\n" for t, v in rows + [("L1", pdf)]) + "ER  - \r\n\r\n"


def build(name, out, only=None):
    got, to = articles(name), inside(out)
    if os.path.exists(to):
        raise Stop(f"{out} exists already. Take another name.")
    if only and not 1 <= int(only) <= len(got):
        raise Stop(f"The list has the articles 1 to {len(got)}.")
    os.makedirs(to)
    all_ris, pdfs, n = "", {}, 0
    for i, a in enumerate(got, 1):
        if only and i != int(only):
            continue
        pdf = pdfs.get(a["file"]) or pdfs.setdefault(a["file"], opened(a["file"]))
        if not 1 <= a["first"] <= a["last"] <= len(pdf):
            raise Stop(f"Article {i}: these pages aren't in {a['file']}. Run check first.")
        stem = re.sub(r"[^A-Za-z0-9]+", "-", unicodedata.normalize("NFKD", a["title"]).encode("ascii", "ignore").decode()).strip("-")[:70].strip("-") or "article"
        fn = f"{i:03d}-{stem}.pdf"      # plain letters only: Zotero looks the file up by this name
        new = pypdfium2.PdfDocument.new()
        new.import_pages(pdf, list(range(a["first"] - 1, a["last"])))
        new.save(os.path.join(to, fn))
        back = pypdfium2.PdfDocument(os.path.join(to, fn))
        if len(back) != a["last"] - a["first"] + 1 or plain(text(back, 0)) != plain(text(pdf, a["first"] - 1)):
            raise Stop(f"{fn} didn't come out right.")
        all_ris += ris(a, fn)
        n += 1
    with open(os.path.join(to, "import.ris"), "w", encoding="utf-8", newline="") as f:
        f.write(all_ris)
    print(f"{n} articles in {to}: import.ris and the PDFs beside it, which have to stay together")


def main(args):
    try:
        if args[:1] == ["pages"] and len(args) in (2, 4):
            return pages(*args[1:]) or 0
        if args[:1] == ["check"] and len(args) == 2:
            return check(args[1])
        if args[:1] == ["build"] and (len(args) == 3 or len(args) == 5 and args[3] == "--only"):
            return build(args[1], args[2], args[4] if len(args) == 5 else None) or 0
    except Stop as e:
        print("STOP:", e, file=sys.stderr)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
