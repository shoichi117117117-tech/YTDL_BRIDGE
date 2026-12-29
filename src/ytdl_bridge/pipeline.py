"""Background pipeline: download with yt-dlp and ingest with beets."""
import subprocess
import sys
from pathlib import Path
from threading import Lock

from .config import settings


# In-memory lock for per-URL deduplication (works with --workers 1, threads > 0)
_download_locks: dict[str, Lock] = {}
_global_lock = Lock()


def get_url_lock(url: str) -> Lock:
    """Get or create a per-URL lock to prevent duplicate concurrent downloads."""
    with _global_lock:
        if url not in _download_locks:
            _download_locks[url] = Lock()
        return _download_locks[url]


def trigger_download(youtube_url: str) -> None:
    """Run the full pipeline: yt-dlp → check archive → beet import."""
    lock = get_url_lock(youtube_url)
    with lock:
        _download_and_ingest(youtube_url)


def _log(msg: str) -> None:
    """Append to log file (same behavior as PS1 scripts)."""
    with open(settings.log_file, "a", encoding="utf-8") as f:
        f.write(f"[{__name__}] {msg}\n")


def _download_and_ingest(youtube_url: str) -> None:
    """Execute download and import steps."""
    _log(f"Starting pipeline for URL: {youtube_url}")

    # Ensure staging directory exists
    settings.staging_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Download with yt-dlp
    output_file = settings.staging_dir / "%(uploader)s - %(title)s.%(ext)s"
    cmd = [
        "yt-dlp",
        "--remote-components", "ejs:github",
        "--no-playlist",
        "--download-archive", str(settings.archive_file),
        "-x", "--audio-format", "mp3",
        "--restrict-filenames",
        "--embed-thumbnail",
        "--convert-thumbnails", "jpg",
        "--add-metadata",
        "--embed-metadata",
        "--no-mtime",
        "-o", str(output_file),
        youtube_url,
    ]

    _log(f"Running: yt-dlp with archive {settings.archive_file}")
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)

    # Decode output (yt-dlp always writes UTF-8)
    stdout = result.stdout
    stderr = result.stderr

    # Check if already in archive (skip)
    if "has already been recorded in the archive" in stdout:
        _log("URL already in archive; skipping download.")
        return

    if result.returncode != 0:
        _log(f"yt-dlp failed with code {result.returncode}")
        _log(f"stderr: {stderr}")
        raise RuntimeError(f"yt-dlp failed: {stderr}")

    _log("yt-dlp download completed successfully.")

    # Step 2: Run beets import (quiet, non-interactive)
    # Beets will move files from staging to music_dir per config
    beet_cmd = [
        "beet",
        "-c", str(settings.beets_config),
        "import",
        "-q",
        str(settings.staging_dir),
    ]
    _log("Running: beet import")
    beet_result = subprocess.run(
        beet_cmd,
        capture_output=True,
        text=True,
        check=False,
    )

    if beet_result.returncode != 0:
        _log(f"beets import failed with code {beet_result.returncode}")
        _log(f"stderr: {beet_result.stderr}")
        # Don't raise — we don't want to block the API; log and continue
    else:
        _log("beets import completed.")

    # Step 3: Backfill empty album fields with track title
    # Same command pattern as PS1: beet modify -y "album::^$" album='$title'
    modify_cmd = [
        "beet",
        "-c", str(settings.beets_config),
        "modify",
        "-y",
        "album::^$",
        "album=$title",
    ]
    _log("Running: beet modify to backfill empty album tags")
    modify_result = subprocess.run(
        modify_cmd,
        capture_output=True,
        text=True,
        check=False,
    )
    if modify_result.returncode != 0:
        _log(f"beets modify failed with code {modify_result.returncode}")
    else:
        _log("beets modify completed.")


if __name__ == "__main__":
    # Simple CLI for manual testing
    if len(sys.argv) != 2:
        print(f"Usage: python -m ytdl_bridge.pipeline <youtube_url>", file=sys.stderr)
        sys.exit(1)
    trigger_download(sys.argv[1])
