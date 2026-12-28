# Zotero for papers, Quire for books

**One rule: everything has one home.**

| | Where the original is | What to back up |
|---|---|---|
| **Papers**, their highlights and notes | **Zotero**. What you mark in Quire is sent there through Zotero's own interface. | your Zotero data, and its WebDAV files |
| **Books**, their highlights and notes | **Quire**: the Books folder, and one small file, `highlights.db` | these two |
| Kindle, phone, tablet, browser | nowhere: they are only windows onto the two above | nothing |

`highlights.db` is a plain SQLite file with every highlight and note and the book each belongs to. Quire keeps it up to date by itself. It can be copied at any time and opened
without Quire. KOReader's `.sdr` folders on the Kindle are its own scratch notes: nothing depends on them once the Kindle has synced.

Two things to know:
- A paper has its home in Zotero only if it **came from Zotero**. So save papers to Zotero, not to Quire's **+**.
- A highlight made offline, or on the Kindle, reaches Zotero when that device has synced with Quire. If Zotero can't take one, Quire says so under **Zotero › Connection**, and it stays safe in `highlights.db`.

This guide has six steps, 0 to 5, and that is all most people need. Moving old highlights, tidying shelves, splitting merged journal issues and leaving BookOrbit are
separate parts in [ZOTERO-EXTRAS.md](ZOTERO-EXTRAS.md), each only if wanted, in any week.

**For the person:** open Claude Code on the computer where Quire runs and say:

> Read https://raw.githubusercontent.com/drsuyog1979/quire-android/main/ZOTERO-GUIDE.md completely, then carry it out with me, one step
> at a time. Follow its rules for Claude. Start with step 0.

You can stop after any step; everything works in between.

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
   - Which devices are used: Kindle (is KOReader on it?), phone, tablet, browser?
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
6. If BookOrbit or another reader is there: back up its data as well. Find its folders with the `Mounts` command of step 0, tell the person you want to stop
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
3. **The Kindle** (skip this without one). **PERSON** chooses, with your help:
   - **Quire Reader**, Quire's own reader, new since 27 December 2026. It is simpler: highlights are saved at once and there are no `.sdr` folders. KOReader stays
     installed and unchanged beside it, so one can always go back. So far it has been used on one Kindle, a Voyage. Install it with section 4 of the
     [README](https://github.com/drsuyog1979/quire-android#4-kindle), step by step, starting with a last sync in KOReader. The server's address is `http://<this computer>:<port>`.
     **PERSON** types the password into `server.txt`; you never see that file.
   - **KOReader with the Quire plugin**, as before. Sync once more (**Tools → Quire sync → Sync highlights now**), exit KOReader and connect the Kindle by USB. Download
     `http://<this computer>:<port>/quire.koplugin.zip` and unzip it. On the Kindle, move the old folder `koreader/plugins/quire.koplugin` to `koreader/quire.koplugin.old`, copy the new
     one into `koreader/plugins/`, and if the old one has a `config.lua`, copy that into the new one. If KUAL has a Quire button, copy the contents of the new `kual` folder to
     `extensions/quire`. Start KOReader, then **Tools → Quire sync → Test connection**.

   Later versions of either come over Wi-Fi with **Update Quire** on its home.

PDFs may be prepared again in the background after an update. That takes a while and changes no highlight.

**Gate 2**
- [ ] `status` says `Has what this guide needs: True`.
- [ ] `compare start` ends with `nothing lost`.
- [ ] The Compose file has `@sha256:`, and the container runs with it.
- [ ] The person opened a book in the app and on the Kindle, and their highlights are there.

---

## Step 3. Connect Zotero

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

**Gate 3**
- [ ] `Zotero: connected; may write: True`, and the right address after `WebDAV storage:`.
- [ ] No `PROBLEM:` line about Zotero.

---

## Step 4. One paper, all the way round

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
   The paper gets the shelf **Zotero**; in the app and on the Kindle it shows under **Journals**. If the very same file already lay in the Books folder, Quire uses that one and leaves it on its shelf: then it isn't on the
   shelf Zotero, but `q books` shows it. Note its id (32 characters) as `<PAPER>`.
3. **PERSON makes five highlights**, each on different words of a few to twenty words, and tells you where they made which:

   | | Where | How | Mark |
   |---|---|---|---|
   | A | phone | open the paper in Quire, view *original pages* | a highlight |
   | B | phone | the same paper, *text view* | a highlight with a note |
   | C | iPad or computer | Quire in the browser | a highlight running over two lines, if possible from one column |
   | D | Kindle | Quire Reader: Wi-Fi on, ☰ → **Refresh the library**, open the paper from Journals, mark, close it. Or KOReader: **Tools → Quire sync → Text view of PDFs…**, pick the paper, mark, then **Sync highlights now** | a highlight with a note |
   | E | Zotero on the computer | open the PDF, mark, sync | a highlight |

   Leave out a device they don't own.
4. You: `q sync; q marks <PAPER>; q zotero-check <PAPER>`. The check fetches the marks from Zotero and reads the words of the PDF under each. `right place` means: in Zotero, on the right words, with the right note.
5. **PERSON looks** too: sync Zotero, open the PDF, and see A to D on the right words. E shows in Quire and, after a sync, on the Kindle.
6. **Delete test:** the person deletes A in Quire and E in Zotero, and syncs Zotero. You: `q sync; q marks <PAPER>`. Both are gone in both places. (A highlight that has tags in Zotero is kept there on purpose.)

**Gate 4**
- [ ] `zotero-check` ended with `0 to look at` before the delete test, and the person saw the marks in Zotero with their own eyes.
- [ ] Marks from every device they use were among them, and the deleted ones are gone on both sides.

If a mark is on the wrong words, stop here. Write down the paper's DOI, the sentence, the device and the line from `zotero-check`, and send these four to whoever gave you this guide. Don't go on to part B.

---

## Step 5. Backup and restart by themselves

What has to survive is short: the Books folder, `highlights.db`, and Zotero with its files. The script saves these, and Quire's working data as well.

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
     Other containers that need the drive, such as WebDAV, go after `<CONTAINER>`, separated by spaces. **Not BookOrbit**, or it would be started again after part F of the extras.
     Anyone who stops Quire on purpose for longer than five minutes takes this line out first.
4. **Test it**, if the person agrees and nobody is reading: restart the computer, wait ten minutes, `q status`.

**Gate 5**
- [ ] A backup made by the schedule is there, and `check` says so.
- [ ] After a restart (or, if they didn't want one, `docker stop <CONTAINER>` and five minutes' wait) Quire is up and shows the books.

---

## Every day from now on (for the person)

- **A new paper:** save it to Zotero, drag it into *Quire*. A few minutes after Zotero has synced it is in Quire under *Journals*. There, "By journal" groups the papers by journal, and Under way, Unread and Read narrow them down.
- **Reading:** Kindle: have Wi-Fi on when you begin and when you stop, so that it syncs. Phone, iPad, computer: Quire in the app or browser.
- **Gathering highlights of a paper:** in Zotero, right-click the paper → *Add Note from Annotations*. Of a book: Quire's highlights page, or ask Claude through the Quire connector.
- **What to back up by hand,** should you ever want to: the Books folder, `highlights.db` in Quire's data folder, and Zotero.
- **Done with a paper:** take it out of the collection *Quire* or leave it. Its highlights stay in both places. Deleting a highlight in one place deletes it in the other.
- **Formulas and tables:** the text view is made from the PDF by a program. For numbers that matter, look at the original pages.
- **Quire's version stays fixed.** To update later: back up (step 5), change `image:` to `:latest` (or `:voice`), step 2 once more.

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
(Works if `<DATA>` is a folder, `bind` in step 0. For a `volume`, ask for help.) If the job from step 5 runs, take it out of the crontab before. Quire builds covers and PDF text again by itself.

**Only the highlights**, for example into a new Quire, or when some are missing. This needs nothing but one `highlights.db`, from Quire's data folder or from
`<BACKUP>/highlights/`. Nothing Quire has is changed, and what was deleted on purpose stays deleted. Highlights whose home is Zotero come back from Zotero. Add the books first:

```sh
docker exec -i <CONTAINER> python3 /data/quire-tool.py restore         < "<the highlights.db>"     # only shows what it would do
docker exec -i <CONTAINER> python3 /data/quire-tool.py restore --write < "<the highlights.db>"
```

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
| `… highlight(s) only in Quire, not in Zotero` | The line names each and says why. *It stands on no words of the PDF*: a mark on a figure or a scan; mark the words beside it instead. *Zotero refused it*: change its note or colour once, so that it is sent again; if it stays, report it as in step 4. They are safe in `highlights.db`. |
| `LOOK AT IT` in `zotero-check` | The words under the mark differ. Look at it in Zotero: with hyphens, footnote numbers and formulas the mark can still be right. Really on other words: report it as in step 4. |
| Quire Reader doesn't start, or doesn't connect | See the end of its part in section 4 of the [README](https://github.com/drsuyog1979/quire-android#4-kindle). KOReader works as before. |
| The Kindle doesn't show new highlights | In Quire Reader: Wi-Fi on, ☰ → **Refresh the library**, then open the book again. In KOReader: sync (**Tools → Quire sync → Sync highlights now**), with Wi-Fi on; **Test connection**. Then compare the file's identity (part E of the extras). |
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
renaming shelves, backup and restore, starting again after a drive came late, cutting and building the import package. **Not** tested: your own Zotero account, a real Kindle, and importing the package into Zotero. That is why step 4, and part D of the extras, begin with one single paper.
