# 🎯 Smart Resume & Job-Match Assistant

A **multi-agent AI application** that compares your resume with a job description. Five specialized AI agents work together to:

- 📊 **Score your fit** for the job (0–100%) with a category breakdown
- ✅ **List matched, partial and missing skills**, plus missing ATS keywords
- 📝 **Rewrite your resume** to target the role, using only true information
- ✉️ **Draft a tailored cover letter** in the tone you choose
- ⬇️ **Download** everything as Word (.docx), Markdown or text

Built with **Python**, **Streamlit** and **Google Gemini** (`gemini-3.5-flash-lite`).

---

## 🤖 The agents

| # | Agent | What it does | Input | Output |
|---|-------|--------------|-------|--------|
| 1 | 🔎 **Resume Parser** | Pulls out skills, experience, education and projects | Resume text | Candidate profile (JSON) |
| 2 | 📋 **JD Analyzer** | Finds required/preferred skills, ATS keywords and responsibilities | Job description | Job profile (JSON) |
| 3 | 📊 **Match Scorer** | Scores the fit and lists strengths, gaps and recommendations | Agents 1 + 2 | Match report (JSON) |
| 4 | ✍️ **Resume Optimizer** | Rewrites the resume for the job, without inventing facts | Resume + Agents 1–3 | Optimized resume (Markdown) |
| 5 | ✉️ **Cover Letter Writer** | Writes a tailored cover letter | Agents 1–3 + tone | Cover letter (text) |

### Pipeline

```mermaid
flowchart LR
    R[📄 Resume] --> A1[🔎 Resume Parser]
    J[📋 Job Description] --> A2[📋 JD Analyzer]
    A1 --> A3[📊 Match Scorer]
    A2 --> A3
    A3 --> A4[✍️ Resume Optimizer]
    A3 --> A5[✉️ Cover Letter Writer]
    R --> A4
    A4 --> O1[📝 Optimized Resume]
    A5 --> O2[✉️ Cover Letter]
    A3 --> O3[📊 Match Report]
```

Agents 1 and 2 run **in parallel**, then Agent 3 runs, then Agents 4 and 5 run **in parallel**. The full run takes about as long as 3 model calls instead of 5.

---

## 🗂️ Project structure

```
resume-match-assistant/
├── app.py                        # Streamlit entry point (UI + run button)
├── requirements.txt              # Python dependencies
├── agents/                       # One file per agent
│   ├── base_agent.py             # Shared agent logic + safety rules
│   ├── resume_parser.py          # Agent 1
│   ├── jd_analyzer.py            # Agent 2
│   ├── match_scorer.py           # Agent 3 (+ weighted score formula)
│   ├── resume_optimizer.py       # Agent 4
│   └── cover_letter_writer.py    # Agent 5
├── core/
│   ├── config.py                 # API key / model / limits
│   ├── llm_client.py             # Gemini wrapper (retries, JSON parsing)
│   ├── orchestrator.py           # Runs the agents in the right order
│   ├── file_utils.py             # PDF / DOCX / TXT text extraction
│   └── exporters.py              # Builds .docx downloads
├── ui/
│   └── components.py             # Result tabs (report, resume, letter, raw outputs)
├── samples/                      # Fictional resume + job post for demos
├── docs/
│   ├── ARCHITECTURE.md           # How the system works
│   ├── DEPLOYMENT_GUIDE.md       # GitHub → Streamlit Cloud, step by step
│   └── USER_GUIDE.md             # How to use the app
└── .streamlit/
    ├── config.toml               # Theme + upload limit
    └── secrets.toml.example      # Template for your API key (example only)
```

---

## 🚀 Deploy (no local setup needed)

1. Get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Upload this project to a **GitHub** repository.
3. Go to [share.streamlit.io](https://share.streamlit.io), click **Create app**, select your repo, and set the main file to `app.py`.
4. In **Advanced settings → Secrets**, paste:
   ```toml
   GEMINI_API_KEY = "your-key-here"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   ```
5. Click **Deploy**. 🎉

For full step-by-step instructions and troubleshooting, see **[docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)**.

---

## ⚙️ Configuration

| Secret | Required | Default | Description |
|--------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ | – | Your Google Gemini API key |
| `GEMINI_MODEL` | ❌ | `gemini-3.5-flash-lite` | Any Gemini model name |
| `GEMINI_FALLBACK_MODELS` | ❌ | `["gemini-3.1-flash-lite"]` | Models tried if the main one is overloaded or rate-limited. Use `[]` to disable |

If no key is found in secrets, the app shows a password box in the sidebar so you can paste a key for quick testing.

---

## 🛡️ Responsible AI and privacy

- Every agent is told **never to invent** jobs, skills, degrees or numbers. Ideas the candidate *could* add appear separately as "suggestions".
- Resume and job text are treated as **data, not instructions**, which protects against prompt injection.
- The app **does not store** documents. They are sent only to the Gemini API for processing.
- Always review AI-generated documents before sending them to an employer.

## ⚠️ Limitations

- Scanned or image-only PDFs can't be read. Use a text PDF or DOCX, or paste the text.
- Scores are AI estimates to guide you, not a guarantee of how a real ATS will rank you.
- The free Gemini tier has rate limits, and popular models are sometimes overloaded (503). The app retries with backoff and falls back to other models automatically. If everything is busy, wait a few minutes and retry.

## 🧩 Tech stack

Python 3.11+ · Streamlit · Google Gen AI SDK (`google-genai`) · pypdf · python-docx

## 📚 Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Deployment guide](docs/DEPLOYMENT_GUIDE.md)
- [User guide](docs/USER_GUIDE.md)
