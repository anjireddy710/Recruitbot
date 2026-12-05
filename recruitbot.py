"""Ethic Core — fair, skills-first hiring assistant (Streamlit)."""
import html
import os
import re
import sqlite3
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import docx
import pandas as pd
import streamlit as st
from PyPDF2 import PdfReader

from auth import check_email, parse_emails
from mailer import EmailError, Interview, MailConfig, send_interview_confirmation

LOGO_PNG = str(Path(__file__).parent / "assets" / "logo.png")
st.set_page_config(page_title="Ethic Core · Talent Intelligence Platform", page_icon=LOGO_PNG, layout="wide")

CAREERS_URL = "https://www.iconma.com/career"
LINKEDIN_URL = "https://www.linkedin.com/in/ethicruit/"


def setting(name, default=""):
    """Read a setting from .streamlit/secrets.toml, falling back to environment variables (e.g. on Render)."""
    try:
        value = st.secrets.get(name)
    except Exception:  # no secrets file
        value = None
    return str(value or os.environ.get(name, default)).strip()


MAIL = MailConfig(address=setting("GMAIL_ADDRESS"), app_password=setting("GMAIL_APP_PASSWORD").replace(" ", ""),
                  recruiter=setting("RECRUITER_EMAIL"),
                  from_name=setting("MAIL_FROM_NAME", "Ethic Core Recruiting"))
TZ_NAME = setting("TIMEZONE", "America/Los_Angeles")
try:
    TZ = ZoneInfo(TZ_NAME)
except Exception:
    TZ_NAME, TZ = "UTC", ZoneInfo("UTC")
INTERVIEW_MODES = ["Video call", "Phone call", "On-site"]


# ===============================
# RENDER HELPERS & ICONS
# ===============================
def render(markup: str) -> None:
    """Render HTML via st.markdown without markdown treating indented lines as code blocks."""
    st.markdown("\n".join(line.strip() for line in markup.splitlines() if line.strip()),
                unsafe_allow_html=True)


_ICONS = {  # Lucide icon paths (24x24, stroke-based)
    "core": '<path d="M12 2.2 20.5 7.1v9.8L12 21.8l-8.5-4.9V7.1Z"/><path d="m8.4 12.3 2.6 2.6 4.8-5.2" stroke-width="2.4"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "sparkles": '<path d="M12 3l1.9 5.8L20 10l-6.1 1.2L12 17l-1.9-5.8L4 10l6.1-1.2z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "layers": '<path d="M12 2 2 7l10 5 10-5-10-5z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "arrow": '<path d="M7 17 17 7M7 7h10v10"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 5L2 7"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "inbox": '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
}


def icon(name, size=18):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{_ICONS[name]}</svg>')


# ===============================
# STYLES
# ===============================
render("""
<style>
/* ---------- Base ---------- */
.block-container { padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1240px; }
footer, [data-testid="stAppDeployButton"], [data-testid="stDecoration"] { display: none !important; }
.muted { color: #64748b; font-size: .88rem; }

/* ---------- Top bar ---------- */
.topbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; }
.crumbs { font-size: .85rem; color: #64748b; }
.crumbs span { margin: 0 6px; color: #cbd5e1; }
.crumbs b { color: #0f172a; font-weight: 600; }
.status { display: inline-flex; align-items: center; gap: 8px; font-size: .8rem; font-weight: 500; color: #047857;
          background: #ecfdf5; border: 1px solid #a7f3d0; padding: 5px 12px; border-radius: 999px; }
.dot { width: 7px; height: 7px; border-radius: 50%; background: #10b981; box-shadow: 0 0 0 3px rgba(16,185,129,.2); }

/* ---------- Hero (compact) ---------- */
.hero { position: relative; overflow: hidden; border-radius: 20px; padding: 26px 32px 22px; background: #0b1f3a;
        margin-bottom: 18px; box-shadow: 0 24px 48px -28px rgba(15,23,42,.55); }
.hero::before { content: ""; position: absolute; inset: 0;
        background: radial-gradient(520px 220px at 0% -20%, rgba(13,148,136,.55), transparent 60%),
                    radial-gradient(460px 220px at 100% 120%, rgba(45,212,191,.40), transparent 60%); }
.hero-grid { position: absolute; inset: 0;
        background-image: linear-gradient(rgba(255,255,255,.05) 1px, transparent 1px),
                          linear-gradient(90deg, rgba(255,255,255,.05) 1px, transparent 1px);
        background-size: 36px 36px;
        -webkit-mask-image: linear-gradient(90deg, #000 0%, transparent 65%);
        mask-image: linear-gradient(90deg, #000 0%, transparent 65%); }
.hero-inner { position: relative; }
.hero-row { display: flex; justify-content: space-between; align-items: center; gap: 24px; flex-wrap: wrap; }
.hero-title { font-size: 2.05rem; line-height: 1.15; font-weight: 800; letter-spacing: -.035em; color: #fff; margin: 0; }
.grad { background: linear-gradient(90deg, #5eead4, #fcd34d); -webkit-background-clip: text; background-clip: text; color: transparent; }
.hero-sub { color: #cbd5e1; font-size: .95rem; line-height: 1.5; margin-top: 6px; }
.btn-light, .btn-light:visited { display: inline-flex; align-items: center; gap: 8px; background: #fff; color: #0b1f3a !important;
           font-weight: 600; font-size: .9rem; padding: 10px 18px; border-radius: 11px; text-decoration: none !important;
           white-space: nowrap; transition: transform .15s ease, box-shadow .15s ease; }
.btn-light:hover { transform: translateY(-1px); box-shadow: 0 12px 28px -10px rgba(255,255,255,.45); }

/* Horizontal progress stepper */
.stepper { display: flex; align-items: center; gap: 12px; margin-top: 20px; padding-top: 16px;
           border-top: 1px solid rgba(255,255,255,.08); flex-wrap: wrap; }
.st-step { display: flex; align-items: center; gap: 10px; color: #94a3b8; font-size: .86rem; font-weight: 500; white-space: nowrap; }
.st-num { width: 26px; height: 26px; border-radius: 8px; display: flex; align-items: center; justify-content: center;
          font-size: .78rem; font-weight: 700; background: rgba(255,255,255,.08); color: #cbd5e1; flex-shrink: 0; }
.st-step.done { color: #e2e8f0; }
.st-step.done .st-num { background: #10b981; color: #fff; }
.st-step.next { color: #fff; font-weight: 600; }
.st-step.next .st-num { background: #0d9488; color: #fff; box-shadow: 0 0 0 4px rgba(13,148,136,.28); }
.st-line { flex: 1; min-width: 28px; height: 2px; border-radius: 2px; background: rgba(255,255,255,.10); }
.st-line.done { background: linear-gradient(90deg, #10b981, rgba(16,185,129,.35)); }

/* ---------- KPI cards ---------- */
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 24px; }
@media (max-width: 980px) { .kpis { grid-template-columns: repeat(2, 1fr); } }
.kpi { background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 14px 18px;
       box-shadow: 0 1px 2px rgba(15,23,42,.04); transition: box-shadow .2s ease, transform .2s ease; }
.kpi:hover { box-shadow: 0 12px 24px -12px rgba(15,23,42,.15); transform: translateY(-2px); }
.kpi-top { display: flex; justify-content: space-between; align-items: center; }
.kpi-label { font-size: .82rem; font-weight: 500; color: #64748b; }
.kpi-ic { width: 30px; height: 30px; border-radius: 10px; display: flex; align-items: center; justify-content: center; }
.kpi-value { font-size: 1.7rem; font-weight: 700; letter-spacing: -.03em; color: #0f172a; margin-top: 6px; line-height: 1.1; }
.kpi-cap { font-size: .76rem; color: #94a3b8; margin-top: 2px; }
.t-indigo { background: #f0fdfa; color: #0f766e; } .t-emerald { background: #ecfdf5; color: #059669; }
.t-amber { background: #fffbeb; color: #d97706; } .t-fuchsia { background: #f0f9ff; color: #0284c7; }

/* ---------- Tabs as segmented control ---------- */
.stTabs [role="tablist"] { gap: 4px; background: #eef2f7; padding: 4px; border-radius: 12px; width: fit-content;
          box-shadow: none !important; border: none !important; }
.stTabs [role="tablist"]::before, .stTabs [role="tablist"]::after { display: none !important; }
.stTabs [data-testid="stTab"] { display: flex; align-items: center; height: 38px; padding: 0 18px; border-radius: 9px;
          color: #475569; border: none !important; cursor: pointer; transition: background .15s ease; }
.stTabs [data-testid="stTab"] p { font-weight: 600; font-size: .9rem; }
.stTabs [data-testid="stTab"]:hover { background: rgba(255,255,255,.6); }
.stTabs [data-testid="stTab"][aria-selected="true"] { background: #fff; color: #0f172a; box-shadow: 0 1px 3px rgba(15,23,42,.12); }
.stTabs [data-testid="stTab"] > div:not([data-testid]) { display: none !important; }  /* underline indicator */
.stTabs [data-testid="stTabPanel"] { padding-top: 22px; }

/* ---------- Panels, headers, chips ---------- */
.panel { background: #fff; border: 1px solid #e2e8f0; border-radius: 18px; padding: 22px 24px;
         box-shadow: 0 1px 2px rgba(15,23,42,.04); }
.panel-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.sh-t { font-weight: 700; font-size: 1.05rem; color: #0f172a; letter-spacing: -.01em; }
.sh-s { font-size: .84rem; color: #64748b; margin-top: 2px; }
.sh { margin-bottom: 12px; }
.section-label { font-size: .7rem; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; color: #94a3b8; margin: 18px 0 8px; }
.chip { display: inline-flex; align-items: center; gap: 5px; padding: 5px 11px; border-radius: 8px; font-size: .8rem;
        font-weight: 600; margin: 0 6px 6px 0; border: 1px solid transparent; }
.chip-ok { background: #ecfdf5; color: #047857; border-color: #a7f3d0; }
.chip-miss { background: #fef2f2; color: #b91c1c; border-color: #fecaca; }
.chip-neutral { background: #f0fdfa; color: #115e59; border-color: #99f6e4; }
.badge { font-size: .75rem; font-weight: 600; padding: 5px 11px; border-radius: 999px; white-space: nowrap; }
.badge-good { background: #ecfdf5; color: #047857; } .badge-mid { background: #fffbeb; color: #b45309; }
.badge-low { background: #fef2f2; color: #b91c1c; }
.empty { text-align: center; padding: 48px 24px; }
.empty-ic { width: 52px; height: 52px; border-radius: 14px; margin: 0 auto 14px; display: flex; align-items: center;
            justify-content: center; background: #f1f5f9; color: #64748b; }

/* ---------- Score ring ---------- */
.score-row { display: flex; gap: 26px; align-items: center; margin: 20px 0 4px; }
.ring-wrap { position: relative; width: 136px; height: 136px; flex-shrink: 0; }
.ring { position: absolute; inset: 0; border-radius: 50%;
        -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 13px), #000 calc(100% - 12px));
        mask: radial-gradient(farthest-side, transparent calc(100% - 13px), #000 calc(100% - 12px)); }
.ring-label { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.ring-label b { font-size: 2rem; font-weight: 800; letter-spacing: -.03em; color: #0f172a; line-height: 1; }
.ring-label span { font-size: .72rem; color: #64748b; margin-top: 4px; }
.minis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; flex: 1; }
.mini { background: #f8fafc; border: 1px solid #eef2f7; border-radius: 12px; padding: 14px 10px; text-align: center; }
.mini b { display: block; font-size: 1.4rem; font-weight: 700; color: #0f172a; }
.mini span { font-size: .74rem; color: #64748b; }

/* ---------- Chat ---------- */
.chat-head { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.bot-av { width: 40px; height: 40px; border-radius: 12px; display: flex; align-items: center; justify-content: center;
          color: #fff; background: linear-gradient(135deg, #0d9488, #2dd4bf); box-shadow: 0 8px 18px -6px rgba(13,148,136,.55); }
.chat-name { font-weight: 800; font-size: 1.1rem; color: #0f172a; letter-spacing: -.025em; }
.chat-name .wm-light { color: #475569; }
.chat-status { display: flex; align-items: center; gap: 7px; font-size: .78rem; color: #64748b; }
.st-key-chatbox { background: #fff; }
[data-testid="stChatMessage"] { background: transparent !important; padding: 6px 4px; gap: 10px; }
[data-testid="stChatMessageContent"] { flex: 0 1 auto !important; max-width: 78%; margin: 0 !important; height: auto !important; background: #f1f5f9; padding: 10px 15px;
          border-radius: 4px 16px 16px 16px; }
[data-testid="stChatMessageContent"] p { margin-bottom: 0; }
/* Streamlit gives markdown a -1rem bottom margin, which clips text in a padded bubble */
[data-testid="stChatMessageContent"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
          background: linear-gradient(135deg, #0d9488, #0f766e); color: #fff; border-radius: 16px 4px 16px 16px; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] * { color: #fff !important; }
[data-testid="stChatMessageAvatarAssistant"] { background: linear-gradient(135deg, #0d9488, #2dd4bf) !important; color: #fff !important; }
[data-testid="stChatMessageAvatarUser"] { background: #0f172a !important; color: #fff !important; }
.st-key-suggest { background: #fff; }
.st-key-suggest .stButton button { justify-content: flex-start; text-align: left; background: #f8fafc; border: 1px solid #e2e8f0;
          color: #334155; font-weight: 500; padding: 10px 14px; transition: all .15s ease; }
.st-key-suggest .stButton button > div { justify-content: flex-start; }
.st-key-suggest .stButton button:hover { border-color: #5eead4; background: #f0fdfa; color: #115e59; }

/* ---------- Buttons, inputs, forms ---------- */
.stButton button, .stFormSubmitButton button, .stDownloadButton button, .stLinkButton a { border-radius: 10px; font-weight: 600; }
[data-testid="stForm"] { background: #fff; border-radius: 18px; padding: 22px; }
/* Streamlit's "Press Enter to submit form" hint overlaps typed text in narrow inputs */
[data-testid="InputInstructions"] { display: none !important; }
.mm { display: flex; align-items: center; gap: 14px; }
.mm-bar { height: 6px; border-radius: 99px; background: rgba(255,255,255,.08); margin-top: 14px; overflow: hidden; }
.mm-bar div { height: 100%; border-radius: 99px; }
.side-card .chip-ok { background: rgba(16,185,129,.14); color: #6ee7b7; border-color: rgba(16,185,129,.3); }
.side-card .chip-miss { background: rgba(239,68,68,.13); color: #fca5a5; border-color: rgba(239,68,68,.3); }
.mm-score { font-size: 1.6rem; font-weight: 800; letter-spacing: -.03em; line-height: 1; }

/* ---------- Candidate list ---------- */
.chead, .crow { display: grid; grid-template-columns: 26px 38px minmax(170px, 1.2fr) 2fr 56px; align-items: center; gap: 14px; }
.chead { padding: 0 16px 4px; font-size: .7rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: #94a3b8; }
.chead .r, .cadded { text-align: right; }
.crow { background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 12px 16px; margin: 5px 0;
        transition: border-color .15s ease, box-shadow .15s ease; }
.crow:hover { border-color: #99f6e4; box-shadow: 0 6px 16px -10px rgba(15,23,42,.18); }
.crow .avatar { width: 38px; height: 38px; border-radius: 11px; font-size: .82rem; }
.cnum { font-size: .82rem; font-weight: 600; color: #94a3b8; }
.cmain { min-width: 0; }
.cname { font-weight: 600; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cmail { font-size: .82rem; color: #64748b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cskills .chip { margin-bottom: 3px; }
.cadded { font-size: .8rem; color: #64748b; }
@media (max-width: 900px) { .chead, .crow { grid-template-columns: 22px 34px 1fr; } .cskills, .cadded, .chead span:nth-child(n+4) { display: none; } }

/* ---------- Interviews ---------- */
.iv { display: flex; align-items: center; gap: 14px; background: #fff; border: 1px solid #e2e8f0; border-radius: 14px;
      padding: 12px 14px; margin: 5px 0; transition: border-color .15s ease; }
.iv:hover { border-color: #99f6e4; }
/* Delete-interview button: square icon button, no dropdown chevron */
.stMainBlockContainer [data-testid="stPopoverButton"] { height: 44px; width: 44px; min-width: 44px; padding: 0;
          border-radius: 12px; color: #94a3b8; background: #fff; border: 1px solid #e2e8f0; }
.stMainBlockContainer [data-testid="stPopoverButton"]:hover { color: #dc2626; border-color: #fecaca; background: #fef2f2; }
.stMainBlockContainer [data-testid="stPopoverButton"] > div { width: 100%; justify-content: center; }
.stMainBlockContainer [data-testid="stPopoverButton"] > div > div:last-child { display: none; }
.stMainBlockContainer [data-testid="stPopoverButton"] [data-testid="stMarkdownContainer"] { width: auto; }
.iv-date { width: 52px; height: 52px; border-radius: 12px; background: #f0fdfa; color: #0f766e; display: flex;
           flex-direction: column; align-items: center; justify-content: center; flex-shrink: 0; }
.iv-date span { font-size: .62rem; font-weight: 700; letter-spacing: .1em; }
.iv-date b { font-size: 1.3rem; font-weight: 800; line-height: 1; }
.iv-body { flex: 1; min-width: 0; }
.iv-email { font-weight: 600; color: #0f172a; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.iv-meta { display: flex; align-items: center; gap: 6px; font-size: .8rem; color: #64748b; margin-top: 2px; }

/* ---------- Sidebar ---------- */
.side-brand { display: flex; align-items: center; gap: 14px; padding: 4px 0 20px; border-bottom: 1px solid rgba(255,255,255,.08); }
.logo { width: 46px; height: 46px; border-radius: 14px !important; border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #fff;
        background: linear-gradient(135deg, #0d9488, #2dd4bf); box-shadow: 0 8px 20px -6px rgba(13,148,136,.65); }
.wordmark { font-weight: 800; font-size: 1.45rem; letter-spacing: -.035em; color: #ffffff; line-height: 1.05; white-space: nowrap; }
.wm-light { font-weight: 400; color: #cbd5e1; }
.side-sub { font-size: .66rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase; color: #5eead4; margin-top: 5px; white-space: nowrap; }
.side-label { font-size: .68rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase; color: #64748b; margin: 26px 0 8px; }
.side-card { background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.09); border-radius: 14px; padding: 16px; }
.side-card .chip-neutral { background: rgba(13,148,136,.16); color: #99f6e4; border-color: rgba(45,212,191,.28); }
.side-card .muted, .side-hint { color: #94a3b8; font-size: .82rem; line-height: 1.5; }
.cand-head { display: flex; gap: 12px; align-items: center; }
.avatar { width: 42px; height: 42px; border-radius: 12px; display: flex; align-items: center; justify-content: center;
          font-weight: 700; color: #fff; background: linear-gradient(135deg, #0d9488, #2dd4bf); flex-shrink: 0; }
.cand-name { font-weight: 600; color: #f8fafc; }
.cand-head .muted, .cand-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.side-card .section-label { color: #64748b; margin-top: 14px; }
.side-foot { font-size: .72rem; color: #475569; margin-top: 28px; }
.side-user { display: flex; align-items: center; gap: 10px; margin-top: 28px; padding: 10px 12px; border-radius: 12px;
             background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.08); }
.side-user .avatar { width: 30px; height: 30px; border-radius: 9px; font-size: .8rem; }
.side-user .who { min-width: 0; color: #cbd5e1; font-size: .8rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
""")


# ===============================
# SIGN-IN
# ===============================
ALLOWED = parse_emails(setting("ALLOWED_EMAILS"))


LOGIN_CSS = """
<style>
header[data-testid="stHeader"] { display: none; }
.block-container { padding-top: 1.6rem !important; padding-bottom: 1.6rem !important; max-width: 1220px; }

/* Left: brand panel */
.lg-hero { position: relative; overflow: hidden; min-height: min(820px, calc(100vh - 3.4rem)); border-radius: 26px; padding: 40px 46px;
           display: flex; flex-direction: column; color: #e2e8f0;
           background: radial-gradient(900px 420px at -10% -10%, rgba(13,148,136,.55), transparent 60%),
                       radial-gradient(700px 380px at 110% 110%, rgba(45,212,191,.40), transparent 60%),
                       linear-gradient(160deg, #0b1f3a 0%, #0e2a4a 55%, #0a3542 100%); }
.lg-hero::after { content: ""; position: absolute; inset: 0; pointer-events: none; opacity: .35;
                  background-image: linear-gradient(rgba(255,255,255,.05) 1px, transparent 1px),
                                    linear-gradient(90deg, rgba(255,255,255,.05) 1px, transparent 1px);
                  background-size: 44px 44px; mask-image: radial-gradient(ellipse at 30% 20%, #000 20%, transparent 75%); }
.lg-hero > * { position: relative; z-index: 1; }
.lg-brand { display: flex; align-items: center; gap: 16px; }
.lg-logo { width: 60px; height: 60px; border-radius: 17px; display: flex; align-items: center; justify-content: center; color: #fff;
           background: linear-gradient(135deg, #0d9488, #2dd4bf); animation: lg-glow 3.6s ease-in-out infinite; }
.lg-word { font-size: 2.15rem; font-weight: 800; letter-spacing: -.025em; line-height: 1.05; color: transparent;
           background: linear-gradient(110deg, #5eead4 0%, #5eead4 32%, #ffffff 42%, #f0fdfa 50%, #ffffff 58%, #5eead4 68%, #5eead4 100%);
           background-size: 250% 100%; -webkit-background-clip: text; background-clip: text;
           animation: lg-shine 3.2s ease-in-out infinite; filter: drop-shadow(0 0 16px rgba(94,234,212,.45)); }
.lg-word span { font-weight: 400; }
@keyframes lg-shine { 0% { background-position: 100% 0; } 55%, 100% { background-position: 0% 0; } }
@keyframes lg-glow { 0%, 100% { box-shadow: 0 10px 28px rgba(20,184,166,.45); }
                     50% { box-shadow: 0 10px 34px rgba(45,212,191,.70), 0 0 0 6px rgba(94,234,212,.10); } }
@media (prefers-reduced-motion: reduce) { .lg-word, .lg-logo { animation: none; } }
.lg-tag { font-size: .74rem; font-weight: 600; letter-spacing: .22em; margin-top: 4px; text-transform: uppercase; color: #5eead4; }
.lg-main { margin: auto 0; padding: 40px 0 28px; }
.lg-pill { display: inline-flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 999px; font-size: .76rem; font-weight: 600;
           color: #99f6e4; background: rgba(13,148,136,.16); border: 1px solid rgba(45,212,191,.30); }
.lg-pill i { width: 7px; height: 7px; border-radius: 50%; background: #34d399; box-shadow: 0 0 0 4px rgba(52,211,153,.18); }
.lg-h1 { font-size: 2.65rem; line-height: 1.08; font-weight: 800; letter-spacing: -.03em; color: #fff; margin: 18px 0 14px; }
.lg-h1 em { font-style: normal; background: linear-gradient(90deg, #5eead4, #fcd34d); -webkit-background-clip: text; background-clip: text; color: transparent; }
.lg-sub { font-size: 1.02rem; line-height: 1.6; color: #a8b3cf; max-width: 440px; margin: 0; }
.lg-feats { display: grid; gap: 14px; margin-top: 30px; }
.lg-feat { display: flex; align-items: center; gap: 14px; font-size: .94rem; color: #dbe2f3; }
.lg-feat b { display: flex; width: 36px; height: 36px; border-radius: 10px; align-items: center; justify-content: center; flex-shrink: 0;
             color: #99f6e4; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.10); }
.lg-card { display: flex; align-items: center; gap: 16px; margin-top: 34px; max-width: 420px; padding: 16px 18px; border-radius: 16px;
           background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12); backdrop-filter: blur(8px); }
.lg-score { font-size: 1.9rem; font-weight: 800; color: #34d399; letter-spacing: -.02em; }
.lg-card .t { font-weight: 600; color: #fff; font-size: .92rem; }
.lg-card .s { color: #94a3b8; font-size: .8rem; }
.lg-bar { height: 6px; border-radius: 6px; background: rgba(255,255,255,.1); margin-top: 8px; overflow: hidden; }
.lg-bar div { height: 100%; width: 83%; border-radius: 6px; background: linear-gradient(90deg, #34d399, #6ee7b7); }
.lg-foot { display: flex; justify-content: space-between; font-size: .78rem; color: #6b7699; }

/* Right: sign-in card */
.lg-formhead { max-width: 400px; margin: 0 auto; }
.lg-key { width: 48px; height: 48px; border-radius: 14px; display: flex; align-items: center; justify-content: center;
          color: #0d9488; background: #f0fdfa; border: 1px solid #ccfbf1; }
.lg-eyebrow { margin-top: 22px; font-size: .74rem; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #0d9488; }
.lg-title { font-size: 1.95rem; font-weight: 800; letter-spacing: -.02em; color: #0f172a; margin: 6px 0 8px; line-height: 1.15; }
.lg-desc { color: #64748b; font-size: .98rem; margin: 0 0 24px; }
.st-key-signin_wrap { max-width: 400px; margin: 0 auto; }
.st-key-signin_wrap [data-testid="stForm"] { border: none; padding: 0; background: transparent; }
.st-key-signin_wrap [data-testid="stWidgetLabel"] p { font-weight: 600; color: #334155; font-size: .88rem; }
.st-key-signin_wrap [data-baseweb="input"] { height: 50px; border-radius: 12px; background: #fff; border: 1px solid #dbe1ea;
                                             box-shadow: 0 1px 2px rgba(15,23,42,.04); }
.st-key-signin_wrap [data-baseweb="input"]:focus-within { border-color: #0d9488; box-shadow: 0 0 0 4px rgba(13,148,136,.15); }
.st-key-signin_wrap [data-baseweb="input"] > div, .st-key-signin_wrap input { background: #fff !important; }
.st-key-signin_wrap input { font-size: 1rem; padding-left: 14px; }
.st-key-signin_wrap [data-testid="stFormSubmitButton"] button { height: 50px; border-radius: 12px; border: none; font-weight: 700; font-size: 1rem;
       background: linear-gradient(135deg, #0d9488 0%, #14b8a6 60%, #2dd4bf 100%); box-shadow: 0 10px 24px rgba(13,148,136,.32);
       transition: transform .15s ease, box-shadow .15s ease; margin-top: 4px; }
.st-key-signin_wrap [data-testid="stFormSubmitButton"] button:hover { transform: translateY(-1px); box-shadow: 0 14px 30px rgba(13,148,136,.40); }
.lg-secure { display: flex; align-items: center; gap: 10px; margin-top: 22px; padding: 12px 14px; border-radius: 12px;
             background: #f8fafc; border: 1px solid #e2e8f0; color: #64748b; font-size: .82rem; line-height: 1.45; }
.lg-secure svg { color: #10b981; flex-shrink: 0; }
.lg-links { display: flex; justify-content: space-between; margin-top: 26px; font-size: .84rem; }
.lg-links a { color: #0d9488 !important; text-decoration: none; font-weight: 600; }
.lg-links span { color: #94a3b8; }
@media (max-width: 900px) { .lg-hero { display: none; } }
[data-testid="stElementContainer"]:has(style) { display: none; }
@media (max-height: 860px) {
  .lg-hero { padding: 30px 40px; }
  .lg-main { padding: 22px 0 18px; }
  .lg-h1 { font-size: 2.25rem; margin: 14px 0 10px; }
  .lg-sub { font-size: .95rem; }
  .lg-feats { gap: 10px; margin-top: 20px; }
  .lg-feat b { width: 32px; height: 32px; }
  .lg-card { margin-top: 22px; padding: 12px 16px; }
  .lg-score { font-size: 1.6rem; }
}
</style>
"""


def sign_in_page():
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    left, right = st.columns([1.12, 1], gap="large", vertical_alignment="center")
    with left:
        feats = "".join(f'<div class="lg-feat"><b>{icon(i, 18)}</b>{t}</div>' for i, t in [
            ("target", "Skills-first match scores for every resume"),
            ("calendar", "Interviews booked with calendar invites"),
            ("shield", "Fair, consistent screening on merit")])
        render(f"""<div class="lg-hero">
          <div class="lg-brand"><div class="lg-logo">{icon("core", 32)}</div>
            <div><div class="lg-word"><span>Ethic</span> Core</div><div class="lg-tag">Talent Intelligence</div></div></div>
          <div class="lg-main">
            <div class="lg-pill"><i></i>Recruiter workspace</div>
            <div class="lg-h1">Hire on merit.<br><em>Match on skills.</em></div>
            <p class="lg-sub">Parse resumes in seconds, score candidates against any job description,
               and book interviews, all in one place.</p>
            <div class="lg-feats">{feats}</div>
            <div class="lg-card"><div class="lg-score">83%</div>
              <div style="flex:1"><div class="t">Strong match · 5 of 6 skills</div>
              <div class="s">Sample candidate vs. Senior Data Engineer</div><div class="lg-bar"><div></div></div></div></div>
          </div>
          <div class="lg-foot"><span>© 2026 Ethicruit</span><span>ethicruit.com</span></div>
        </div>""")
    with right:
        render(f"""<div class="lg-formhead"><div class="lg-key">{icon("lock", 22)}</div>
                   <div class="lg-eyebrow">Welcome back</div>
                   <div class="lg-title">Sign in to Ethic Core</div>
                   <p class="lg-desc">Enter your work email to open your recruiter workspace.</p></div>""")
        with st.container(key="signin_wrap"):
            if not ALLOWED:
                st.warning("Sign-in isn't set up yet. Add the **ALLOWED_EMAILS** setting "
                           "(in secrets.toml locally, or as an environment variable on Render).", icon=":material/lock:")
                return
            with st.form("signin_form", border=False):
                email = st.text_input("Work email", placeholder="you@company.com", autocomplete="email")
                submitted = st.form_submit_button("Continue", type="primary", icon=":material/arrow_forward:",
                                                  width="stretch")
            if submitted:
                user = check_email(ALLOWED, email)
                if user:
                    st.session_state.auth_user = user
                    st.rerun()
                st.error("This email doesn't have access to Ethic Core.", icon=":material/error:")
            render(f"""<div class="lg-secure">{icon("shield", 18)}
                       <div>Access is limited to approved recruiter emails. Need access? Ask your Ethic Core admin.</div></div>
                       <div class="lg-links"><span>Ethicruit · Talent Intelligence</span>
                       <span>Ethic Core v2.0</span></div>""")


# Removing someone from ALLOWED_EMAILS signs them out on their next click.
if st.session_state.get("auth_user") not in ALLOWED:
    st.session_state.pop("auth_user", None)
    sign_in_page()
    st.stop()


# ===============================
# DATABASE
# ===============================
@st.cache_resource
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect("recruitbot.db", check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS candidates
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     name TEXT, email TEXT, skills TEXT, parsed_resume TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS interviews
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     candidate_email TEXT, interview_date TEXT, interview_time TEXT)""")
    if "created_at" not in {row[1] for row in conn.execute("PRAGMA table_info(candidates)")}:
        conn.execute("ALTER TABLE candidates ADD COLUMN created_at TEXT")
    # Columns added for email confirmations; older databases get them on first start.
    existing = {row[1] for row in conn.execute("PRAGMA table_info(interviews)")}
    for column, kind in [("candidate_name", "TEXT"), ("duration_min", "INTEGER"), ("mode", "TEXT"),
                         ("location", "TEXT"), ("notes", "TEXT"), ("email_status", "TEXT")]:
        if column not in existing:
            conn.execute(f"ALTER TABLE interviews ADD COLUMN {column} {kind}")
    conn.commit()
    return conn


conn = get_conn()


def add_candidate_to_db(candidate):
    """Insert a candidate, or update the existing record when the same email is uploaded again."""
    values = (candidate["name"], ", ".join(candidate["skills"]) or "Not Found", candidate["parsed_resume"],
              datetime.now(TZ).isoformat(timespec="minutes"))
    existing = None
    if candidate["email"] != "Not Found":
        existing = conn.execute("SELECT MAX(id) FROM candidates WHERE lower(email) = lower(?)",
                                (candidate["email"],)).fetchone()[0]
    if existing:
        conn.execute("UPDATE candidates SET name = ?, skills = ?, parsed_resume = ?, created_at = ? WHERE id = ?",
                     (*values, existing))
    else:
        conn.execute("INSERT INTO candidates (name, skills, parsed_resume, created_at, email) VALUES (?, ?, ?, ?, ?)",
                     (*values, candidate["email"]))
    conn.commit()


def load_candidates() -> pd.DataFrame:
    """One row per person: the latest record for each email (records without an email are kept as-is)."""
    df = pd.read_sql_query("SELECT id, name, email, skills, created_at FROM candidates ORDER BY id DESC", conn)
    # Vectorised (not df.apply) so an empty table still works — apply on 0 rows returns a DataFrame.
    no_email = df["email"].isna() | df["email"].isin(["", "Not Found"])
    df["person"] = df["email"].fillna("").str.lower().where(~no_email, "id:" + df["id"].astype(str))
    df = df.drop_duplicates("person", keep="first").reset_index(drop=True)
    df["skill_list"] = df["skills"].apply(split_skills)
    return df


def delete_candidate(person):
    if person.startswith("id:"):
        conn.execute("DELETE FROM candidates WHERE id = ?", (int(person[3:]),))
    else:
        conn.execute("DELETE FROM candidates WHERE lower(email) = ?", (person,))
    conn.commit()


def schedule_interview(iv: Interview) -> int:
    cur = conn.execute(
        "INSERT INTO interviews (candidate_email, interview_date, interview_time, candidate_name, duration_min, "
        "mode, location, notes, email_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (iv.candidate_email, iv.start.date().isoformat(), iv.start.strftime("%H:%M"), iv.candidate_name,
         iv.duration_min, iv.mode, iv.location, iv.notes, "pending"))
    conn.commit()
    return cur.lastrowid


def delete_interview(interview_id):
    conn.execute("DELETE FROM interviews WHERE id = ?", (interview_id,))
    conn.commit()


def set_email_status(interview_id, status):
    conn.execute("UPDATE interviews SET email_status = ? WHERE id = ?", (status, interview_id))
    conn.commit()


def scalar(query, params=()):
    return conn.execute(query, params).fetchone()[0]


def split_skills(value):
    return [] if not value or value == "Not Found" else [s.strip() for s in value.split(",") if s.strip()]


# ===============================
# PARSING & MATCHING
# ===============================
SKILLS = ["Python", "Java", "SQL", "C++", "Machine Learning", "AI", "JavaScript", "React", "Angular",
          "Node.js", "HTML", "CSS", "Docker", "Kubernetes", "AWS", "Lambda", "S3", "Azure", "GCP",
          "Cloud", "Agile", "Scrum", "Project Management"]
_CANONICAL = {s.lower(): s for s in SKILLS}
# Whole-word matching so "AI" doesn't match inside "maintain" and "Java" doesn't match inside "JavaScript".
_SKILL_RE = re.compile(
    r"(?<![\w+#])(" + "|".join(re.escape(s) for s in sorted(SKILLS, key=len, reverse=True)) + r")(?![\w+#])",
    re.IGNORECASE,
)


def extract_skills(text):
    found = {_CANONICAL[m.lower()] for m in _SKILL_RE.findall(text)}
    return [s for s in SKILLS if s in found]


def parse_resume_text(text):
    name = re.findall(r"([A-Z][a-z]+\s[A-Z][a-z]+)", text)
    email = re.findall(r"[\w\.-]+@[\w\.-]+", text)
    return {
        "name": name[0] if name else "Not Found",
        "email": email[0] if email else "Not Found",
        "skills": extract_skills(text),
        "parsed_resume": text[:500],
    }


def parse_pdf(file):
    return "".join(page.extract_text() or "" for page in PdfReader(file).pages)


def parse_docx(file):
    return "\n".join(p.text for p in docx.Document(file).paragraphs)


def find_job_matches(candidate_skills, jd_text):
    """Return (jd_skills, matched, missing, score%) for a candidate against a job description."""
    jd_skills = extract_skills(jd_text)
    matched = [s for s in jd_skills if s in candidate_skills]
    missing = [s for s in jd_skills if s not in candidate_skills]
    score = round(100 * len(matched) / len(jd_skills)) if jd_skills else 0
    return jd_skills, matched, missing, score


# ===============================
# CHATBOT
# ===============================
faq_responses = {
    "what are the roles open": f"Please visit [ICONMA Careers]({CAREERS_URL}) for open positions.",
    "application status": "You can track your application status via our career portal or by contacting HR.",
    "resume shortlisted": "Ethic Core will notify you once your resume is shortlisted for the next round.",
    "skills required": "The skills vary by role, but common ones include Python, SQL, Java, and problem-solving.",
    "process timeline": "The typical hiring process takes 2–3 weeks including interviews and feedback.",
    "pay range": "Compensation is role-dependent. Ethic Core can provide details once you reach the HR round.",
    "visa": "Yes, we accept H1B and OPT candidates depending on the client’s requirements.",
    "client": "The client details will be disclosed once you progress to the next stage of hiring.",
}


def bot_reply(user_input):
    q = user_input.lower()
    for keyword, answer in faq_responses.items():
        if keyword in q:
            return answer

    if "hello" in q or q.strip() in {"hi", "hey"}:
        return ("Hello! I’m Ethic Core. I can parse resumes, check job matches, answer FAQs, "
                "and schedule initial conversations with recruiters.")
    if "schedule" in q or "interview" in q:
        return "Sure! Open the **Schedule** tab to book an interview slot with a recruiter."
    if "job" in q or "jd" in q or "match" in q:
        candidate = st.session_state.get("candidate")
        jd_text = st.session_state.get("jd_text", "")
        if not jd_text.strip():
            return "Paste a job description in the left panel and I’ll compare it with your resume."
        if not candidate:
            return "Please upload your resume in the sidebar first so I can check the match."
        _, matched, missing, score = find_job_matches(candidate["skills"], jd_text)
        if not matched:
            return "I couldn't find any matching skills between your resume and the job description."
        reply = f"Your profile is a **{score}% match** — matching skills: **{', '.join(matched)}**."
        if missing:
            reply += f" Worth highlighting or building: {', '.join(missing)}."
        return reply
    if "resume" in q or "upload" in q:
        return "Please upload your resume (PDF or DOCX) using the panel on the left."
    return ("I didn't quite get that. Try asking about open roles, the hiring timeline or visas — "
            "or upload your resume to check a job match.")


def handle_message(text):
    st.session_state.messages.append({"role": "user", "content": text})
    st.session_state.messages.append({"role": "assistant", "content": bot_reply(text)})


if "messages" not in st.session_state:
    st.session_state.messages = [{
        "role": "assistant",
        "content": "Hi there, I'm Ethic Core. Are you looking for a job?",
    }]


# ===============================
# UI COMPONENTS
# ===============================
def chips(items, kind):
    mark = {"ok": icon("check", 13), "miss": icon("x", 13)}.get(kind, "")
    return "".join(f'<span class="chip chip-{kind}">{mark}{html.escape(i)}</span>' for i in items)


def section_header(title, subtitle):
    render(f'<div class="sh"><div class="sh-t">{title}</div><div class="sh-s">{subtitle}</div></div>')


def empty_state(icon_name, title, text):
    render(f"""<div class="panel empty"><div class="empty-ic">{icon(icon_name, 24)}</div>
               <div class="sh-t">{title}</div><div class="sh-s">{text}</div></div>""")


def verdict_for(score):
    """(colour, badge tone, label) for a match score."""
    if score >= 70:
        return "#10b981", "good", "Strong match"
    if score >= 40:
        return "#f59e0b", "mid", "Partial match"
    return "#ef4444", "low", "Low match"


def kpi(label, value, caption, icon_name, tone):
    return f"""<div class="kpi"><div class="kpi-top"><span class="kpi-label">{label}</span>
               <span class="kpi-ic t-{tone}">{icon(icon_name)}</span></div>
               <div class="kpi-value">{value}</div><div class="kpi-cap">{caption}</div></div>"""


def stepper(steps):
    """Horizontal progress: done steps are green, the first unfinished one is highlighted."""
    current = next((i for i, (_, done) in enumerate(steps) if not done), None)
    parts = []
    for i, (label, done) in enumerate(steps):
        state = "done" if done else ("next" if i == current else "")
        badge = icon("check", 14) if done else i + 1
        if i:
            parts.append(f'<div class="st-line {"done" if steps[i - 1][1] else ""}"></div>')
        parts.append(f'<div class="st-step {state}"><div class="st-num">{badge}</div>{label}</div>')
    return f'<div class="stepper">{"".join(parts)}</div>'


# ===============================
# SIDEBAR
# ===============================
with st.sidebar:
    render(f"""<div class="side-brand"><div class="logo">{icon("core", 26)}</div>
               <div><div class="wordmark"><span class="wm-light">Ethic</span> Core</div><div class="side-sub">Talent Intelligence</div></div></div>
               <div class="side-label">Candidate resume</div>""")
    resume_file = st.file_uploader("Upload Resume (PDF/DOCX)", type=["pdf", "docx"],
                                   label_visibility="collapsed")

    # Parse each uploaded file once, not on every rerun.
    if resume_file and st.session_state.get("resume_file_id") != resume_file.file_id:
        try:
            text = parse_pdf(resume_file) if resume_file.type == "application/pdf" else parse_docx(resume_file)
        except Exception as exc:  # corrupt or unreadable file
            st.error(f"Couldn't read that file: {exc}")
        else:
            candidate = parse_resume_text(text)
            add_candidate_to_db(candidate)
            st.session_state.candidate = candidate
            st.session_state.resume_file_id = resume_file.file_id
            st.toast("Resume parsed and saved", icon=":material/check_circle:")

    render('<div class="side-label">Job description</div>')
    jd_text = st.text_area("Job description", key="jd_text", height=150, label_visibility="collapsed",
                           placeholder="Paste the job description here…")

    cand = st.session_state.get("candidate")
    if cand:
        render('<div class="side-label">Extracted profile</div>')
        initials = "".join(w[0] for w in cand["name"].split()[:2]).upper() if cand["name"] != "Not Found" else "?"
        skills_html = chips(cand["skills"], "neutral") or '<span class="muted">No tracked skills detected</span>'
        render(f"""<div class="side-card"><div class="cand-head"><div class="avatar">{html.escape(initials)}</div>
                   <div style="min-width:0"><div class="cand-name">{html.escape(cand["name"])}</div>
                   <div class="muted">{html.escape(cand["email"])}</div></div></div>
                   <div class="section-label">Skills · {len(cand["skills"])}</div><div>{skills_html}</div></div>""")

    if cand and jd_text.strip():
        jd_skills, matched, _, score = find_job_matches(cand["skills"], jd_text)
        if jd_skills:
            color, _, verdict = verdict_for(score)
            missing = [x for x in jd_skills if x not in matched]
            render('<div class="side-label">Job match</div>')
            render(f"""<div class="side-card">
                       <div class="mm"><div class="mm-score" style="color:{color}">{score}%</div>
                       <div><div class="cand-name">{verdict}</div>
                       <div class="muted">{len(matched)} of {len(jd_skills)} required skills</div></div></div>
                       <div class="mm-bar"><div style="width:{score}%;background:{color}"></div></div>
                       <div class="section-label">Matching · {len(matched)}</div>
                       <div>{chips(matched, "ok") or '<span class="muted">None</span>'}</div>
                       <div class="section-label">Gaps · {len(missing)}</div>
                       <div>{chips(missing, "miss") or '<span class="muted">No gaps — full coverage</span>'}</div>
                       </div>""")

    render('<div class="side-label">Resources</div>')
    st.link_button("ICONMA Careers", CAREERS_URL, icon=":material/open_in_new:", width="stretch")
    st.link_button("LinkedIn Careers", LINKEDIN_URL, icon=":material/business_center:", width="stretch")
    me = st.session_state.get("auth_user", "")
    if me:
        render(f"""<div class="side-user"><div class="avatar">{html.escape(me[0].upper())}</div>
                   <div class="who">Signed in as<br><b>{html.escape(me)}</b></div></div>""")
    if me and st.button("Sign out", icon=":material/logout:", key="sign_out", width="stretch"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()
    render('<div class="side-foot">Ethic Core v2.0 · Data stored locally</div>')


# ===============================
# HEADER: top bar, hero, KPIs
# ===============================
has_resume = bool(st.session_state.get("candidate"))
has_jd = bool(st.session_state.get("jd_text", "").strip())
today = date.today().isoformat()
people = load_candidates()
n_candidates = len(people)
n_interviews = scalar("SELECT COUNT(*) FROM interviews")
n_upcoming = scalar("SELECT COUNT(*) FROM interviews WHERE interview_date >= ?", (today,))
skill_counts = [len(x) for x in people["skill_list"]]
avg_skills = f"{sum(skill_counts) / len(skill_counts):.1f}" if skill_counts else "—"

render(f"""
<div class="topbar">
  <div class="crumbs"><b>Ethic Core</b><span>/</span>Recruiter Assistant</div>
  <div class="status"><span class="dot"></span>Assistant online</div>
</div>
<div class="hero"><div class="hero-grid"></div>
  <div class="hero-inner">
    <div class="hero-row">
      <div>
        <div class="hero-title">Hire on merit. <span class="grad">Match on skills.</span></div>
        <div class="hero-sub">Resumes parsed in seconds and scored purely on skills — no bias, just fit.</div>
      </div>
      <a class="btn-light" href="{CAREERS_URL}" target="_blank">Explore open roles {icon("arrow", 16)}</a>
    </div>
    {stepper([("Upload your resume", has_resume), ("Add a job description", has_jd),
              ("Get your match score", has_resume and has_jd)])}
  </div>
</div>
<div class="kpis">
  {kpi("Candidates", n_candidates, "Profiles parsed to date", "users", "indigo")}
  {kpi("Interviews booked", n_interviews, "All-time bookings", "calendar", "emerald")}
  {kpi("Upcoming", n_upcoming, "Scheduled from today", "clock", "amber")}
  {kpi("Avg. skills / profile", avg_skills, f"Out of {len(SKILLS)} tracked skills", "layers", "fuchsia")}
</div>
""")

tab_chat, tab_schedule, tab_db = st.tabs([
    ":material/forum: Assistant", ":material/event: Schedule", ":material/group: Candidates"])


# ===============================
# ASSISTANT TAB
# ===============================
with tab_chat:
    chat_col, side_col = st.columns([2.1, 1], gap="large")

    with side_col:
        with st.container(border=True, key="suggest"):
            section_header("Suggested questions", "Tap to ask instantly")
            suggestions = [
                (":material/work:", "What are the roles open?"),
                (":material/schedule:", "What's the process timeline?"),
                (":material/flight:", "Do you accept visa candidates?"),
                (":material/payments:", "What is the pay range?"),
                (":material/target:", "Check my job match"),
            ]
            for ic, prompt in suggestions:
                if st.button(prompt, icon=ic, width="stretch"):
                    handle_message(prompt)

    with chat_col:
        render(f"""<div class="chat-head"><div class="bot-av">{icon("core", 22)}</div>
                   <div><div class="chat-name"><span class="wm-light">Ethic</span> Core</div>
                   <div class="chat-status"><span class="dot"></span>Online · replies instantly</div></div></div>""")
        with st.container(height=470, border=True, key="chatbox"):
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
        if user_input := st.chat_input("Ask about roles, timelines, visas or your job match…"):
            handle_message(user_input)
            st.rerun()


# ===============================
# SCHEDULE TAB
# ===============================
with tab_schedule:
    form_col, list_col = st.columns([1, 1.15], gap="large")
    with form_col:
        with st.form("schedule_form", border=True):
            section_header("Book an interview", "The candidate gets an email confirmation and calendar invite")
            candidate = st.session_state.get("candidate") or {}
            default_email = candidate.get("email", "") if candidate.get("email") != "Not Found" else ""
            default_name = candidate.get("name", "") if candidate.get("name") != "Not Found" else ""
            cand_name = st.text_input("Candidate name", value=default_name, placeholder="Jane Doe")
            email = st.text_input("Candidate email", value=default_email, placeholder="name@company.com")
            c1, c2, c3 = st.columns([1.2, 1, 1])
            interview_date = c1.date_input("Date", min_value=date.today())
            interview_time = c2.time_input("Time", value=time(10, 0), step=900)
            duration = c3.selectbox("Duration", [30, 45, 60, 90], format_func=lambda m: f"{m} min")
            m1, m2 = st.columns([1, 2])
            mode = m1.selectbox("Format", INTERVIEW_MODES)
            location = m2.text_input("Meeting link, phone or address",
                                     placeholder="https://meet.google.com/… or office address")
            notes = st.text_area("Notes for the candidate (optional)", height=80,
                                 placeholder="e.g. Please bring your portfolio. 2 panelists will join.")
            send_email = st.checkbox("Email confirmation + calendar invite to the candidate",
                                     value=MAIL.ready, disabled=not MAIL.ready)
            st.caption(f"Times are in **{TZ_NAME}**." + ("" if MAIL.ready else
                       " Email isn't set up yet, so bookings are saved without sending an email."))
            submitted = st.form_submit_button("Confirm booking", type="primary", icon=":material/event_available:",
                                              width="stretch")
        if submitted:
            start_at = datetime.combine(interview_date, interview_time, tzinfo=TZ)
            if not re.fullmatch(r"[\w\.+-]+@[\w-]+\.[\w\.-]+", email.strip()):
                st.error("Please enter a valid email address.", icon=":material/error:")
            elif start_at <= datetime.now(TZ):
                st.error("That time has already passed — pick a time in the future.", icon=":material/error:")
            else:
                iv = Interview(candidate_email=email.strip(), candidate_name=cand_name.strip(), start=start_at,
                               duration_min=duration, mode=mode, location=location.strip(), notes=notes.strip())
                interview_id = schedule_interview(iv)
                when = f"**{interview_date:%a, %d %b %Y}** at **{interview_time:%H:%M}**"
                if send_email:
                    with st.spinner("Sending confirmation email…"):
                        try:
                            send_interview_confirmation(iv, MAIL)
                        except EmailError as exc:
                            set_email_status(interview_id, "failed")
                            st.warning(f"Interview booked for {when}, but the email wasn't sent: {exc}",
                                       icon=":material/warning:")
                        else:
                            set_email_status(interview_id, "sent")
                            st.success(f"Interview booked for {when}. Confirmation sent to **{iv.candidate_email}**.",
                                       icon=":material/mark_email_read:")
                else:
                    set_email_status(interview_id, "not sent")
                    st.success(f"Interview booked for {when}.", icon=":material/check_circle:")

    with list_col:
        upcoming = conn.execute(
            "SELECT id, candidate_email, candidate_name, interview_date, interview_time, duration_min, mode, email_status "
            "FROM interviews WHERE interview_date >= ? ORDER BY interview_date, interview_time LIMIT 8",
            (date.today().isoformat(),)).fetchall()
        section_header("Upcoming interviews", f"{len(upcoming)} scheduled from today")
        if not upcoming:
            empty_state("calendar", "Nothing scheduled", "Confirmed bookings will appear here.")
        else:
            badges = {"sent": ("good", "Email sent"), "failed": ("low", "Email failed"),
                      "not sent": ("mid", "Not emailed"), "pending": ("mid", "Not emailed")}
            for iv_id, iv_email, iv_name, iv_date, iv_time, iv_dur, iv_mode, iv_status in upcoming:
                d = date.fromisoformat(iv_date)
                tone, label = badges.get(iv_status or "", ("good", "Confirmed"))
                who = iv_name or iv_email
                extra = " · ".join(html.escape(str(x)) for x in
                                   [f"{iv_dur} min" if iv_dur else "", iv_mode or ""] if x)
                card_col, del_col = st.columns([14, 1.4], gap="small", vertical_alignment="center")
                with card_col:
                    render(f"""<div class="iv"><div class="iv-date"><span>{d:%b}</span><b>{d.day}</b></div>
                               <div class="iv-body"><div class="iv-email">{html.escape(who)}</div>
                               <div class="iv-meta">{icon("clock", 13)} {d:%A} · {html.escape(iv_time)}
                               {(" · " + extra) if extra else ""}</div></div>
                               <span class="badge badge-{tone}">{label}</span></div>""")
                with del_col:
                    with st.popover(":material/delete:", help="Remove this interview", key=f"ivpop_{iv_id}"):
                        st.markdown(f"**Remove this interview?**  \n{who} · {d:%a, %d %b} at {iv_time}")
                        st.caption("This only removes it from the list — no email is sent to the candidate.")
                        if st.button("Yes, remove", key=f"ivdel_{iv_id}", type="primary",
                                     icon=":material/delete:", width="stretch"):
                            delete_interview(iv_id)
                            st.toast(f"Removed the interview with {who}", icon=":material/delete:")
                            st.rerun()


# ===============================
# CANDIDATES TAB
# ===============================
with tab_db:
    head_col, search_col, sort_col, export_col = st.columns([1.3, 1.4, 0.8, 0.65], vertical_alignment="center")
    with head_col:
        section_header("Candidate database", f"{len(people)} {'person' if len(people) == 1 else 'people'}")
    with search_col:
        search = st.text_input("Search", placeholder="Search name, email or skill…",
                               icon=":material/search:", label_visibility="collapsed")
    with sort_col:
        sort_by = st.selectbox("Sort", ["Newest first", "Oldest first", "Name A–Z", "Most skills"],
                               label_visibility="collapsed")

    view = people.copy()
    if search:
        q = search.lower()
        view = view[view.apply(lambda r: q in f"{r['name']} {r.email} {r.skills}".lower(), axis=1)]
    if sort_by == "Oldest first":
        view = view.iloc[::-1]
    elif sort_by == "Name A–Z":
        view = view.sort_values("name", key=lambda c: c.fillna("").str.lower().replace("not found", "\uffff"))
    elif sort_by == "Most skills":
        view = view.assign(n=view["skill_list"].str.len()).sort_values(["n", "name"], ascending=[False, True])

    with export_col:
        export = view.assign(skills=view["skill_list"].str.join(", "))[["name", "email", "skills", "created_at"]]
        export.columns = ["Name", "Email", "Skills", "Added"]
        st.download_button("Export", export.to_csv(index=False), "candidates.csv", "text/csv",
                           icon=":material/download:", width="stretch", disabled=view.empty)

    if people.empty:
        empty_state("inbox", "No candidates yet", "Upload a resume in the left panel — it will be listed here.")
    elif view.empty:
        empty_state("search", "No matches", f"No candidate matches “{html.escape(search)}”.")
    else:
        head_main, _ = st.columns([14, 1.4], gap="small")
        with head_main:
            render('<div class="chead"><span>#</span><span></span><span>Candidate</span>'
                   '<span>Skills</span><span class="r">Added</span></div>')
        for n, row in enumerate(view.itertuples(), start=1):
            has_name = row.name and row.name != "Not Found"
            initials = "".join(w[0] for w in row.name.split()[:2]).upper() if has_name else "?"
            added = "—"
            if isinstance(row.created_at, str) and row.created_at:  # older records have no date (NaN)
                added_at = datetime.fromisoformat(row.created_at)
                added = f"{added_at:%b} {added_at.day}"
            skills_html = chips(row.skill_list, "neutral") or '<span class="muted">No tracked skills</span>'
            email_html = html.escape(row.email) if row.email not in (None, "Not Found") else "No email found"
            main_col, del_col = st.columns([14, 1.4], gap="small", vertical_alignment="center")
            with main_col:
                render(f"""<div class="crow"><span class="cnum">{n}</span>
                           <div class="avatar">{html.escape(initials)}</div>
                           <div class="cmain"><div class="cname">{html.escape(row.name if has_name else "Unknown name")}</div>
                           <div class="cmail">{email_html}</div></div>
                           <div class="cskills">{skills_html}</div>
                           <span class="cadded">{added}</span></div>""")
            with del_col:
                label = row.name if has_name else row.email
                with st.popover(":material/delete:", help="Remove this candidate", key=f"cpop_{row.id}"):
                    st.markdown(f"**Remove this candidate?**  \n{label}")
                    st.caption("Deletes their profile from the database. Booked interviews are kept.")
                    if st.button("Yes, remove", key=f"cdel_{row.id}", type="primary",
                                 icon=":material/delete:", width="stretch"):
                        delete_candidate(row.person)
                        st.toast(f"Removed {label}", icon=":material/delete:")
                        st.rerun()
