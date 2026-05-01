"""Shared test fixtures."""
import os
import sys
from pathlib import Path

# Make backend/ importable when running pytest from repo root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Use a sqlite-compatible config for unit tests that don't need a real DB
os.environ.setdefault("SECRET_KEY", "test-secret-key-very-long-and-not-real-32bytes")
os.environ.setdefault(
    "CAMERA_PASSWORD_ENCRYPTION_KEY", "test-camera-key-very-long-32bytes!!"
)

import pytest


@pytest.fixture
def settings():
    from app.config import get_settings

    return get_settings()
