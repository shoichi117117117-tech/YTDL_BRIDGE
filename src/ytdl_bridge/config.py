"""Configuration loaded from environment variables."""
from dataclasses import dataclass
import os
from pathlib import Path


@dataclass
class Settings:
    staging_dir: Path
    archive_file: Path
    music_dir: Path
    log_file: Path
    beets_config: Path
    beets_library: Path
    acoustid_api_key: str | None = None
    port: int = 5000
    host: str = "0.0.0.0"
    workers: int = 1
    threads: int = 4


# Environment-based settings
def load_settings() -> Settings:
    staging_dir = Path(os.environ.get("STAGING_DIR", "/data/staging"))
    archive_file = Path(os.environ.get("ARCHIVE_FILE", "/data/downloaded_archive.txt"))
    music_dir = Path(os.environ.get("MUSIC_DIR", "/music"))
    log_file = Path(os.environ.get("LOG_FILE", "/data/stacher_import.log"))
    beets_config = Path(os.environ.get("BEETS_CONFIG", "/config/beets/config.yaml"))
    beets_library = Path(os.environ.get("BEETS_LIBRARY", "/data/library.db"))
    acoustid_api_key = os.environ.get("ACOUSTID_API_KEY")
    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "0.0.0.0")
    workers = int(os.environ.get("GUNICORN_WORKERS", 1))
    threads = int(os.environ.get("GUNICORN_THREADS", 4))

    # Ensure directories exist (only when running in container context)
    # Don't create directories in tests or on host without proper setup
    import sys
    if "pytest" not in sys.argv[0] and os.environ.get("PYTEST_CURRENT_TEST") is None:
        for d in [staging_dir, music_dir, beets_config.parent]:
            d.mkdir(parents=True, exist_ok=True)

    return Settings(
        staging_dir=staging_dir,
        archive_file=archive_file,
        music_dir=music_dir,
        log_file=log_file,
        beets_config=beets_config,
        beets_library=beets_library,
        acoustid_api_key=acoustid_api_key,
        port=port,
        host=host,
        workers=workers,
        threads=threads,
    )


# Singleton instance - created at module import time
settings = load_settings()
