import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
APP = str(ROOT / "recruitbot.py")


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    """Run each test in an empty folder so it gets its own recruitbot.db and no email settings."""
    import streamlit as st
    st.cache_resource.clear()  # the DB connection is cached per process; start fresh in this folder
    monkeypatch.chdir(tmp_path)
    for var in ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "RECRUITER_EMAIL"):
        monkeypatch.delenv(var, raising=False)
    return tmp_path


@pytest.fixture
def rb(workdir):
    """Import recruitbot.py's helper functions (Streamlit runs in bare mode, no browser needed)."""
    sys.modules.pop("recruitbot", None)
    module = importlib.import_module("recruitbot")
    module.get_conn.clear()
    yield importlib.reload(module)
    module.get_conn.clear()
