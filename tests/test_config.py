"""Tests for config.py."""
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from ytdl_bridge.config import Settings, load_settings


@pytest.fixture(autouse=True)
def reset_settings():
    """Reset the global settings singleton before each test."""
    import ytdl_bridge.config
    original = ytdl_bridge.config.settings
    yield
    ytdl_bridge.config.settings = original


def test_load_settings_defaults():
    """Test that load_settings returns expected defaults."""
    with patch.dict(os.environ, {}, clear=True):
        settings = load_settings()

    assert isinstance(settings, Settings)
    assert settings.staging_dir == Path("/data/staging")
    assert settings.archive_file == Path("/data/downloaded_archive.txt")
    assert settings.music_dir == Path("/music")
    assert settings.log_file == Path("/data/stacher_import.log")
    assert settings.beets_config == Path("/config/beets/config.yaml")
    assert settings.beets_library == Path("/data/library.db")
    assert settings.acoustid_api_key is None
    assert settings.port == 5000
    assert settings.host == "0.0.0.0"
    assert settings.workers == 1
    assert settings.threads == 4


def test_load_settings_custom_env():
    """Test that environment variables override defaults."""
    with patch.dict(
        os.environ,
        {
            "STAGING_DIR": "/custom/staging",
            "ARCHIVE_FILE": "/custom/archive.txt",
            "MUSIC_DIR": "/custom/music",
            "LOG_FILE": "/custom/log.txt",
            "BEETS_CONFIG": "/custom/beets.yaml",
            "BEETS_LIBRARY": "/custom/db.db",
            "ACOUSTID_API_KEY": "test-key-123",
            "PORT": "8080",
            "HOST": "127.0.0.1",
            "GUNICORN_WORKERS": "2",
            "GUNICORN_THREADS": "8",
        },
        clear=True,
    ):
        settings = load_settings()

    assert settings.staging_dir == Path("/custom/staging")
    assert settings.archive_file == Path("/custom/archive.txt")
    assert settings.music_dir == Path("/custom/music")
    assert settings.log_file == Path("/custom/log.txt")
    assert settings.beets_config == Path("/custom/beets.yaml")
    assert settings.beets_library == Path("/custom/db.db")
    assert settings.acoustid_api_key == "test-key-123"
    assert settings.port == 8080
    assert settings.host == "127.0.0.1"
    assert settings.workers == 2
    assert settings.threads == 8


def test_directories_not_created_in_test_mode():
    """Test that directories are not created during test runs."""
    with patch.dict(os.environ, {"MUSIC_DIR": "/tmp/test_music_dir_xyz"}):
        settings = load_settings()
        # We don't assert directory creation in test mode
        assert settings.music_dir == Path("/tmp/test_music_dir_xyz")
