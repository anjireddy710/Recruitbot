# ⬡ Ethic Core — Talent Intelligence

**Hire on merit. Match on skills.**

Ethic Core is a recruiting assistant built with [Streamlit](https://streamlit.io). It reads resumes, scores candidates purely on their skills against any job description, answers common candidate questions, and books recruiter interviews, sending each candidate an email confirmation with a calendar invite.

🌐 **Live app:** https://ethicruit.onrender.com · 💼 [LinkedIn](https://www.linkedin.com/in/ethicruit/)

---

## ✨ Features

### 📄 Resume parsing
Upload a **PDF** or **DOCX** resume in the left panel. Ethic Core extracts:
- **Name**: the first pair of capitalised words
- **Email**: the first email address found
- **Skills**: whole-word matches against 23 tracked skills (Python, Java, SQL, C++, Machine Learning, AI, JavaScript, React, Angular, Node.js, HTML, CSS, Docker, Kubernetes, AWS, Lambda, S3, Azure, GCP, Cloud, Agile, Scrum, Project Management)

The profile appears as a card in the sidebar and is saved to the database. Uploading a resume with the same email again **updates** that person instead of creating a duplicate.

### 🎯 Job matching
Paste a job description under the resume. A **Job match** card shows instantly:
- A **match score** (% of the job's required skills the candidate has), with a progress bar and a Strong / Partial / Low label
- **Matching skills** (✓ green) and **gaps** (✕ red)

A progress stepper in the header tracks the steps: upload resume → add job description → get match score.

### 💬 Assistant (chat)
A rule-based chat assistant (no external AI service) with one-click suggested questions:

| If the message contains… | Ethic Core replies with… |
|---|---|
| `what are the roles open` | Link to the careers page |
| `application status` | How to track an application |
| `resume shortlisted` | Shortlisting notification info |
| `skills required` | Commonly required skills |
| `process timeline` | Typical hiring timeline (2–3 weeks) |
| `pay range` | Compensation guidance |
| `visa` | H1B / OPT eligibility |
| `client` | When client details are shared |
| `hello` / `hi` | Introduction and what the assistant can do |
| `job` / `jd` / `match` | The candidate's match score, matching skills and gaps |
| `schedule` / `interview` | Points to the Schedule tab |
| `resume` / `upload` | Points to the resume upload |

### 📅 Interview scheduling with email confirmations
The **Schedule** tab books interviews with candidate name, email, date, time, duration (30–90 min), format (video / phone / on-site), meeting link or address, and notes.

When email is set up (see [Email setup](#-email-setup-gmail)), each booking sends the candidate:
- A branded HTML confirmation email with all the details and a **Join meeting** button
- A **calendar invite** (`.ics`) with a 30-minute reminder: "Add to calendar" in Gmail, Outlook and Apple Calendar
- A blind copy to the recruiter; candidate replies go to the recruiter

Upcoming interviews show their email status (**Email sent / Not emailed / Email failed**) and can be removed with a 🗑 button (with confirmation).

### 🗂️ Candidate database
The **Candidates** tab lists one row per person with initials, name, email, skill tags and the date added.
- **Search** by name, email or skill
- **Sort** by newest, oldest, name A–Z or most skills
- **Export** the list as CSV
- **Delete** a candidate (with confirmation)

### 🔐 Recruiter sign-in
- The app opens on a **Sign in** screen; nothing is visible until you enter an allowed email
- Only emails on the `ALLOWED_EMAILS` list get in (no public sign-up, no password)
- **Sign out** button in the sidebar; removing an account signs that person out on their next click

### 📊 Dashboard
KPI cards show total candidates, interviews booked, upcoming interviews, and average skills per profile.

---

## 📁 Project structure

```
Recruitbot/
├── recruitbot.py                 # The Ethic Core Streamlit app (UI, parsing, matching, database)
├── mailer.py                     # Interview confirmation emails + calendar invites via Gmail SMTP
├── auth.py                       # Email-only sign-in (allowed-email list)
├── site/                         # ethicruit.com: redirects visitors to the app sign-in (Render Static Site)
├── tests/                        # pytest suite (matching, candidates, email, sign-in, app)
├── requirements.txt              # Python dependencies
├── .streamlit/
│   ├── config.toml               # Theme (colours, font, dark sidebar)
│   └── secrets.toml.example      # Template for private settings (copy to secrets.toml)
├── app.py                        # Older ICONMA version of the app (not used by Ethic Core)
├── .github/workflows/
│   └── python-app.yml            # GitHub Actions: flake8 lint + pytest
└── README.md
```

Local-only files (git-ignored): `recruitbot.db` (SQLite database), `.streamlit/secrets.toml` (your private settings), `.venv/`.

---

## 🚀 Run locally

**Prerequisites:** Python 3.10 or newer.

```bash
git clone https://github.com/anjireddy710/Recruitbot.git
cd Recruitbot

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run recruitbot.py
```

Open **http://localhost:8501**. Before you can get past the sign-in screen, add your email to `ALLOWED_EMAILS` (below).

---

## 🔐 Sign-in setup

Sign-in is **email only**: anyone who types an email on the list gets in. List the allowed emails, comma separated:

- **Locally:** in `.streamlit/secrets.toml` add `ALLOWED_EMAILS = "you@company.com, teammate@company.com"`
- **On Render:** open the app service → **Environment** → add the variable `ALLOWED_EMAILS` with the same comma-separated list → **Save**

To give or remove access, edit the list. The emails are kept in settings, not in the code, so they aren't published in this public repo, and they survive the free plan's data resets.

---

## ✉️ Email setup (Gmail)

Emails are sent from a Gmail account using a **Google App Password**, a 16-letter password just for this app. Your normal Gmail password is **not** used and must never go in the code.

1. Turn on **2-Step Verification** for the Gmail account: https://myaccount.google.com/signinoptions/two-step-verification
2. Create an App Password at https://myaccount.google.com/apppasswords and copy the 16-letter code.
3. Copy the template and fill it in:
   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
   ```toml
   GMAIL_ADDRESS = "you@gmail.com"
   GMAIL_APP_PASSWORD = "abcd efgh ijkl mnop"
   RECRUITER_EMAIL = "you@gmail.com"          # optional: receives a copy of every confirmation
   MAIL_FROM_NAME = "Ethicruit Recruiting"    # optional: sender name candidates see
   TIMEZONE = "America/Los_Angeles"           # optional: timezone for interview times
   ```
4. Restart the app. The booking form's "Email confirmation" checkbox becomes active.

`secrets.toml` is git-ignored, so it is never pushed to GitHub.

---

## ☁️ Deploy on Render

1. Sign in to [Render](https://render.com) with GitHub → **New → Web Service** → pick this repo.
2. Settings:

   | Field | Value |
   |---|---|
   | Build command | `pip install -r requirements.txt` |
   | Start command | `streamlit run recruitbot.py --server.port $PORT --server.address 0.0.0.0 --server.headless true` |
   | Environment variables | `PYTHON_VERSION=3.12.7`, `ALLOWED_EMAILS` (who can sign in), plus the email settings above (`GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`, …) |

3. Every push to `main` redeploys automatically.

**Custom domain:** in Render → *Settings → Custom Domains*, add e.g. `app.ethicruit.com`, then add a **CNAME** record in your DNS (GoDaddy) with name `app` pointing to `<your-service>.onrender.com`. Render issues the HTTPS certificate automatically.

---

## 🛠️ Tech stack

| Library | Purpose |
|---|---|
| `streamlit` | Web UI, chat, forms and theming |
| `pandas` | Candidate list search, sort and CSV export |
| `PyPDF2` / `python-docx` | Extract text from PDF / DOCX resumes |
| `sqlite3` (stdlib) | Store candidates and interviews |
| `smtplib` + `email` (stdlib) | Send confirmation emails through Gmail |
| `certifi` | Trusted certificates for the secure Gmail connection |
| `nltk`, `pillow` | Used by the older `app.py` only |

---

## ⚠️ Known limitations

- **Data on free hosting is temporary.** SQLite lives on the server's disk; on Render's free plan it resets whenever the app restarts or redeploys. Use a paid disk or a hosted database (e.g. Supabase / PostgreSQL) for real use.
- **Free Render instances sleep** after about 15 minutes idle; the next visit takes 30–60 seconds to wake up.
- **Outgoing email may be blocked on free hosting.** If bookings show "Email failed — couldn't reach Gmail" on the live site but work locally, the host is blocking SMTP. Upgrade the plan or switch to an email API (Resend, SendGrid).
- **Name and email extraction are heuristic.** The first capitalised word pair (which could be a heading) is taken as the name.
- **Skill detection is keyword-based** and limited to the 23 tracked skills.
- **Deleting an interview doesn't notify the candidate**, and doesn't remove the event from their calendar.
- **Sign-in lasts one browser session.** Refreshing the page or closing the tab asks you to sign in again.
- **Email-only sign-in is not real security.** Anyone who knows an allowed email can get in. For real protection, switch to Google sign-in or emailed one-time codes.

---

## 🔮 Roadmap ideas

- Cancellation / reschedule emails that update the candidate's calendar
- Hosted database for persistent data in production
- Expandable skill list and smarter (AI-assisted) resume parsing
- "Sign in with Google" or emailed one-time codes, and "stay signed in"
