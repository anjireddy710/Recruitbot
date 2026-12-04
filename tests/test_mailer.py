import smtplib
from datetime import datetime
from unittest import mock
from zoneinfo import ZoneInfo

import pytest

from mailer import EmailError, Interview, MailConfig, build_ics, build_message, send_interview_confirmation

CFG = MailConfig(address="recruiter@example.com", app_password="abcdefghijklmnop", recruiter="")
IV = Interview("jane@example.com", "Jane Doe", datetime(2026, 12, 10, 9, 0, tzinfo=ZoneInfo("America/Los_Angeles")),
               45, "Video call", "https://meet.google.com/abc-defg-hij", "Bring your portfolio.")


def test_calendar_invite_uses_utc_times_and_request_method():
    ics = build_ics(IV, CFG.address, CFG.from_name)
    assert "METHOD:REQUEST" in ics
    assert "DTSTART:20261210T170000Z" in ics  # 9:00 PST
    assert "DTEND:20261210T174500Z" in ics    # + 45 minutes
    assert all(len(line.encode()) <= 75 for line in ics.split("\r\n"))


def test_message_has_text_html_and_calendar_parts():
    msg = build_message(IV, CFG)
    assert msg["To"] == "Jane Doe <jane@example.com>"
    assert "9:00 AM" in msg["Subject"]
    types = [part.get_content_type() for part in msg.walk()]
    assert {"text/plain", "text/html", "text/calendar"} <= set(types)
    assert "Join meeting" in msg.get_body(("html",)).get_content()


def test_send_emails_candidate_and_bccs_recruiter():
    with mock.patch("smtplib.SMTP_SSL") as smtp_cls:
        send_interview_confirmation(IV, CFG)
    smtp = smtp_cls.return_value.__enter__.return_value
    smtp.login.assert_called_once_with("recruiter@example.com", "abcdefghijklmnop")
    assert smtp.send_message.call_args.kwargs["to_addrs"] == ["jane@example.com", "recruiter@example.com"]


def test_bad_login_gives_a_friendly_error():
    with mock.patch("smtplib.SMTP_SSL") as smtp_cls:
        smtp_cls.return_value.__enter__.return_value.login.side_effect = smtplib.SMTPAuthenticationError(535, b"no")
        with pytest.raises(EmailError, match="App Password"):
            send_interview_confirmation(IV, CFG)


def test_unconfigured_email_is_refused():
    with pytest.raises(EmailError, match="isn't set up"):
        send_interview_confirmation(IV, MailConfig("", "", ""))
