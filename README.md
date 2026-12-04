# 🛡️ Ethic Core — Fair, Skills-First Hiring Assistant

Ethic Core is a rule-based recruiting assistant built with [Streamlit](https://streamlit.io). Candidates can chat with it to get answers to common hiring questions, upload a resume to have their details extracted, and paste a job description to see which of their skills match the role.

---

## ✨ Features

### 💬 Chat assistant
A chat interface that answers questions using keyword matching (no external AI/LLM service is used):

| If the message contains… | Ethic Core replies with… |
|---|---|
| `what are the roles open` | Link to the ICONMA careers page |
| `application status` | How to track an application |
| `resume shortlisted` | Shortlisting notification info |
| `skills required` | Commonly required skills |
| `process timeline` | Typical hiring timeline (2–3 weeks) |
| `pay range` | Compensation guidance |
| `visa` | H1B / OPT eligibility |
| `client` | When client details are shared |
| `hello` | Introduction and what the bot can do |
| `resume` | Prompt to upload a resume |
| `job` / `jd` | Skill match between the uploaded resume and the pasted job description |
| `schedule` | Prompt to provide interview details |

`app.py` adds small-talk replies on top of these (`how are you?`, `who are you?`, `thank`, `bye`, `good morning`, `good evening`).

### 📄 Resume parsing
Upload a **PDF** or **DOCX** resume from the sidebar. Ethic Core extracts:
- **Name**: the first pair of capitalised words in the document
- **Email**: the first email address found
- **Skills**: matched against a built-in keyword list (Python, Java, SQL, C++, Machine Learning, AI, JavaScript, React, Angular, Node.js, HTML, CSS, Docker, Kubernetes, AWS, Azure, GCP, Cloud, Agile, Scrum, Project Management), normalised with NLTK's Porter stemmer
- **Resume snippet**: the first 500 characters of text

The parsed profile is shown in the sidebar and saved to a local SQLite database.

### 🎯 Job description matching
Paste a job description into the sidebar and click **Check Job Match** (or type "job" in the chat). Ethic Core extracts skills from the job description and lists the ones that overlap with the candidate's resume.

### 🗄️ Local database
On startup the app creates `recruitbot.db` (SQLite) in the working directory with two tables:

| Table | Columns |
|---|---|
| `candidates` | `id`, `name`, `email`, `skills`, `parsed_resume` |
| `interviews` | `id`, `candidate_email`, `interview_date`, `interview_time` |

---

## 📁 Project structure

```
Recruitbot/
├── recruitbot.py           # Main Streamlit app (base version)
├── app.py                  # Extended version: friendlier FAQ tone, small talk,
│                           #   ICONMA logo in sidebar, "Visit ICONMA Careers" link
├── requirements.txt        # Python dependencies
├── .github/workflows/
│   └── python-app.yml      # GitHub Actions: flake8 lint + pytest on push/PR to main
└── README.md
```

---

## 🚀 Getting started

### Prerequisites
- Python 3.10 or newer

### Installation

```bash
git clone https://github.com/anjireddy710/Recruitbot.git
cd Recruitbot

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Run

```bash
streamlit run recruitbot.py
```

Then open **http://localhost:8501** in your browser.

To run the extended version instead:

```bash
streamlit run app.py
```

> ⚠️ `app.py` loads a logo from `assets/ICONMA Logo.png`, which is not included in the repository. Add the image at that path before running it, or the app will error when it renders the sidebar.

---

## 🧭 How to use

1. **Chat:** type a question into the chat box at the bottom (e.g. "what is the process timeline?").
2. **Upload resume:** use the sidebar to upload a PDF/DOCX file. The extracted profile appears below the uploader.
3. **Match a job:** paste a job description into the sidebar text area and click **Check Job Match**.

---

## 🛠️ Tech stack

| Library | Purpose |
|---|---|
| `streamlit` | Web UI and chat interface |
| `PyPDF2` | Extract text from PDF resumes |
| `python-docx` | Extract text from DOCX resumes |
| `nltk` | Porter stemming to normalise skill keywords |
| `sqlite3` (stdlib) | Store candidates and interviews |
| `pillow` | Image support (sidebar logo in `app.py`) |

---

## ⚠️ Known limitations

- **Job-description matching misses many skills.** The skill regex in `find_job_matches` contains an empty alternative (`AI||JavaScript`). Because of it, only Python, Java, SQL, C++, Machine Learning and AI are detected in job descriptions. Skills such as React, Docker or AWS are never matched.
- **Matching is case-insensitive substring matching.** For example, "AI" also matches inside words like "maint**ai**n" or "det**ai**l", so it can produce false positives.
- **Interview scheduling is not wired up.** The `interviews` table and the `schedule_interview()` helper exist, but there is no UI that calls them yet.
- **Name and email extraction are heuristic.** The first capitalised word pair, which may be a heading, is taken as the name, and the first email-like string is taken as the email.
- **Duplicate records.** Every upload (and Streamlit rerun while a file is selected) inserts a new row into `candidates`.
- **CI has no tests.** The GitHub Actions workflow runs `pytest`, but the repository has no test files.

---

## 🔮 Possible improvements

- Fix the job-description regex and use word boundaries (`\b`) for keyword matching
- Add a sidebar form for interview scheduling
- Deduplicate candidates by email
- Replace keyword FAQs with an LLM or intent classifier for more natural conversation
- Add unit tests for the parsing and matching functions
