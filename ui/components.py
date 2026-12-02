"""Reusable Streamlit rendering functions for each result tab."""

import re

import streamlit as st

from agents.match_scorer import SCORE_WEIGHTS
from core.exporters import markdown_to_docx_bytes, text_to_docx_bytes
from core.orchestrator import PipelineResult

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

AGENT_INFO = [
    ("🔎", "Resume Parser", "Extracts skills, experience and education from your resume."),
    ("📋", "JD Analyzer", "Finds required skills, keywords and expectations in the job post."),
    ("📊", "Match Scorer", "Scores your fit and lists matched and missing skills."),
    ("✍️", "Resume Optimizer", "Rewrites your resume for this job, using only true facts."),
    ("✉️", "Cover Letter Writer", "Drafts a tailored cover letter in your chosen tone."),
]


def _safe_filename(text: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", text or "").strip("_")
    return cleaned[:40] or fallback


def _bullets(items: list, icon: str = "•", empty: str = "None") -> None:
    if not items:
        st.caption(empty)
        return
    st.markdown("\n".join(f"{icon} {item}" for item in items))


def _score_color(score: int) -> str:
    if score >= 80:
        return "green"
    if score >= 60:
        return "blue"
    if score >= 40:
        return "orange"
    return "red"


# ---------------------------------------------------------------------- #
# Tabs
# ---------------------------------------------------------------------- #
def render_match_report(result: PipelineResult) -> None:
    report = result.match_report
    job = result.job_profile
    score = report["overall_score"]

    title = job.get("job_title") or "this role"
    company = f" at {job['company']}" if job.get("company") else ""
    st.subheader(f"Fit for {title}{company}")

    col_score, col_breakdown = st.columns([1, 2])
    with col_score:
        with st.container(border=True):
            st.markdown(
                f"<div style='text-align:center'>"
                f"<div style='font-size:3.5rem;font-weight:700;color:{_score_color(score)}'>{score}%</div>"
                f"<div style='font-size:1.2rem'>{report['verdict']}</div></div>",
                unsafe_allow_html=True,
            )
    with col_breakdown:
        for category, weight in SCORE_WEIGHTS.items():
            value = report["score_breakdown"][category]
            st.progress(value / 100, text=f"**{category.title()}** - {value}%  (weight {int(weight * 100)}%)")

    if report.get("summary"):
        st.info(report["summary"])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("##### ✅ Matched skills")
        _bullets(report["matched_skills"], "✅")
    with col2:
        st.markdown("##### 🟡 Partial matches")
        _bullets(report["partial_matches"], "🟡")
    with col3:
        st.markdown("##### ❌ Missing skills")
        _bullets(report["missing_skills"], "❌", empty="No missing skills found 🎉")

    col4, col5 = st.columns(2)
    with col4:
        st.markdown("##### 💪 Strengths")
        _bullets(report["strengths"])
    with col5:
        st.markdown("##### ⚠️ Gaps")
        _bullets(report["gaps"])

    st.markdown("##### 🎯 Recommendations")
    _bullets(report["recommendations"], "👉")

    if report["missing_keywords"]:
        with st.expander("Missing ATS keywords"):
            st.write(", ".join(report["missing_keywords"]))


def render_optimized_resume(result: PipelineResult) -> None:
    data = result.optimized_resume
    resume_md = data["optimized_resume"]
    if not resume_md:
        st.warning("The Resume Optimizer did not return a resume. Please try again.")
        return

    st.caption(
        "⚠️ Review carefully before using. Replace any [placeholders] with real values "
        "and remove anything that isn't accurate."
    )

    base_name = _safe_filename(result.resume_profile.get("name", ""), "resume")
    col1, col2 = st.columns(2)
    col1.download_button(
        "⬇️ Download as Word (.docx)",
        data=markdown_to_docx_bytes(resume_md),
        file_name=f"{base_name}_optimized_resume.docx",
        mime=DOCX_MIME,
    )
    col2.download_button(
        "⬇️ Download as Markdown (.md)",
        data=resume_md,
        file_name=f"{base_name}_optimized_resume.md",
        mime="text/markdown",
    )

    with st.container(border=True):
        st.markdown(resume_md)

    with st.expander("📝 What was changed and why"):
        _bullets(data["changes_made"])
    if data["keywords_added"]:
        with st.expander("🔑 Keywords added"):
            st.write(", ".join(data["keywords_added"]))
    if data["suggestions_for_candidate"]:
        with st.expander("💡 Suggestions (only add these if they're true for you)"):
            _bullets(data["suggestions_for_candidate"], "💡")


def render_cover_letter(result: PipelineResult) -> None:
    data = result.cover_letter
    if not data["cover_letter"]:
        st.warning("The Cover Letter Writer did not return a letter. Please try again.")
        return

    if data["subject_line"]:
        st.text_input("📧 Suggested email subject", value=data["subject_line"])

    st.caption("You can edit the letter below - the downloads include your edits.")
    edited = st.text_area("Cover letter", value=data["cover_letter"], height=480, label_visibility="collapsed")

    company = _safe_filename(result.job_profile.get("company", ""), "company")
    col1, col2 = st.columns(2)
    col1.download_button(
        "⬇️ Download as Word (.docx)",
        data=text_to_docx_bytes(edited),
        file_name=f"cover_letter_{company}.docx",
        mime=DOCX_MIME,
    )
    col2.download_button(
        "⬇️ Download as Text (.txt)",
        data=edited,
        file_name=f"cover_letter_{company}.txt",
        mime="text/plain",
    )


def render_agent_outputs(result: PipelineResult) -> None:
    st.caption("Raw JSON produced by each agent - useful for learning how the agents hand off work.")
    outputs = [
        ("🔎 Resume Parser", "Resume Parser", result.resume_profile),
        ("📋 JD Analyzer", "JD Analyzer", result.job_profile),
        ("📊 Match Scorer", "Match Scorer", result.match_report),
        ("✍️ Resume Optimizer", "Resume Optimizer", result.optimized_resume),
        ("✉️ Cover Letter Writer", "Cover Letter Writer", result.cover_letter),
    ]
    for label, key, data in outputs:
        seconds = result.timings.get(key)
        suffix = f"  ·  {seconds}s" if seconds is not None else ""
        with st.expander(f"{label}{suffix}"):
            st.json(data)


def render_agent_sidebar_info() -> None:
    with st.expander("🤖 Meet the agents", expanded=False):
        for icon, name, desc in AGENT_INFO:
            st.markdown(f"**{icon} {name}**  \n{desc}")
        st.caption(
            "Pipeline: Parser + Analyzer run in parallel → Scorer → Optimizer + Writer run in parallel."
        )
