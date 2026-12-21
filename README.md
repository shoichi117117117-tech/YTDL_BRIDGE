# yt-dlp Bridge (Docker)

A lightweight Flask-based web bridge designed to receive YouTube links (via iOS Shortcuts or web clients), trigger automated `yt-dlp` audio downloads, and feed them into a `beets` media management pipeline — all containerized for easy deployment on Linux.

---

## Features

- **Docker-First:** Runs natively in Linux containers; no PowerShell or Windows required.
- **Asynchronous Execution:** Spawns background threads via Flask so your API never blocks or times out.
- **Smart Archiving:** Uses `yt-dlp` download archives to prevent duplicate downloads.
- **Automated Ingestion:** Automatically triggers `beets` import, fingerprinting, lyrics, and metadata cleanup.
- **Navidrome Integration:** Shares the same music directory with Navidrome for instant streaming.

---

## Project Structure

```text
ytdl-bridge/
├── Dockerfile                  # Multi-stage build with uv
├── docker-compose.yml          # ytdl-bridge + Navidrome stack
├── .env.example                # Environment template (copy to .env)
├── .dockerignore               # Exclude dev/test files from image
├── pyproject.toml              # Python dependencies (Flask, yt-dlp, beets, gunicorn)
├── src/ytdl_bridge/
│   ├── app.py                  # Flask API (GET /, POST /download)
│   ├── config.py               # Environment-based settings
│   ├── pipeline.py             # yt-dlp + beets subprocess logic
│   └── executor.py             # Background thread dispatcher
└── config/beets/
    └── config.yaml             # beets config (gitignored)
```

---

## Setup & Installation

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/ytdl-bridge.git
cd ytdl-bridge
```

### 2. Create Environment File

```bash
cp .env.example .env
# Edit .env and fill in your values:
# - UID/GID: must match your host user (run `id` to see)
# - MUSIC_DIR: absolute path to your music folder (e.g., /home/you/music)
# - ACOUSTID_API_KEY: required for beets chroma fingerprinting
```

### 3. Create the Music Directory

```bash
mkdir -p "$MUSIC_DIR"
# If MUSIC_DIR is /home/you/music, ensure it's owned by your user:
# sudo chown -R $UID:$GID "$MUSIC_DIR"
```

### 4. Build & Run

```bash
docker compose build
docker compose up -d
```

### 5. Verify

```bash
curl http://localhost:5000/
# → {"service":"ytdl-bridge","status":"online"}
```

---

## Usage

Send a `POST` request to your endpoint with a JSON payload containing the YouTube URL:

```bash
curl -X POST http://localhost:5000/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=..."}'
```

Response:
```json
{
  "status": "success",
  "message": "Download triggered in background",
  "url": "https://www.youtube.com/watch?v=..."
}
```

The audio will be downloaded, tagged, and appear in Navidrome (http://localhost:4533) once the pipeline completes.

---

## Configuration

### Environment Variables (`.env`)

| Variable | Default | Description |
|---|---|---|
| `UID` | `1000` | Host user ID (must match your local user for file ownership) |
| `GID` | `1000` | Host group ID |
| `MUSIC_DIR` | (required) | Absolute path to your music library (bind-mounted to `/music`) |
| `YTDL_PORT` | `5000` | Port for ytdl-bridge API |
| `NAVIDROME_PORT` | `4533` | Port for Navidrome web UI |
| `ACOUSTID_API_KEY` | (required) | Your [AcoustID API key](https://acoustid.org/api-key) (for beets fingerprinting) |
| `STAGING_DIR` | `/data/staging` | Temporary download location (named volume) |
| `ARCHIVE_FILE` | `/data/downloaded_archive.txt` | yt-dlp archive file (persists across runs) |
| `LOG_FILE` | `/data/stacher_import.log` | Log file location |

### beets Config (`config/beets/config.yaml`)

- The `config.yaml` is mounted from your repo into the container.
- The AcoustID API key placeholder `ACOUSTID_API_KEY_PLACEHOLDER` is replaced at container startup by injecting the `.env` value into a generated `config.yaml` (see **AcoustID Key** below).
- To change beets behavior, edit this file before running `docker compose up`.

---

## AcoustID API Key

The `beets` `chroma` plugin requires a valid [AcoustID API key](https://acoustid.org/api-key). You have two options:

### Option A: Inject at Runtime (Recommended)

Replace `ACOUSTID_API_KEY_PLACEHOLDER` in `config/beets/config.yaml` with your key before first run:

```bash
sed -i "s/ACOUSTID_API_KEY_PLACEHOLDER/${ACOUSTID_API_KEY}/" config/beets/config.yaml
docker compose up -d
```

Add this `sed` command to your `.env`-loading script or a small `entrypoint.sh` wrapper if you prefer automation.

### Option B: Manual Edit

Open `config/beets/config.yaml`, find the `acoustid` section, and replace:

```yaml
acoustid:
  apikey: ACOUSTID_API_KEY_PLACEHOLDER
```

with your real key:

```yaml
acoustid:
  apikey: your_actual_acoustid_api_key_here
```

Then rebuild:

```bash
docker compose build --no-cache
docker compose up -d
```

---

## Architecture & Data Flow

1. **iOS Shortcuts / Web Client** → sends `POST /download` with YouTube URL.
2. **ytdl-bridge (Flask API)** → receives request, spawns background thread, returns `202 Accepted`.
3. **yt-dlp** → downloads audio to `/data/staging`, writes to archive at `/data/downloaded_archive.txt`.
4. **beets** → imports the audio, runs fingerprinting (`fpcalc`), queries MusicBrainz, embeds lyrics (LRCLib), fetches cover art.
5. **Music Library** → files are moved to `/music` (bind-mounted to host), Navidrome indexes them.

---

## Common Pitfalls

| Issue | Solution |
|---|---|
| Files owned by root (Navidrome can't read) | Ensure `UID`/`GID` in `.env` match your host user (`id` command). Pre-create `MUSIC_DIR` with correct ownership. |
| `beet import` fails with "not found" | Check `MUSIC_DIR` is a valid path, and `STAGING_DIR` is writable. |
| No songs appear in Navidrome | Navidrome rescans hourly by default; trigger manual rescan via UI or wait up to 1 hour. |
| `ACOUSTID_API_KEY` missing | Fingerprinting fails; get a free key at https://acoustid.org/api-key and inject via Option A or B above. |
| Download never completes | Check logs: `docker compose logs -f ytdl-bridge` |

---

## Logs & Debugging

```bash
# View bridge logs
docker compose logs -f ytdl-bridge

# View Navidrome logs
docker compose logs -f navidrome

# Check volume state
docker compose exec ytdl-bridge ls -la /data
docker compose exec ytdl-bridge ls -la /music
```

---

## Maintenance

```bash
# Update the stack
git pull
docker compose build
docker compose up -d

# Stop services (data persists)
docker compose down

# Remove volumes (⚠️ deletes all music and DBs)
docker compose down -v
```

---

## License

MIT License — see `LICENSE` for details.
