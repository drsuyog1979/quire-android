# Quire

A reading app for your own EPUBs and PDFs, synced across iPhone, iPad, Android, the web and KOReader on a Kindle. This page has the apps (see [Releases](https://github.com/drsuyog1979/quire-android/releases)) and the server setup.

The server runs on a computer of yours that stays on and serves the
EPUBs and PDFs in one of your folders. The iPhone, iPad, Android and web apps, and KOReader on a Kindle,
all sync to it: reading position, highlights, notes, bookmarks and the reading log. Nothing
goes to anyone else's server.

What you get:
- a reader with themes, pinch-to-zoom text, bookmarks, a contents and highlights sheet, and
  reading statistics (time per day, streaks, pace) that include the Kindle;
- **PDFs** as one book with two views: the original pages, or the text reflowed to fit the
  screen. Highlights and position sync with KOReader. Scanned PDFs are read with OCR
  (English);
- read-aloud with the phone's voices, or a natural server voice you can download for offline
  listening;
- a reading log, a commonplace book of every highlight, and Goodreads-style export;
- optionally, Claude: an **Ask** chat for each book, X-Ray, word meanings and "What next?"
  suggestions (see section 5).

You need:
- a computer that stays on: a Linux PC, a Mac, a NAS or a Raspberry Pi 4/5 with Docker;
- a folder of EPUBs and PDFs. Subfolders become shelves. If KOReader keeps its `.sdr` folders next to
  the books (Syncthing works well for this), Quire also reads their highlights and finished
  dates.

## 1. Start the server (Docker)

Make a folder and put [`docker-compose.yml`](docker-compose.yml) in it. Then change the lines
marked `EDIT`:
- your books folder;
- `QUIRE_PASSWORD`, which you will type into the apps, the Kindle and the Claude connector;
- your time zone.

Then run:

```sh
docker compose up -d
```

Open `http://<computer's address>:8787` in a browser and sign in with the password.

The image runs on ordinary PCs and on ARM machines (Raspberry Pi 4/5, Apple Silicon).

## 2. Reach it from outside the house

The simplest way is [Tailscale](https://tailscale.com). Install it on the server and on your
phone, then use the server's Tailscale address, e.g. `http://my-pc:8787`.

For an https address that also works on the Kindle away from home, use Tailscale Funnel:

```sh
tailscale funnel --bg 8787
```

This gives an address like `https://my-pc.tailnet.ts.net`. A Cloudflare tunnel works too. Don't
put Cloudflare Access in front of it, because KOReader can't sign in through it. Quire's
password does the protecting.

## 3. Phones and tablets

- **Android:** in [Obtainium](https://github.com/ImranR98/Obtainium), add
  `https://github.com/drsuyog1979/quire-android`. You can also download the APK from that page.
- **iPhone / iPad:** download the latest `ios-v…` IPA from the same page (listed as a pre-release). Sideload it with
  Sideloadly or AltStore using your own Apple ID. With a free Apple ID, it must be re-signed every
  7 days.

Use the latest Android app (0.5.1 or later), so **+** in the library can add EPUBs and PDFs from the phone.

On first launch, enter your server address. A fallback address, such as the home Wi-Fi one,
is optional. Then sign in with your password. Long-press the app icon and choose
**Server settings** to change the address later.

## 4. Kindle (KOReader)

1. Download `http://<server>:8787/quire.koplugin.zip`, unzip it, and copy the
   `quire.koplugin` folder to `koreader/plugins/` on the Kindle. Restart KOReader.
2. Open a book, then go to **Tools → Quire sync**. Set the server address and the password. This
   syncs highlights, notes, bookmarks and reading time, for EPUBs and PDFs.
3. Go to **Tools → Progress sync**:
   - set **Custom sync server** to the same address;
   - register or log in with any username and the same password;
   - turn on auto sync, set **sync every N pages** to about 5, and choose **Binary** document
     matching.

## 5. Optional extras

Each extra is one or two lines in `docker-compose.yml`. Uncomment them, then run
`docker compose up -d` again.

### Natural read-aloud voice

Use the `quire-server:voice` image and set `QUIRE_TTS_ENGINE: "kokoro"`. The first start
downloads about 330 MB. A 4-core PC reads 2–3× faster than real time, and Quire builds whole
chapters ahead so you can listen offline. Without this, read-aloud uses the phone's own voices.

### Claude features: Ask the book, X-Ray, Define and Words, What next?

- **Ask**: an open-ended chat with Claude for each book. It knows the book, your place and your
  highlights, can search the web, and keeps the conversation on your server. Asking again after
  a restart or on another device carries on from there. `QUIRE_CHAT_MODEL` picks the model
  (default: Sonnet). With an API key, Claude sees the text up to your page rather than the whole book.
- **X-Ray**: people, places and ideas so far.
- **Define**: a word's meaning in its sentence, saved to your Words list.
- **What next?**: suggestions from your reading log, based on what you finished, set aside,
  rated and highlighted.

These appear once Claude is set up, in one of two ways:

1. **Your Claude subscription (Pro or Max)**, with no API costs. Make a sign-in token:
   ```sh
   docker exec -it quire claude setup-token
   ```
   This opens a sign-in link. When you finish, it prints a token that starts with
   `sk-ant-oat01-`. Put it in `docker-compose.yml`:
   ```yaml
   QUIRE_AI: "cli"
   CLAUDE_CODE_OAUTH_TOKEN: "sk-ant-oat01-..."
   ```
2. **An Anthropic API key** (pay per use, from console.anthropic.com):
   ```yaml
   QUIRE_AI: "api"
   ANTHROPIC_API_KEY: "sk-ant-api03-..."
   ```

To make the answers fit you, also add `QUIRE_READER` (who you are) and `QUIRE_TASTE`
(what you like):
```yaml
QUIRE_READER: "Asha, a teacher who reads history and crime novels"
QUIRE_TASTE: "Alternates fiction and non-fiction; fiction must move fast."
```

Where to find them: the ✦ button at the top of the reader opens Ask, X-Ray and Words. When you
select text, **Define** and **Ask** appear. **What next?** is at the top of the Reading log, the
chart button in the library.

### Claude connector: ask Claude about your library

This lets Claude (claude.ai and the Claude apps) read your library, reading log, highlights,
words and Ask chats. You can then ask things like "What did I highlight about habits?" or "Suggest my
next book". It needs a public **https** address that reaches port 8106. With Tailscale Funnel:

```sh
tailscale funnel --bg --https=8443 8106
```

Set it in `docker-compose.yml`, then run `docker compose up -d`:
```yaml
QUIRE_MCP_BASE_URL: "https://my-pc.tailnet.ts.net:8443"
QUIRE_READER_NAME: "Asha"
```

To add it, go to Claude → **Settings → Connectors → Add custom connector**. Name it Quire and use
the URL `https://my-pc.tailnet.ts.net:8443/mcp`. Click **Connect**, enter your Quire password,
and allow it. In a chat, turn Quire on in the tools menu.

### Time zone

Set `TZ` (e.g. `Asia/Kolkata`), so that KOReader's reading dates land on the right day.

## Updating

```sh
docker compose pull && docker compose up -d
```

The apps reload themselves when the server changes. When an update mentions the Kindle,
download `quire.koplugin.zip` again and replace the folder on the Kindle (your settings
are kept in KOReader, not in that folder).
