"""Shared pytest fixtures."""
import pytest
import os
from pathlib import Path

@pytest.fixture(autouse=True)
def isolate_data_dir(tmp_path, monkeypatch):
    """Isolate each test's data directory so tests don't pollute real data."""
    test_data = tmp_path / "test_data"
    test_data.mkdir()
    monkeypatch.setenv("ECHO_DATA_DIR", str(test_data))

@pytest.fixture
def mock_telegram(monkeypatch):
    """Disable Telegram for tests."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "")