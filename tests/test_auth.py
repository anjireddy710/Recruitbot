from streamlit.testing.v1 import AppTest

from auth import check_email, parse_emails
from conftest import APP, TEST_USER


def test_parse_emails_normalises_and_skips_junk():
    assert parse_emails(" Jane@Example.com , bob@x.com; not-an-email,, ") == {"jane@example.com", "bob@x.com"}
    assert parse_emails("") == set()


def test_check_email():
    allowed = {"jane@example.com"}
    assert check_email(allowed, "  JANE@example.com ") == "jane@example.com"
    assert check_email(allowed, "nobody@example.com") is None
    assert check_email(allowed, "") is None


def test_signed_out_visitors_see_only_the_sign_in_form(workdir, monkeypatch):
    monkeypatch.setenv("ALLOWED_EMAILS", TEST_USER)
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert len(at.tabs) == 0 and len(at.text_input) == 1


def test_unknown_email_is_rejected(workdir, monkeypatch):
    monkeypatch.setenv("ALLOWED_EMAILS", TEST_USER)
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input[0].set_value("stranger@example.com")
    at.button[0].click().run()
    assert any("doesn't have access" in e.value for e in at.error)
    assert len(at.tabs) == 0


def test_allowed_email_signs_in_and_sign_out_works(workdir, monkeypatch):
    monkeypatch.setenv("ALLOWED_EMAILS", TEST_USER)
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input[0].set_value(TEST_USER.upper())
    at.button[0].click().run()
    assert not at.exception
    assert at.session_state.auth_user == TEST_USER
    assert len(at.tabs) == 3
    at.button(key="sign_out").click().run()
    assert len(at.tabs) == 0


def test_no_emails_configured_locks_the_app(workdir):
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert len(at.tabs) == 0
    assert any("isn't set up" in w.value for w in at.warning)
