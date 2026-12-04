import sqlite3
from datetime import date, time, timedelta
from unittest import mock

from streamlit.testing.v1 import AppTest

from conftest import APP


def book(at, name, email):
    at.text_input[0].set_value(name)
    at.text_input[1].set_value(email)
    at.date_input[0].set_value(date.today() + timedelta(days=3))
    at.time_input[0].set_value(time(9, 0))
    at.button(key="FormSubmitter:schedule_form-Confirm booking").click().run()


def test_app_loads_without_errors(workdir):
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert [t.label.split()[-1] for t in at.tabs] == ["Assistant", "Schedule", "Candidates"]


def test_chat_answers_an_faq(workdir):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.chat_input[0].set_value("what is the process timeline?").run()
    assert "2–3 weeks" in at.session_state.messages[-1]["content"]


def test_booking_without_email_settings_saves_the_interview(workdir):
    at = AppTest.from_file(APP, default_timeout=60).run()
    book(at, "Jane Doe", "jane@example.com")
    assert not at.exception
    rows = sqlite3.connect(workdir / "recruitbot.db").execute(
        "SELECT candidate_name, email_status FROM interviews").fetchall()
    assert rows == [("Jane Doe", "not sent")]


def test_booking_with_email_settings_sends_confirmation(workdir, monkeypatch):
    monkeypatch.setenv("GMAIL_ADDRESS", "recruiter@example.com")
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "abcd efgh ijkl mnop")
    with mock.patch("smtplib.SMTP_SSL") as smtp_cls:
        at = AppTest.from_file(APP, default_timeout=60).run()
        book(at, "Raj Patel", "raj@example.com")
    assert not at.exception
    assert smtp_cls.called
    status = sqlite3.connect(workdir / "recruitbot.db").execute("SELECT email_status FROM interviews").fetchone()
    assert status == ("sent",)


def test_invalid_email_is_rejected(workdir):
    at = AppTest.from_file(APP, default_timeout=60).run()
    book(at, "Bad", "not-an-email")
    assert any("valid email" in e.value for e in at.error)


def test_deleting_an_interview(workdir):
    at = AppTest.from_file(APP, default_timeout=60).run()
    book(at, "Jane Doe", "jane@example.com")
    at.button(key="ivdel_1").click().run()
    assert sqlite3.connect(workdir / "recruitbot.db").execute("SELECT COUNT(*) FROM interviews").fetchone() == (0,)
