# Quire

A reading app for your own EPUBs, synced across iPhone, iPad, Android, the web and KOReader on a Kindle. This page has the apps (see Releases) and the server setup.

The server runs on a computer of yours that stays on and serves the
EPUBs in one of your folders. The iPhone, iPad, Android and web apps, and KOReader on a Kindle,
all sync to it: reading position, highlights, notes, bookmarks and the reading log. Nothing
goes to anyone else's server.

You need:
- a computer that stays on: a Linux PC, a Mac, a NAS or a Raspberry Pi 4/5 with Docker;
- a folder of EPUBs. Subfolders become shelves. If KOReader keeps its `.sdr` folders next to
  the books (Syncthing works well for this), Quire also reads their highlights and finished
  dates.

## 1. Start the server (Docker)

Make a folder, put [`docker-compose.yml`](docker-compose.yml) from this page in it, and change the two lines
marked `EDIT`:
- your books folder;
- `QUIRE_PASSWORD`, which you will type into the apps and the Kindle.

Then run:

```sh
docker compose up -d
```

Open `http://<computer's address>:8787` in a browser and sign in with the password.

On a Raspberry Pi or ARM Mac the same image works. For the natural read-aloud voice, change
the image tag to `:voice`.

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
  `https://github.com/drsuyog1979/quire-android`. You can also download the APK from
  [Releases](https://github.com/drsuyog1979/quire-android/releases).
- **iPhone / iPad:** download the latest `ios-v…` IPA from Releases (listed as a pre-release). Sideload it with
  Sideloadly or AltStore using your own Apple ID. With a free Apple ID, it must be re-signed every
  7 days.

On first launch, enter your server address. A fallback address, such as the home Wi-Fi one,
is optional. Then sign in with your password. Long-press the app icon and choose
**Server settings** to change the address later.

## 4. Kindle (KOReader)

1. Download `http://<server>:8787/quire.koplugin.zip`, unzip it, and copy the
   `quire.koplugin` folder to `koreader/plugins/` on the Kindle. Restart KOReader.
2. Open a book, then go to **Tools → Quire sync**. Set the server address and the password. This
   syncs highlights, notes, bookmarks and reading time.
3. Go to **Tools → Progress sync**:
   - set **Custom sync server** to the same address;
   - register or log in with any username and the same password;
   - turn on auto sync, set **sync every N pages** to about 5, and choose **Binary** document
     matching.

## 5. Optional extras

All of these are set with environment variables in `docker-compose.yml` or `quire.env`. Restart
Quire after a change.

| What | Setting |
|---|---|
| Natural read-aloud voice (Kokoro) | `:voice` image and `QUIRE_TTS_ENGINE=kokoro` (downloads ~330 MB once; a 4-core PC reads about 2–3× faster than real time) |
| Claude features: Ask the book (spoiler-free), X-Ray, Define, "What next?" | `QUIRE_AI=api` and `ANTHROPIC_API_KEY=…` (Anthropic API, pay-per-use) |
| Tell Claude who you are | `QUIRE_READER="Asha, a teacher who reads history and crime"`, `QUIRE_TASTE="Alternates fiction and non-fiction"` |
| Time zone for KOReader dates | `TZ` or `QUIRE_TZ`, e.g. `Asia/Kolkata` |

## Updating

```sh
docker compose pull && docker compose up -d
```

The apps reload themselves when the server changes.
