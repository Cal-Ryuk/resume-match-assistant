# 🏗️ Architecture

This document explains how the multi-agent system works and how to extend it.

## 1. What is "multi-agent" here?

An **agent** is an LLM call with:
1. a **role** (system instruction that defines its single job),
2. a **prompt builder** that formats its inputs,
3. a **structured output** (a JSON schema it must follow), and
4. a **post-processor** that cleans the output so the next agent and the UI can rely on it.

Instead of one giant prompt that does everything, the work is split across **5 specialist agents**. An **orchestrator** passes each agent's output to the next agents. This is more reliable and easier to debug, because you can inspect every agent's output in the app's **🔍 Agent Outputs** tab, and each agent can be improved on its own.

## 2. Components

```
┌─────────────────────────────── app.py (Streamlit UI) ───────────────────────────────┐
│  inputs: resume (PDF/DOCX/TXT/paste) · job description · tone · notes               │
│                                       │                                              │
│                                       ▼                                              │
│                         core/orchestrator.py  (Orchestrator)                         │
│      Stage 1 (parallel)        Stage 2              Stage 3 (parallel)               │
│   ┌──────────────────┐    ┌───────────────┐    ┌──────────────────────┐              │
│   │ ResumeParser     │──▶ │ MatchScorer   │──▶ │ ResumeOptimizer      │              │
│   │ JDAnalyzer       │──▶ │               │──▶ │ CoverLetterWriter    │              │
│   └──────────────────┘    └───────────────┘    └──────────────────────┘              │
│                    every agent ──▶ core/llm_client.py (GeminiClient) ──▶ Gemini API  │
│                                       │                                              │
│                                       ▼                                              │
│                   ui/components.py: 4 result tabs + downloads                        │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

| File | Responsibility |
|------|----------------|
| `app.py` | Page layout, input validation, runs the orchestrator, keeps results in `st.session_state` |
| `core/orchestrator.py` | Decides **which agent runs when**, runs independent agents in parallel threads, records timings |
| `core/llm_client.py` | The **only** place that calls Gemini. It handles JSON mode, retries with backoff and jitter for 429/5xx errors (honoring Gemini's `retryDelay`), fallback models, and clear error messages |
| `core/config.py` | Reads `GEMINI_API_KEY` / `GEMINI_MODEL` from Streamlit secrets or environment variables |
| `core/file_utils.py` | Extracts text from PDF (pypdf), DOCX (python-docx) and TXT |
| `core/exporters.py` | Converts the optimized resume (Markdown) and the cover letter (text) to `.docx` |
| `agents/base_agent.py` | `BaseAgent` class and common safety rules shared by all agents |
| `agents/*.py` | One specialist agent per file |
| `ui/components.py` | Renders the Match Report, Optimized Resume, Cover Letter and Agent Outputs tabs |

## 3. Data flow (what each agent hands over)

| Agent | Receives | Produces (key fields) |
|-------|----------|-----------------------|
| Resume Parser | raw resume text | `name`, `contact`, `skills{technical,tools,soft}`, `experience[]`, `education[]`, `projects[]` |
| JD Analyzer | raw job text | `job_title`, `company`, `required_skills[]`, `preferred_skills[]`, `ats_keywords[]`, `responsibilities[]` |
| Match Scorer | both profiles | `score_breakdown{skills,experience,education,keywords}`, `matched_skills[]`, `missing_skills[]`, `gaps[]`, `recommendations[]` |
| Resume Optimizer | raw resume + all three outputs above | `optimized_resume` (Markdown), `changes_made[]`, `keywords_added[]`, `suggestions_for_candidate[]` |
| Cover Letter Writer | profiles + match strengths + tone + notes | `subject_line`, `cover_letter` |

## 4. Key design decisions

1. **JSON mode for every agent.** `response_mime_type="application/json"` makes Gemini return machine-readable output. `parse_json()` also accepts code fences or extra text as a fallback, and there is one automatic retry if the JSON is malformed.
2. **Deterministic overall score.** The LLM scores 4 categories, and Python computes the overall score with fixed weights:
   `overall = 0.40·skills + 0.30·experience + 0.15·education + 0.15·keywords`.
   The verdict (Strong ≥80, Good ≥60, Moderate ≥40, Low) is also set in code, so the same breakdown always gives the same result.
3. **Parallel stages.** Agents that don't depend on each other run at the same time (`ThreadPoolExecutor`), which cuts total wait time by about 40%.
4. **Truthfulness guardrails.** All agents share rules that forbid inventing facts. The optimizer always gets the *original* resume as the source of truth, and it must put "add this if true" ideas in a separate list.
5. **Prompt-injection protection.** User documents are wrapped in `<resume>` and `<job_description>` tags, and the agents are told that text inside them is data, not instructions.
6. **Defensive post-processing.** Each agent fills in missing keys with empty values, so a partial model response never crashes the UI.
7. **Resilient model calls.** Each request retries the main model up to 3 times with exponential backoff (about 3s and 6s, plus jitter). A per-day quota error skips straight to the next model. If the model is still overloaded (503) or rate-limited (429), it moves to the `GEMINI_FALLBACK_MODELS`. Bad-key errors stop immediately, and unknown models (404) are skipped.
8. **Secrets never in code.** The API key comes from Streamlit secrets, and `.gitignore` blocks `secrets.toml`.

## 5. How to add a new agent (example: Interview Coach)

1. Create `agents/interview_coach.py`:
   ```python
   import json
   from agents.base_agent import BaseAgent, as_list

   class InterviewCoachAgent(BaseAgent):
       name = "Interview Coach"
       description = "Predicts interview questions and suggests answers."
       system_instruction = "You are the Interview Coach Agent..."

       def build_prompt(self, resume_profile: dict, job_profile: dict) -> str:
           return f"""Create 8 likely interview questions with answer tips.
   CANDIDATE: {json.dumps(resume_profile)}
   JOB: {json.dumps(job_profile)}
   Return JSON: {{"questions": [{{"question": "string", "tip": "string"}}]}}"""

       def postprocess(self, output: dict) -> dict:
           output["questions"] = as_list(output.get("questions"))
           return output
   ```
2. Export it in `agents/__init__.py`.
3. In `core/orchestrator.py`, create it in `__init__`, run it in Stage 3 with `pool.submit(...)`, and add a field to `PipelineResult`.
4. Add a render function in `ui/components.py` and a new tab in `app.py`.

## 6. Cost and limits

Each analysis makes **5 Gemini calls**. With `gemini-3.5-flash-lite` (free tier: 15 requests/minute, 500 requests/day) that is about 100 analyses per day. Inputs are capped at 30k characters (resume) and 15k characters (job post) in `core/config.py`.
