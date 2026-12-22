import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import os

import pytest


@pytest.fixture(autouse=True)
def no_real_ai_key(monkeypatch):
    """Tests never call the real AI service, even if a local .env holds a key."""
    monkeypatch.setenv("ADAPTION_API_KEY", "")
