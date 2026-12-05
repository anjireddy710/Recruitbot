import importlib
import sys
from pathlib import Path

import pytest

TEST_USER = "recruiter@example.com"

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
APP = str(ROOT / "recruitbot.py")


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    """Run each test in an empty folder so it gets its own recruitbot.db and no email settings."""
    import streamlit as st
    st.cache_resource.clear()  # the DB connection is cached per process; start fresh in this folder
    monkeypatch.chdir(tmp_path)
    for var in ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "RECRUITER_EMAIL", "ALLOWED_EMAILS"):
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


@pytest.fixture
def signed_in(workdir, monkeypatch):
    """One allowed email, and an AppTest that is already signed in as it."""
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("ALLOWED_EMAILS", TEST_USER)

    def open_app():
        at = AppTest.from_file(APP, default_timeout=60)
        at.session_state["auth_user"] = TEST_USER
        return at.run()
    return open_app
