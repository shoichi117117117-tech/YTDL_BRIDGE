"""Tests for the pipeline module."""
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from ytdl_bridge.config import Settings
from ytdl_bridge.pipeline import _download_and_ingest, trigger_download


@pytest.fixture
def mock_env():
    """Mock environment and file system for pipeline tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)

        # Mock the config to use temp directory
        with patch(
            "ytdl_bridge.pipeline.settings",
            Settings(
                staging_dir=tmpdir_path / "staging",
                archive_file=tmpdir_path / "archive.txt",
                music_dir=tmpdir_path / "music",
                log_file=tmpdir_path / "log.txt",
                beets_config=tmpdir_path / "beets.yaml",
                beets_library=tmpdir_path / "library.db",
                acoustid_api_key=None,
            ),
        ):
            yield tmpdir_path


def test_trigger_download_writes_archive(mock_env):
    """Test that trigger_download writes to the archive file.
    
    Note: yt-dlp creates the archive file when it first runs. This test
    verifies the archive file path is correctly used by checking that
    the subprocess was called with the correct archive file argument.
    """
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="INFO: Download complete",
            stderr="",
        )
        trigger_download("https://www.youtube.com/watch?v=test123")

    # Verify subprocess was called 3 times (yt-dlp, beet import, beet modify)
    assert mock_run.call_count == 3

    # First call should be yt-dlp with the archive file argument
    yt_dlp_call = mock_run.call_args_list[0][0][0]
    assert "--download-archive" in yt_dlp_call
    archive_idx = yt_dlp_call.index("--download-archive")
    assert str(mock_env / "archive.txt") == yt_dlp_call[archive_idx + 1]


def test_trigger_download_skip_archived(mock_env):
    """Test that already archived URLs are skipped."""
    # Create archive file with the URL already recorded
    archive_file = mock_env / "archive.txt"
    archive_file.write_text("https://www.youtube.com/watch?v=already-downloaded\n")

    with patch("subprocess.run") as mock_run:
        # Mock subprocess to return the "already in archive" message
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="has already been recorded in the archive",
            stderr="",
        )
        trigger_download("https://www.youtube.com/watch?v=already-downloaded")

    # subprocess.run should have been called but the URL was skipped
    # Only the first yt-dlp call is made, beets is not triggered
    assert mock_run.call_count == 1
    # Verify the yt-dlp call was made
    call_args = mock_run.call_args[0][0]
    assert "--download-archive" in call_args


def test_trigger_download_handles_subprocess_failure(mock_env):
    """Test that subprocess failures are logged and raised."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(
            returncode=1,
            stdout="",
            stderr="Error: Unable to download",
        )
        with pytest.raises(RuntimeError, match="yt-dlp failed"):
            trigger_download("https://www.youtube.com/watch?v=fail")


def test_pipeline_performs_log(mock_env):
    """Test that the pipeline writes to the log file."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="INFO: Download complete",
            stderr="",
        )
        trigger_download("https://www.youtube.com/watch?v=test123")

    # Log file should be created with at least some content
    assert (mock_env / "log.txt").exists()
    content = (mock_env / "log.txt").read_text()
    assert "Starting pipeline" in content
    assert "yt-dlp" in content
