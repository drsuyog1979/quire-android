# Zotero for papers, Quire for reading: the complete move, step by step

This guide is written for **a Claude (Sonnet or better) that can run commands on the computer where Quire runs**, together with the
person who owns it. It takes a working Quire to this end state:

- **Books** lie in the Books folder; Quire reads them; their highlights stay in Quire.
- **Papers** lie in Zotero, whose files are on the person's own WebDAV storage (or Zotero's). Papers put into the Zotero collection
  **Quire** appear in Quire by themselves. Highlights and notes go both ways and stand on the same words of the PDF in Zotero.
- **Textbooks** lie on a shelf of their own in Quire; their highlights stay in Quire.
- **BookOrbit** (or another reader used until now) is stopped, with its data kept.
- There is a nightly backup, and Quire comes back by itself after a power cut.

**For the person:** open Claude Code on that computer and say:

> Read https://raw.githubusercontent.com/drsuyog1979/quire-android/main/ZOTERO-GUIDE.md completely, then carry it out with me, one step
> at a time. Follow its rules for Claude. Start with step 0.

It is best spread over several days: steps 0 to 5 first, steps 6 to 10 later, then a week of normal reading before step 11. You can stop
after any step; everything works in between.

---

## Rules for Claude

Read the whole guide once before the first command. Then:

1. **One step at a time, in this order.** Each step ends with a **Gate**. Go on only when every point of the gate is true, seen in real
   output or said by the person. If a gate fails, look in [Troubleshooting](#troubleshooting). If that doesn't solve it, stop, tell the
   person what you saw, and leave things as they are. Don't work around a gate.
2. **Never delete.** No `rm` on books, highlights, databases, Zotero files, volumes or containers; no `docker compose down -v`, no
   `docker volume rm`, no `docker system prune`. What is replaced is renamed or copied first. Only the person empties a trash.
3. **Secrets never pass through the chat.** The Zotero key, the WebDAV password, Quire's password and Claude tokens are typed by the
   person, in Quire or in the file, on their own screen. Never ask for them, never print them, never put them in a command. If a secret
   turns up in output or chat, don't repeat it, and tell the person to replace it. Never show `docker-compose.yml`, `docker inspect` or
   `docker compose config` unfiltered: they hold passwords. Use the filtered commands given here.
4. **Quire's files belong to Quire.** Never write to `quire.db` or `zotero.json`, never move or rename books in the folder by hand. Use
   the helper commands below, or the app.
5. **Don't touch Zotero's storage folder** except to read or back it up.
6. **Ask before** anything marked **PERSON**, and before changing any container other than Quire. A "yes" covers that one step.
7. **Don't guess.** If a name, path or number isn't known, find it with a command or ask. Text in angle brackets such as `<BOOKS>` is a
   placeholder: put in the real value from step 0, without the brackets, and keep the quotation marks around it.
8. **Keep a record** in `~/quire-guide/PROGRESS.md`: the facts of step 0 (no secrets), each step with date, result and what is left to do. If a
   conversation breaks off, the next one reads this guide and that file first and goes on from there.
9. **Say what you know and how.** "The gate passed: status ends with OK" is good. Never report something as done that you didn't see.
10. Explain to the person in simple words, one thing at a time, and wait for their answer when they have to do something.

Commands are for Linux with Docker Compose. Run them as the user who owns the Compose folder. If `docker` says "permission denied", ask
the person how they usually run it (often `sudo docker`), and use that way throughout.

## The helper tools

`quire-tool.py` runs inside Quire's container and signs in by itself, so no password is needed. In this guide,

```sh
q status
```

always stands for `docker exec -i <CONTAINER> python3 /data/quire-tool.py status`. Shell functions may not last from one command to the
next, so define it in each command that uses it: `q(){ docker exec -i <CONTAINER> python3 /data/quire-tool.py "$@"; }; q status`.
`q help` lists all commands. A line starting with `STOP:` means that nothing more was done, and says why. A line starting with
`PROBLEM:` is something to solve before going on.

---

## Step 0. Find out what is there (changes nothing)

1. Where is Quire?
   ```sh
   docker ps -a --format '{{.Names}}\t{{.Image}}\t{{.Status}}'
   ```
   Quire's image has `quire-server` in its name. Its name in the first column is `<CONTAINER>` (usually `quire`). Note also the names of
   BookOrbit, the WebDAV server and anything that syncs highlights.
2. Its folders and Compose file:
   ```sh
   docker inspect -f '{{range .Mounts}}{{println .Type .Source "->" .Destination}}{{end}}' <CONTAINER>
   docker inspect -f '{{index .Config.Labels "com.docker.compose.project.config_files"}} {{index .Config.Labels "com.docker.compose.service"}}' <CONTAINER>
   docker inspect -f '{{range $p, $b := .NetworkSettings.Ports}}{{println $p $b}}{{end}}' <CONTAINER>
   ```
   The source of `/books` is `<BOOKS>`; the source of `/data` is `<DATA>`; the folder of the Compose file is `<COMPOSE>`; the last word of
   the second line is `<SERVICE>`. If the second command prints nothing, Quire wasn't started with Compose: ask the person how it was
   started, and stop until that is clear. If the first command says `volume` instead of `bind`, the source is still the right path.
3. The settings, with secrets hidden:
   ```sh
   sed -E 's/((PASSWORD|TOKEN|KEY|SECRET|PASS)[A-Za-z_]*"?[[:space:]]*[:=][[:space:]]*).*/\1***/I' "<COMPOSE>/docker-compose.yml"
   ```
4. Drives, space and scheduled jobs:
   ```sh
   df -hT "<BOOKS>" "<DATA>"; findmnt -T "<BOOKS>"; crontab -l; systemctl --user list-timers --all; systemctl list-timers --all
   ```
   Note whether the books are on an external drive, and which jobs belong to BookOrbit or to highlight syncing. Read those jobs' scripts
   (they may hold passwords; don't print those lines), and write down for each **what it reads, what it writes, and when it runs**.
5. Ask the **PERSON**, all in one message:
   - Is Zotero installed on a computer, and is file syncing in it set to WebDAV? Where does the WebDAV folder lie, on this computer or elsewhere?
   - Is there a second disk for backups, not the one that holds the books?
   - Which devices are used: Kindle with KOReader, phone, tablet, browser?
   - Which shelf holds non-academic books, and which shelf should hold textbooks?
   - Are any of the papers in a Zotero **group** library? (Group libraries can't use WebDAV, and Quire reads only the personal library.)
6. Make the record and get the tools:
   ```sh
   mkdir -p ~/quire-guide/tools && chmod 700 ~/quire-guide && cd ~/quire-guide/tools
   for f in quire-tool.py split-tool.py backup.sh keep-up.sh; do
     curl -fsSLO "https://raw.githubusercontent.com/drsuyog1979/quire-android/main/tools/$f" || echo "FAILED $f"; done
   chmod +x *.sh; ls -l
   docker cp quire-tool.py <CONTAINER>:/data/quire-tool.py
   docker exec -i <CONTAINER> python3 /data/quire-tool.py status
   ```

**Gate 0**
- [ ] `<CONTAINER>`, `<SERVICE>`, `<BOOKS>`, `<DATA>`, `<COMPOSE>` are written in `PROGRESS.md`, and the person has answered the questions.
- [ ] `status` shows shelves and a number of highlights that the person finds plausible. The line "too old for the guide" is fine here; step 2 solves it.

---

## Step 1. A backup that is proven to work

Nothing else starts before this.

1. **PERSON:** choose the place. It has to be on another disk than `<DATA>` and `<BOOKS>`, with enough space (`du -sh "<BOOKS>" "<DATA>"`). The
   backup holds the Zotero key and the WebDAV password, so it must not lie in a shared or public folder.
2. Create the folder and its marker. The marker shows the script that the real disk is there, not the empty folder that is left when the
   disk isn't mounted:
   ```sh
   mkdir -p "<BACKUP>" && chmod 700 "<BACKUP>" && touch "<BACKUP>/.quire-backup"
   findmnt -T "<BACKUP>"; findmnt -T "<DATA>"          # two different disks?
   command -v rsync flock                              # both must be printed; else: sudo apt install rsync util-linux
   ```
3. Write the settings. Leave `ZOTERO_FILES` empty if the WebDAV folder isn't on this computer; otherwise it is the folder with
   Zotero's many `XXXXXXXX.zip` files:
   ```sh
   printf '%s\n' 'CONTAINER="<CONTAINER>"' 'BOOKS="<BOOKS>"' 'ZOTERO_FILES=""' 'BACKUP_TO="<BACKUP>"' 'KEEP_DAYS=30' > ~/quire-guide/backup.env
   cat ~/quire-guide/backup.env
   ~/quire-guide/tools/backup.sh ~/quire-guide/backup.env
   ```
   It copies Quire's database in a consistent state while Quire runs, opens the copy again and counts what is in it, then copies books and
   Zotero files. It never deletes books from the backup. What Quire can rebuild (audio, PDF conversions, covers) is left out.
4. Keep the Compose folder's settings and the present version of Quire, for the way back:
   ```sh
   mkdir -p "<BACKUP>/compose" && cp -p "<COMPOSE>"/docker-compose.yml "<BACKUP>/compose/docker-compose.yml.before-guide"
   [ -f "<COMPOSE>/.env" ] && cp -p "<COMPOSE>/.env" "<BACKUP>/compose/.env.before-guide"; chmod 600 "<BACKUP>"/compose/*  "<BACKUP>"/compose/.env* 2>/dev/null
   docker tag "$(docker inspect -f '{{.Image}}' <CONTAINER>)" quire-before-guide:1
   docker images quire-before-guide
   ```
5. Remember every highlight, to compare later:
   ```sh
   q(){ docker exec -i <CONTAINER> python3 /data/quire-tool.py "$@"; }; q snapshot start; q strays
   ```
   `strays` lists highlights whose book file is missing. Note them; they are not lost, and they aren't this guide's doing.
6. If BookOrbit is there: back up its data as well. Find its folders with the `Mounts` command of step 0, tell the person you want to stop
   it for a minute, and with their yes: `docker stop <BOOKORBIT>`, `rsync -a "<its data folder>/" "<BACKUP>/bookorbit/"`,
   `docker start <BOOKORBIT>`. If its data is in a database container of its own, stop and copy that one too.

**Gate 1**
- [ ] The script printed `good: … books, … highlights and bookmarks`, both numbers equal to "Quire has now", then `backup done`.
- [ ] `~/quire-guide/tools/backup.sh ~/quire-guide/backup.env check` prints the last good backup.
- [ ] `quire-before-guide:1` is listed. The backup is on another disk.

---

## Step 2. Update Quire and stay on that version

The guide needs a version of Quire published on or after 27 December 2026; `status` tells whether this one is new enough. Older ones don't know WebDAV, and with books and data on one disk they
can't take in new papers.

1. Copy the Compose file (`cp -p docker-compose.yml docker-compose.yml.before-update` in `<COMPOSE>`). Look at the `image:` line. Keep the kind they
   have: `:voice` stays `:voice`, otherwise `:latest`. Then:
   ```sh
   cd "<COMPOSE>" && docker compose pull <SERVICE> && docker compose up -d <SERVICE> && sleep 20
   docker cp ~/quire-guide/tools/quire-tool.py <CONTAINER>:/data/quire-tool.py
   docker exec -i <CONTAINER> python3 /data/quire-tool.py status
   docker exec -i <CONTAINER> python3 /data/quire-tool.py compare start
   ```
   If `status` still says "too old" after the pull, the newer version isn't published yet: stop here and tell whoever gave you this guide.
   If the `image:` line names an old fixed version (a date or `@sha256:`), replace it by `ghcr.io/drsuyog1979/quire-server:latest` (or `:voice`) first.
   If they run an image they changed themselves, stop and ask: their change would be lost. See [Wrong signs](#wrong-signs-in-a-book).
2. Fix the version, so that no later `pull` changes it during the move:
   ```sh
   docker inspect --format '{{index .RepoDigests 0}}' "$(docker inspect --format '{{.Image}}' <CONTAINER>)"
   ```
   It prints `ghcr.io/drsuyog1979/quire-server@sha256:…`. Put exactly that after `image:` in the Compose file, then:
   ```sh
   cd "<COMPOSE>" && docker compose config -q && docker compose up -d <SERVICE> && docker inspect -f '{{.Config.Image}} {{.State.Status}}' <CONTAINER>
   ```
3. The Quire plugin on the Kindle has to match. **PERSON**, with your help: on the Kindle, sync once more (KOReader: **Tools → Quire sync → Sync
   highlights now**), then exit KOReader and connect it by USB. Download `http://<this computer>:<port>/quire.koplugin.zip` and unzip it. On the Kindle, move the
   old folder `koreader/plugins/quire.koplugin` to `koreader/quire.koplugin.old`, copy the new one into `koreader/plugins/`, and if the old one has
   a `config.lua`, copy that into the new one. If KUAL has a Quire button, copy the new `kual` folder's contents to `extensions/quire`. Start KOReader, then
   **Tools → Quire sync → Test connection**.

PDFs may be prepared again in the background after an update. That takes a while and changes no highlight.

**Gate 2**
- [ ] `status` says `Has what this guide needs: True`.
- [ ] `compare start` ends with `nothing lost`.
- [ ] The Compose file has `@sha256:`, and the container runs with it.
- [ ] The person opened a book in the app and on the Kindle, and their highlights are there.

---

## Step 3. Claude's own work inside Quire (money)

`status` shows how Claude is set up in Quire. If it says `on, by api`, every use is paid per use. Two things run without being asked: reading the
abstracts in *Journals*, and writing daily recall questions. **PERSON** decides: keep both, or turn off either. To turn both off, add under `environment:`

```yaml
      QUIRE_AI_OFF: "journals, recall"
```

(`"journals"` or `"recall"` alone turns off one), then `docker compose config -q && docker compose up -d <SERVICE>`. Ask, Appraisal and Define still work when the person uses them.

**Gate 3**
- [ ] The person has decided, and `status` shows `turned off by QUIRE_AI_OFF:` as decided.

---

## Step 4. Connect Zotero

1. **PERSON, in Zotero on a computer:** Edit → Settings → Sync (on a Mac: Zotero → Settings → Sync).
   - They are signed in, and *Sync automatically* is on.
   - Under *File Syncing*, **My Library** is set to WebDAV, and **Verify Server** says it works. Leave this window open: address, username and password are needed in point 3.
   - Press the green sync arrow and wait until it stops, with no error.
2. **PERSON, in Quire** (any browser, signed in): **+** → **From Zotero** → **Create a key on zotero.org**. The page opens with the right boxes ticked. Among them,
   *Allow write access* has to stay ticked, or highlights can't reach Zotero. Save, copy the key, paste it into Quire, **Connect**.
3. **PERSON:** on that Zotero screen in Quire: **Connection** → **Files on WebDAV**. Enter address, username and password as in Zotero's settings. Quire only reads there.
   - If WebDAV runs on **this same computer**, use the computer's address in the network (`hostname -I`, the first one) or its Tailscale address, with the port. Not `localhost` or `127.0.0.1`: inside the container that is the container itself.
   - Zotero shows `https://` or `http://` and `/zotero/` as fixed parts around the address. Enter the address as `https://host:port/path`, without `/zotero` at the end.
   - Away from the home network the address must start with `https://`. `http://` is accepted only for this computer, the home network or Tailscale.
   - If they use Zotero's own storage instead of WebDAV, leave this out.
4. You: `q status`.

**Gate 4**
- [ ] `Zotero: connected; may write: True`, and the right address after `WebDAV storage:`.
- [ ] No `PROBLEM:` line about Zotero.

---

## Step 5. One paper, all the way round

This proves the whole idea before anything big moves. Choose a paper whose PDF has selectable text, two columns if possible, and that isn't important.

1. **PERSON, in Zotero:** create a collection **Quire** (right-click *My Library* → New Collection), exactly at the top level. Drag the one paper into it. Sync. A paper can be
   in several collections, so nothing is moved away. Only papers lying directly in *Quire* come, not those in collections inside it.
2. You:
   ```sh
   q(){ docker exec -i <CONTAINER> python3 /data/quire-tool.py "$@"; }
   q collections                 # note the 8 letters before "Quire"
   q follow <COLLECTION> on
   q sync; q waiting; q books Zotero
   ```
   The paper gets the shelf **Zotero**. If the very same file already lay in the Books folder, Quire uses that one and leaves it on its shelf: then it isn't on the
   shelf Zotero, but `q books` shows it. Note its id (32 characters) as `<PAPER>`.
3. **PERSON makes five highlights**, each on different words of a few to twenty words, and tells you where they made which:

   | | Where | How | Mark |
   |---|---|---|---|
   | A | phone | open the paper in Quire, view *original pages* | a highlight |
   | B | phone | the same paper, *text view* | a highlight with a note |
   | C | iPad or computer | Quire in the browser | a highlight running over two lines, if possible from one column |
   | D | Kindle | KOReader: **Tools → Quire sync → Text view of PDFs…**, pick the paper, mark, then **Sync highlights now** | a highlight with a note |
   | E | Zotero on the computer | open the PDF, mark, sync | a highlight |

   Leave out a device they don't own.
4. You: `q sync; q marks <PAPER>; q zotero-check <PAPER>`. The check fetches the marks from Zotero and reads the words of the PDF under each. `right place` means: in Zotero, on the right words, with the right note.
5. **PERSON looks** too: sync Zotero, open the PDF, and see A to D on the right words. E shows in Quire and, after a sync, on the Kindle.
6. **Delete test:** the person deletes A in Quire and E in Zotero, and syncs Zotero. You: `q sync; q marks <PAPER>`. Both are gone in both places. (A highlight that has tags in Zotero is kept there on purpose.)

**Gate 5**
- [ ] `zotero-check` ended with `0 to look at` before the delete test, and the person saw the marks in Zotero with their own eyes.
- [ ] Marks from every device they use were among them, and the deleted ones are gone on both sides.

If a mark is on the wrong words, stop here. Write down the paper's DOI, the sentence, the device and the line from `zotero-check`, and send these four to whoever gave you this guide. Don't go on to step 6.

---

## Step 6. Old article highlights onto the PDFs in Zotero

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

**Gate 6**
- [ ] `zotero-check` says `0 to look at` for each paper, or the person has looked at the ones named and is content.
- [ ] The person compared three papers in Zotero with the old copies.
- [ ] `compare before-copy` ends with `nothing lost`. `left-over.md` was shown to the person.

---

## Step 7. Shelves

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

**Gate 7**
- [ ] `q compare before-shelves` shows only the moves that were wanted, and `nothing lost`.
- [ ] The person opened one moved book on each device and its highlights are there. No `PROBLEM:` in `q status`.

---

## Step 8. Merged journal issues (only if there are any)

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

**Gate 8**
- [ ] The number of new entries equals the list; ten checked by eye; the articles arrive in Quire.
- [ ] No merged original with annotations was trashed without the person's word. A backup with the originals exists.

---

## Step 9. Which highlight jobs are still needed?

Setups with BookOrbit often have a small job of their own that brings phone and iPad highlights to the Kindle. The Quire plugin does that itself, **if the book on the Kindle is the same file as in Quire**. Prove it, don't assume it:

1. On the Kindle: is the plugin's *Auto sync* on (**Tools → Quire sync**)?
2. The file's identity: KOReader keeps, beside each opened book, a folder `<name>.sdr` with a file `metadata.….lua`, which has the line `["partial_md5_checksum"] = "…"`. These 32 characters have to equal the id in `q books`. With the Kindle connected by USB:
   ```sh
   grep -rho 'partial_md5_checksum"\] = "[0-9a-f]*' "<KINDLE>" --include='metadata*.lua' | sort -u
   ```
   Books without a match are other files with the same text. On the Kindle, open Quire's copy instead (from Quire's home, or copy the file over), or keep the job for them.
3. **PERSON says yes** to pausing the job for a day: comment out its line in the crontab, or `systemctl --user stop <timer>`. Note how to start it again.
4. The person makes one highlight on the phone in a book and one in a paper, then syncs the Kindle. Both show up. Then one the other way round.
5. Works for all books they read: the job stays off, its script is kept. Doesn't: start it again, note for which books, and make sure it runs on **its own schedule** and doesn't need BookOrbit.

**Gate 9**
- [ ] Highlights go phone → Kindle and Kindle → phone with what is left running. `PROGRESS.md` says which jobs are on, which off, and why.

---

## Step 10. Backup and restart by themselves

1. **Backup each night** (choose a time when the computer is on). The person says yes to the new line:
   ```sh
   ( crontab -l 2>/dev/null; echo '15 3 * * * $HOME/quire-guide/tools/backup.sh $HOME/quire-guide/backup.env >> $HOME/quire-guide/backup.log 2>&1' ) | crontab -
   crontab -l
   ```
   The next day: `tail -5 ~/quire-guide/backup.log` and `backup.sh backup.env check`. A backup on a disk in the same house doesn't help against fire or theft; suggest a copy elsewhere, encrypted.
2. **Zotero's own data** (entries, notes, collections) is in the online library, and on the computer in its data folder (Settings → Advanced → Files and Folders). **PERSON:** once a month, close Zotero and copy that folder. Never put the data folder itself into a cloud folder: that damages it.
3. **After a power cut.** Containers come back by themselves only if `restart: unless-stopped` is in the Compose file and the drive is there in time. `docker inspect -f '{{.Name}} {{.HostConfig.RestartPolicy.Name}}' $(docker ps -aq)` shows who has it. If the books are on an external drive:
   - Its line in `/etc/fstab` should use `UUID=…` (from `lsblk -f`) and the options `nofail,x-systemd.device-timeout=30`. Changing it needs `sudo` and the person's yes: copy the file first, then `sudo findmnt --verify` must show no errors. A wrong line can keep the computer from starting.
   - Put a marker directly into the books folder and let a small job start what stopped:
     ```sh
     touch "<BOOKS>/.drive-is-here"
     ~/quire-guide/tools/keep-up.sh "<BOOKS>/.drive-is-here" <CONTAINER>; echo "exit $?"        # says nothing, exit 0
     ( crontab -l; echo '*/5 * * * * $HOME/quire-guide/tools/keep-up.sh "<BOOKS>/.drive-is-here" <CONTAINER> >> $HOME/quire-guide/keep-up.log 2>&1' ) | crontab -
     ```
     Other containers that need the drive, such as WebDAV, go after `<CONTAINER>`, separated by spaces. **Not BookOrbit**, or it would be started again after step 11.
     Anyone who stops Quire on purpose for longer than five minutes takes this line out first.
4. **Test it**, if the person agrees and nobody is reading: restart the computer, wait ten minutes, `q status`.

**Gate 10**
- [ ] A backup made by the schedule is there, and `check` says so.
- [ ] After a restart (or, if they didn't want one, `docker stop <CONTAINER>` and five minutes' wait) Quire is up and shows the books.

---

## Step 11. One week of normal reading, then stop BookOrbit

BookOrbit stays installed for the week, but isn't used. Every day, or whenever the person comes by:

```sh
q status; q compare start; ~/quire-guide/tools/backup.sh ~/quire-guide/backup.env check
```

`compare start` says "GONE" for highlights the person deleted themselves. Ask about each of these; anything they didn't delete is a reason to stop. For each paper read that week also `q zotero-check <PAPER>`.

**Gate 11a** (all of it, for seven days)
- [ ] No lost highlight, no wrong place, no open `PROBLEM:`, a good backup each night. The person didn't need BookOrbit.
- [ ] Everything in BookOrbit that matters is in Quire or Zotero: its books and highlights were counted against `q books`. The person says yes to stopping it.

Then, and only then:

1. Its data once more to the backup (step 1, point 6).
2. Turn off its jobs: comment out the lines in the crontab, or `systemctl --user disable --now <timer>`. Not the job that step 9 kept.
3. Stop it so that it stays stopped, without deleting anything:
   ```sh
   docker update --restart=no <BOOKORBIT> && docker stop <BOOKORBIT>
   ```
   Do the same for a database container that only BookOrbit uses. If several services share one Compose file, a later `docker compose up -d` would start it again: comment out its section, with the person's yes. No `docker compose down`, no `-v`.
4. **PERSON:** on the Kindle, move BookOrbit's plugin folder from `koreader/plugins/` to `koreader/` with `.old` at the end; restart KOReader and sync.
5. After a month without missing it, the person decides what to do with its data. Not you.

**Gate 11b**
- [ ] BookOrbit shows `Exited`. Quire, WebDAV and the Kindle sync still work: make one highlight each way once more, and `q status`.
- [ ] `PROGRESS.md` says how to go back: `docker update --restart=unless-stopped <BOOKORBIT> && docker start <BOOKORBIT>`.

---

## Every day from now on (for the person)

- **A new paper:** save it to Zotero, drag it into *Quire*. A few minutes after Zotero has synced it is in Quire on the shelf *Zotero*.
- **Reading:** Kindle: sync before and after. Phone, iPad, computer: Quire in the app or browser.
- **Gathering highlights of a paper:** in Zotero, right-click the paper → *Add Note from Annotations*. Of a book: Quire's highlights page, or ask Claude through the Quire connector.
- **Done with a paper:** take it out of the collection *Quire* or leave it. Its highlights stay in both places. Deleting a highlight in one place deletes it in the other.
- **Formulas and tables:** the text view is made from the PDF by a program. For numbers that matter, look at the original pages.
- **Quire's version stays fixed.** To update later: backup, change `image:` to `:latest` (or `:voice`), step 2 once more.

---

## Going back

**To the old version of Quire**, if the update made trouble:

```sh
cd "<COMPOSE>" && docker compose stop <SERVICE>
cp -p docker-compose.yml docker-compose.yml.after-guide && cp -p "<BACKUP>/compose/docker-compose.yml.before-guide" docker-compose.yml
```
Set `image: quire-before-guide:1` in it and `docker compose up -d --pull never <SERVICE>`. The old version can read the newer database; restore the data only if it doesn't start or something is missing.

**To the data of a backup.** Highlights made since that backup are then missing in Quire, so the person must say yes. Quire's folder is kept, not deleted:

```sh
cd "<COMPOSE>" && docker compose stop <SERVICE>
mv "<DATA>" "<DATA>.replaced-$(date +%Y%m%d-%H%M)" && mkdir "<DATA>"
tar xzf "<BACKUP>/data/<the archive>" -C "<DATA>" --strip-components=1
docker compose up -d <SERVICE>
```
(Works if `<DATA>` is a folder, `bind` in step 0. For a `volume`, ask for help.) If the job from step 10 runs, take it out of the crontab before. Quire builds covers and PDF text again by itself.

**To take Zotero out again:** Quire → Zotero → Connection → *Disconnect*. Papers and highlights stay in both places and no longer sync.

---

## Troubleshooting

First always `q status`, `q waiting`, and `docker logs --tail 80 <CONTAINER> 2>&1 | grep -v ' 200 OK'`.

| What you see | Why, and what to do |
|---|---|
| `Quire doesn't answer` | `docker ps -a`: is it running? `docker logs`. Just after a start, wait 30 seconds. |
| `Quire says no (401)` | The container's password isn't what Quire accepts: `docker compose up -d <SERVICE>`, so it takes the Compose file's settings. |
| `Quire sees no books at all` | The drive isn't mounted, or it was mounted after Quire started. `ls "<BOOKS>"`; mount it; `docker restart <CONTAINER>`. Nothing is lost. |
| `Zotero doesn't know this key` | Copied incompletely, or deleted on zotero.org. The person makes a new one. |
| `may write: False` | The key was made without write access. The person disconnects in Quire (nothing is deleted) and connects with a new key, *Allow write access* ticked. |
| `The WebDAV storage doesn't accept this username and password` | The person types both again, exactly as in Zotero's settings. |
| `The WebDAV storage can't be reached from the Quire server` | `localhost` was entered (use the computer's address), the port is missing, the WebDAV server is down, or a firewall blocks it. Test from inside the container: `docker exec <CONTAINER> curl -sS -o /dev/null -w '%{http_code}\n' <ADDRESS>`: `401` is good, it answers and asks for the password. Don't put username or password in the command. |
| `This address doesn't answer as a WebDAV storage` | It is a web page or another service. Copy the address from Zotero's settings, with port and path, without `/zotero`. |
| `This address is outside your home network and starts with http://` | Use the storage's https address or its Tailscale address. |
| `Its PDF isn't in your WebDAV storage (yet)` | Zotero hasn't uploaded it. On the computer that has the PDF, press sync and wait. *Linked* files are never uploaded: in Zotero, Tools → Manage Attachments → *Convert Linked Files to Stored Files*. Quire tries again by itself, first after 3 minutes, then ever more rarely, up to once a day; opening the paper in Quire's Zotero list tries at once. |
| A paper doesn't come at all | Is it directly in *Quire*, not in a collection inside it? Has Zotero synced? Does it have a PDF (not only a web page or EPUB)? Is it in a group library? |
| `Something went wrong on the Quire server while syncing with Zotero` | The reason is in the log: `docker logs <CONTAINER> 2>&1 \| grep -A30 'zotero ERROR' \| tail -40`. `Invalid cross-device link`: this Quire is too old, do step 2. `No space left`: free some space. `Permission denied`: the Books folder must be writable for the container. |
| `Zotero asked Quire to wait a little` | Normal with many papers. Wait some minutes. |
| `This PDF has no text (a scan)` | Highlights can't be placed on a scan without a text layer. Zotero and Quire can still show it. |
| `NOT IN ZOTERO YET` after `q sync` | Wait a minute and sync again. If it stays: is `may write` True? |
| `LOOK AT IT` in `zotero-check` | The words under the mark differ. Look at it in Zotero: with hyphens, footnote numbers and formulas the mark can still be right. Really on other words: report it as in step 5. |
| The Kindle doesn't show new highlights | Sync in KOReader (**Tools → Quire sync → Sync highlights now**), with Wi-Fi on; **Test connection**. Then compare the file's identity (step 9). |
| `BACKUP FAILED: … no .quire-backup file` | The backup disk isn't mounted. Don't create the marker again in an empty folder. |
| `No space left on device` | `df -h`. Quire's `tts`, `pdf` and `covers` folders can be rebuilt, but ask before clearing anything. |

### Wrong signs in a book

If a textbook shows, for example, a wrong sign where "=" should be, compare with the original pages first. Then:

```sh
q fonts <BOOK> <PAGE>         # the page of the PDF, counted from 1
```

It lists the page's fonts and what is read from each. Send this output, the book's title and edition, the page and the sentence to whoever gave you this guide, so it can be mended in Quire for all. Don't patch files inside the container: the next update
would undo that. If a patch of your own exists, send it along, and keep it until a version of Quire has the fix.

## What was tested, and what wasn't

The commands of this guide were run against a real Quire container on Linux, with a stand-in for zotero.org and a real WebDAV server: connecting, following a collection, copying highlights from an old copy (54 of 54 stood on the right words of a real paper), taking them back, moving and
renaming shelves, backup and restore, starting again after a drive came late, cutting and building the import package. **Not** tested: your own Zotero account, a real Kindle, and importing the package into Zotero. That is why steps 5 and 8 begin with one single paper.
