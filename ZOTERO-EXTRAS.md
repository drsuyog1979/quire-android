# Extras to the Zotero guide

Each part stands alone and is optional. **Do steps 0 to 5 of [ZOTERO-GUIDE.md](ZOTERO-GUIDE.md) first**; its rules for Claude, placeholders and helper tools apply here
unchanged, and so do its *Going back* and *Troubleshooting*. Before each part run `backup.sh` once more.

| Part | For whom |
|---|---|
| A | You use Claude inside Quire with an API key and want to limit the cost |
| B | You have highlights on old copies of papers, in Quire or BookOrbit |
| C | You want to sort books onto shelves or rename one |
| D | You have PDFs that hold a whole journal issue |
| E | You have a job of your own that carries highlights to the Kindle |
| F | You want to stop using BookOrbit |

**For the person:** say to Claude:

> Read https://raw.githubusercontent.com/drsuyog1979/quire-android/main/ZOTERO-GUIDE.md and ZOTERO-EXTRAS.md in the same place, then do part B with me. Follow the guide's rules for Claude.

---

## Part A. Claude's own work inside Quire (money)

`status` shows how Claude is set up in Quire. If it says `on, by api`, every use is paid per use. Two things run without being asked: reading the
abstracts of papers added straight to Quire (of a Zotero paper only when its page is opened), and writing daily recall questions. **PERSON** decides: keep both, or turn off either. To turn both off, add under `environment:`

```yaml
      QUIRE_AI_OFF: "journals, recall"
```

(`"journals"` or `"recall"` alone turns off one), then `docker compose config -q && docker compose up -d <SERVICE>`. Ask, Appraisal and Define still work when the person uses them.

**Gate A**
- [ ] The person has decided, and `status` shows `turned off by QUIRE_AI_OFF:` as decided.

---

## Part B. Old article highlights onto the PDFs in Zotero

For papers read until now as EPUB or PDF copies in Quire, or in BookOrbit. The old copies stay as they are; only copies of the highlights are made.

1. **PERSON:** put the papers whose highlights matter into the collection *Quire* and sync. You: `q sync; q waiting`. Many papers come a few at a time, so repeat until `waiting` says 0 or only names papers without a PDF.
2. You: `q books` lists all books with ids, shelves and numbers of highlights. Make a table: old copy with highlights → paper on the shelf *Zotero*. Match by title, then compare authors. Show the table to the **PERSON** and let them confirm it. Leave out what has no sure partner.
3. Back up (`backup.sh`), then `q snapshot before-copy`.
4. For each pair, first look, then write:
   ```sh
   q copy <OLD> <PAPER>                # writes nothing: shows what it would do
   q copy <OLD> <PAPER> --write
   ```
   Every line it prints is an exception. `whole` (not listed one by one) and `by its ends` are placed. `not found`, `stands in the paper N times` and `too short to be sure` are **not** placed: collect them in
   `~/quire-guide/left-over.md` with paper and sentence, for the person to mark by hand. Usually these are formulas and tables. If more than a fifth of one paper isn't found, it is probably another version of the paper: ask before writing.
   Running it twice does no harm: what was copied stays `copied before`.
5. Highlights that exist **only in BookOrbit**: read them from a copy of its database, never from the live one, or from its export. Write for each paper a file `<DATA>/guide/<name>.json`:
   ```json
   [{"text": "the exact highlighted words", "note": "or leave out", "color": "yellow", "created_at": "2026-05-01T10:00:00Z"}]
   ```
   then `q copy <name>.json <PAPER>` as above. Compare the number in the file with the number in BookOrbit first.
6. `q sync`, then `q zotero-check <PAPER>` for **every** paper copied to.
7. To take the copies of one paper back, here and in Zotero: `q uncopy <PAPER>` shows them, `q uncopy <PAPER> --write` deletes only what `copy` made. They can't be copied again afterwards, so do this only if it really went wrong.

**Gate B**
- [ ] `zotero-check` says `0 to look at` for each paper, or the person has looked at the ones named and is content.
- [ ] The person compared three papers in Zotero with the old copies.
- [ ] `compare before-copy` ends with `nothing lost`. `left-over.md` was shown to the person.

---

## Part C. Shelves

A shelf is a folder in Books. Highlights belong to the file's content, not to its place, so they stay when a book moves. Close books on the Kindle before, and sync it.

1. `q snapshot before-shelves`.
2. **Textbooks that are only in Zotero** and should be read as books: the person exports or saves the PDF from Zotero into the Books folder's textbook shelf, or adds it in Quire with **+**. They shouldn't be in the collection *Quire* as well: a book linked to Zotero sends its highlights there.
3. `q books` → write a list "book → shelf" for textbooks and chapters. **PERSON confirms the list line by line.** Then:
   ```sh
   q shelf-create "<TEXTBOOK SHELF>"                    # only if it isn't there
   q move "<TEXTBOOK SHELF>" <BOOK> <BOOK> <BOOK>
   ```
4. Rename the shelf of non-academic books, for example General to Books. If the new name exists already, move the books there instead:
   ```sh
   q shelf-rename "General" "Books"
   ```
   *Zotero*, *Journals* and *Unsorted* keep their names; Quire looks for them.
5. If the Books folder is synced to the Kindle (Syncthing), let it finish, then open one moved book there. If books were copied to the Kindle by hand, they stay as they are and still sync.

**Gate C**
- [ ] `q compare before-shelves` shows only the moves that were wanted, and `nothing lost`.
- [ ] The person opened one moved book on each device and its highlights are there. No `PROBLEM:` in `q status`.

---

## Part D. Merged journal issues (only if there are any)

One PDF that holds many articles becomes one Zotero entry per article. The merged files are only read.

1. **Which ones?** The person lists the merged files. **A merged file with annotations in Zotero stays**, unless the person decides otherwise. Files that can't be cut reliably stay as *Full issue*. Later finds go into a Zotero collection **To split**.
2. `mkdir -p "<DATA>/split"`, copy the merged PDFs there (copies, with simple file names), and:
   ```sh
   docker cp ~/quire-guide/tools/split-tool.py <CONTAINER>:/data/split-tool.py
   s(){ docker exec -i <CONTAINER> python3 /data/split-tool.py "$@"; }; s; s pages issue1.pdf 1 10
   ```
   If "permission denied" comes, the folder belongs to the container's user: `docker exec <CONTAINER> mkdir -p /data/split` and `docker cp issue1.pdf <CONTAINER>:/data/split/`.
3. Write `<DATA>/split/articles.json` as the tool's help describes (`s` without anything prints it). `first` and `last` count the PDF's pages, not the printed ones. Take title, authors and DOI **from the page itself**, not from memory.
   Where one article ends and the next begins on the same page, that page belongs to both. If an earlier trial already made such a list, turn it into this form and let the check test it.
4. `s check articles.json`. It tests the page ranges, looks for each title on its first page, and asks Crossref whose DOI it is. Correct what is wrong. What can't be known (no DOI, no author) stays empty. Never invent one.
   Pages in no article should be covers, advertisements or contents: look at them with `s pages`.
5. **Test import with one article:**
   ```sh
   s build articles.json test1 --only 1
   docker cp <CONTAINER>:/data/split/test1 ~/quire-guide/test1
   ```
   **PERSON:** copy the folder `test1` to the computer with Zotero, keeping `import.ris` and the PDF together. In Zotero: File → Import → *A file* → `import.ris`; tick *Place imported collections and items into new collection*;
   if it asks about files, choose *Copy files to the Zotero storage folder*. The new entry must have a PDF under it that opens and isn't marked as a link (a small chain on the icon). Sync, and drag it into *Quire*: `q sync; q waiting`
   must bring it in. If the entry comes without its PDF: delete this one test entry, and instead import the RIS and drag each PDF onto its entry; with many articles, ask for help first.
6. **All:** `s build articles.json all`, copy, import the same way into a new collection. Count: as many entries as the list has, each with a PDF. The person looks at ten at random: does title match PDF?
7. If a merged file was read in Quire and has highlights there: for each of its articles in Quire, `q copy <MERGED> <ARTICLE>`, look, then `--write`. "Not found" is normal here: those lie in the other articles.
8. **PERSON:** wait until Zotero has synced all files and `backup.sh` ran once more. Then move the merged originals to Zotero's trash. Zotero empties items from its trash by itself after 30 days, unless that is turned off in its settings; until then they can be restored.

**Gate D**
- [ ] The number of new entries equals the list; ten checked by eye; the articles arrive in Quire.
- [ ] No merged original with annotations was trashed without the person's word. A backup with the originals exists.

---

## Part E. Which highlight jobs are still needed?

Setups with BookOrbit often have a small job of their own that brings phone and iPad highlights to the Kindle. **With Quire Reader none is needed**: it gets books and highlights from Quire itself; only do points 3 to 5. The Quire plugin in KOReader does it too, **if the book on the Kindle is the same file as in Quire**. Prove it, don't assume it:

1. On the Kindle: is the plugin's *Auto sync* on (**Tools → Quire sync**)?
2. The file's identity: KOReader keeps, beside each opened book, a folder `<name>.sdr` with a file `metadata.….lua`, which has the line `["partial_md5_checksum"] = "…"`. These 32 characters have to equal the id in `q books`. With the Kindle connected by USB:
   ```sh
   grep -rho 'partial_md5_checksum"\] = "[0-9a-f]*' "<KINDLE>" --include='metadata*.lua' | sort -u
   ```
   Books without a match are other files with the same text. On the Kindle, open Quire's copy instead (from Quire's home, or copy the file over), or keep the job for them.
3. **PERSON says yes** to pausing the job for a day: comment out its line in the crontab, or `systemctl --user stop <timer>`. Note how to start it again.
4. The person makes one highlight on the phone in a book and one in a paper, then syncs the Kindle. Both show up. Then one the other way round.
5. Works for all books they read: the job stays off, its script is kept. Doesn't: start it again, note for which books, and make sure it runs on **its own schedule** and doesn't need BookOrbit.

**Gate E**
- [ ] Highlights go phone → Kindle and Kindle → phone with what is left running. `PROGRESS.md` says which jobs are on, which off, and why.

---

## Part F. One week of normal reading, then stop BookOrbit

BookOrbit stays installed for the week, but isn't used. Every day, or whenever the person comes by:

```sh
q status; q compare start; ~/quire-guide/tools/backup.sh ~/quire-guide/backup.env check
```

`compare start` says "GONE" for highlights the person deleted themselves. Ask about each of these; anything they didn't delete is a reason to stop. For each paper read that week also `q zotero-check <PAPER>`.

**Gate F1** (all of it, for seven days)
- [ ] No lost highlight, no wrong place, no open `PROBLEM:`, a good backup each night. The person didn't need BookOrbit.
- [ ] Everything in BookOrbit that matters is in Quire or Zotero: its books and highlights were counted against `q books`. The person says yes to stopping it.

Then, and only then:

1. Its data once more to the backup (step 1, point 6).
2. Turn off its jobs: comment out the lines in the crontab, or `systemctl --user disable --now <timer>`. Not the job that part E kept.
3. Stop it so that it stays stopped, without deleting anything:
   ```sh
   docker update --restart=no <BOOKORBIT> && docker stop <BOOKORBIT>
   ```
   Do the same for a database container that only BookOrbit uses. If several services share one Compose file, a later `docker compose up -d` would start it again: comment out its section, with the person's yes. No `docker compose down`, no `-v`.
4. **PERSON:** on the Kindle, move BookOrbit's plugin folder from `koreader/plugins/` to `koreader/` with `.old` at the end; restart KOReader and sync.
5. After a month without missing it, the person decides what to do with its data. Not you.

**Gate F2**
- [ ] BookOrbit shows `Exited`. Quire, WebDAV and the Kindle sync still work: make one highlight each way once more, and `q status`.
- [ ] `PROGRESS.md` says how to go back: `docker update --restart=unless-stopped <BOOKORBIT> && docker start <BOOKORBIT>`.

