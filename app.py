"""Smart Resume & Job-Match Assistant - Streamlit entry point.

Run on Streamlit Community Cloud with `app.py` as the main file.
"""

from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Smart Resume & Job-Match Assistant",
    page_icon="🎯",
    layout="wide",
)

from core.config import (  # noqa: E402  (imports after set_page_config on purpose)
    COVER_LETTER_TONES,
    MAX_JD_CHARS,
    MAX_RESUME_CHARS,
    MIN_INPUT_CHARS,
    get_api_key,
    get_fallback_models,
    get_model_name,
)
from core.file_utils import SUPPORTED_TYPES, extract_text_from_upload  # noqa: E402
from core.llm_client import GeminiClient, LLMError  # noqa: E402
from core.orchestrator import Orchestrator  # noqa: E402
from ui.components import (  # noqa: E402
    render_agent_outputs,
    render_agent_sidebar_info,
    render_cover_letter,
    render_match_report,
    render_optimized_resume,
)

SAMPLES_DIR = Path(__file__).parent / "samples"
PASTE, UPLOAD = "Paste text", "Upload file"


# ---------------------------------------------------------------------- #
# Callbacks
# ---------------------------------------------------------------------- #
def load_sample_data() -> None:
    st.session_state["resume_mode"] = PASTE
    st.session_state["resume_text"] = (SAMPLES_DIR / "sample_resume.txt").read_text(encoding="utf-8")
    st.session_state["job_text"] = (SAMPLES_DIR / "sample_job_description.txt").read_text(encoding="utf-8")


def clear_all() -> None:
    for key in ("result", "models_used", "resume_text", "job_text", "candidate_notes"):
        st.session_state.pop(key, None)


# ---------------------------------------------------------------------- #
# Sidebar
# ---------------------------------------------------------------------- #
with st.sidebar:
    st.header("⚙️ Settings")

    api_key = get_api_key()
    if api_key:
        st.success("Gemini API key loaded from secrets", icon="🔐")
    else:
        st.warning("No API key found in Streamlit secrets.", icon="⚠️")
        api_key = st.text_input(
            "Enter your Gemini API key",
            type="password",
            help="For quick testing only. For deployment, add GEMINI_API_KEY to Streamlit secrets.",
        )

    model_name = get_model_name()
    fallback_models = get_fallback_models()
    st.caption(f"Model: `{model_name}`")
    if fallback_models:
        st.caption("Fallback if busy: " + ", ".join(f"`{m}`" for m in fallback_models))

    tone = st.selectbox("Cover letter tone", COVER_LETTER_TONES, index=0)

    st.divider()
    render_agent_sidebar_info()
    st.divider()
    st.button("🧹 Clear everything", on_click=clear_all)
    st.caption("Your documents are only sent to the Gemini API for processing and are not stored by this app.")


# ---------------------------------------------------------------------- #
# Main page - inputs
# ---------------------------------------------------------------------- #
st.title("🎯 Smart Resume & Job-Match Assistant")
st.markdown(
    "Five AI agents work together to **score your fit** for a job, **find missing skills**, "
    "**rewrite your resume** for the role, and **draft a cover letter**."
)
st.button("✨ Try with sample data", on_click=load_sample_data)

col_resume, col_job = st.columns(2)

with col_resume:
    st.subheader("1️⃣ Your resume")
    mode = st.radio("Resume input", [UPLOAD, PASTE], horizontal=True, key="resume_mode", label_visibility="collapsed")
    uploaded_file = None
    if mode == UPLOAD:
        uploaded_file = st.file_uploader(
            "Upload your resume",
            type=SUPPORTED_TYPES,
            help="PDF, DOCX or TXT. Scanned/image PDFs are not supported.",
        )
    else:
        st.text_area("Paste your resume text", height=320, key="resume_text")

with col_job:
    st.subheader("2️⃣ Job description")
    st.text_area("Paste the full job description", height=320, key="job_text")

with st.expander("✉️ Optional: notes for your cover letter"):
    st.text_area(
        "Why do you want this job? Anything the letter should mention?",
        key="candidate_notes",
        placeholder="e.g. I've used this company's product for years; I'm relocating to Berlin in March...",
    )

run_clicked = st.button("🚀 Analyze & Generate", type="primary")


# ---------------------------------------------------------------------- #
# Run the multi-agent pipeline
# ---------------------------------------------------------------------- #
def get_resume_text() -> str:
    if mode == UPLOAD:
        if uploaded_file is None:
            return ""
        return extract_text_from_upload(uploaded_file)
    return st.session_state.get("resume_text", "")


if run_clicked:
    errors = []
    try:
        resume_text = get_resume_text().strip()
    except ValueError as exc:
        resume_text = ""
        errors.append(str(exc))
    job_text = st.session_state.get("job_text", "").strip()

    if not api_key:
        errors.append("Please add your Gemini API key (sidebar or Streamlit secrets).")
    if not errors and len(resume_text) < MIN_INPUT_CHARS:
        errors.append("Please upload or paste your resume (it looks empty or too short).")
    if len(job_text) < MIN_INPUT_CHARS:
        errors.append("Please paste the full job description (it looks empty or too short).")

    if errors:
        for err in errors:
            st.error(err)
    else:
        if len(resume_text) > MAX_RESUME_CHARS:
            st.warning(f"Resume is very long - only the first {MAX_RESUME_CHARS:,} characters are used.")
            resume_text = resume_text[:MAX_RESUME_CHARS]
        if len(job_text) > MAX_JD_CHARS:
            st.warning(f"Job description is very long - only the first {MAX_JD_CHARS:,} characters are used.")
            job_text = job_text[:MAX_JD_CHARS]

        with st.status("🤖 Agents are working... (this can take up to a minute)", expanded=True) as status:
            progress_bar = st.progress(0.0)

            def on_progress(step: int, total: int, message: str) -> None:
                status.write(message)
                progress_bar.progress((step - 1) / total)

            try:
                client = GeminiClient(api_key=api_key, model=model_name, fallback_models=fallback_models)
                orchestrator = Orchestrator(client)
                result = orchestrator.run(
                    resume_text=resume_text,
                    job_text=job_text,
                    tone=tone,
                    candidate_notes=st.session_state.get("candidate_notes", ""),
                    on_progress=on_progress,
                )
            except LLMError as exc:
                status.update(label="Something went wrong", state="error")
                st.error(str(exc))
            except Exception as exc:  # noqa: BLE001
                status.update(label="Something went wrong", state="error")
                st.error(f"Unexpected error: {exc}")
            else:
                progress_bar.progress(1.0)
                total_time = sum(result.timings.values())
                status.update(
                    label=f"✅ Done! All 5 agents finished (≈{total_time:.0f}s of agent work).",
                    state="complete",
                    expanded=False,
                )
                st.session_state["result"] = result
                st.session_state["models_used"] = sorted(client.models_used)


# ---------------------------------------------------------------------- #
# Results
# ---------------------------------------------------------------------- #
result = st.session_state.get("result")
if result:
    st.divider()
    used = st.session_state.get("models_used", [])
    if used and used != [model_name]:
        st.info(
            f"`{model_name}` was busy, so some agents used a fallback model. "
            "Models that answered: " + ", ".join(f"`{m}`" for m in used)
        )
    tab_match, tab_resume, tab_letter, tab_agents = st.tabs(
        ["📊 Match Report", "📝 Optimized Resume", "✉️ Cover Letter", "🔍 Agent Outputs"]
    )
    with tab_match:
        render_match_report(result)
    with tab_resume:
        render_optimized_resume(result)
    with tab_letter:
        render_cover_letter(result)
    with tab_agents:
        render_agent_outputs(result)
