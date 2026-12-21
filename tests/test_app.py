"""Tests for the Flask app."""
from unittest.mock import patch

import pytest
from ytdl_bridge.app import create_app
from ytdl_bridge.executor import trigger_download_async


@pytest.fixture
def client():
    """Create a test client for the Flask app."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index(client):
    """Test the index endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "online"
    assert data["service"] == "ytdl-bridge"


def test_download_success(client):
    """Test the /download endpoint with a valid URL."""
    response = client.post(
        "/download",
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
    )
    assert response.status_code == 202
    data = response.get_json()
    assert data["status"] == "success"
    assert "Download triggered" in data["message"]
    assert data["url"] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


def test_download_no_url(client):
    """Test the /download endpoint without a URL."""
    response = client.post("/download", json={})
    assert response.status_code == 400
    data = response.get_json()
    assert "error" in data


def test_download_invalid_json(client):
    """Test the /download endpoint with invalid JSON."""
    response = client.post(
        "/download",
        data="not json",
        content_type="application/json",
    )
    assert response.status_code == 400


@patch("ytdl_bridge.executor.trigger_download_async")
def test_download_exception(mock_trigger, client):
    """Test the /download endpoint when trigger raises an exception."""
    mock_trigger.side_effect = Exception("Simulated error")
    response = client.post(
        "/download",
        json={"url": "https://www.youtube.com/watch?v=test"},
    )
    # The endpoint catches the exception in the thread, so the API still returns 202
    # But the thread exception is logged (this is acceptable for async background jobs)
    assert response.status_code == 202
