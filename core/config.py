"""Central configuration for the app.

The Gemini API key and model name are read (in order of priority) from:
  1. Streamlit secrets  (Streamlit Community Cloud -> App settings -> Secrets)
  2. Environment variables
  3. Built-in defaults (model only)
"""

import os

import streamlit as st

DEFAULT_MODEL = "gemini-3.5-flash-lite"  # free tier: 15 RPM, 500 requests/day
# Tried in order when the main model is overloaded / rate-limited.
DEFAULT_FALLBACK_MODELS = ["gemini-3.1-flash-lite"]  # free tier: 15 RPM, 500 requests/day

# Input size limits (characters) - keeps prompts fast and within token limits.
MAX_RESUME_CHARS = 30_000
MAX_JD_CHARS = 15_000
MIN_INPUT_CHARS = 100

COVER_LETTER_TONES = [
    "Professional",
    "Enthusiastic",
    "Confident",
    "Friendly",
    "Formal",
]


def _from_secrets(key: str):
    """Read a value from st.secrets without crashing if no secrets file exists."""
    try:
        return st.secrets.get(key)
    except Exception:
        return None


def get_api_key() -> str | None:
    return _from_secrets("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")


def get_model_name() -> str:
    return _from_secrets("GEMINI_MODEL") or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL


def get_fallback_models() -> list[str]:
    """Models to try if the main model is overloaded (503) or rate-limited (429).

    Set GEMINI_FALLBACK_MODELS in secrets as a list or a comma-separated string,
    e.g.  GEMINI_FALLBACK_MODELS = ["gemini-3.1-flash-lite"]
    Set it to an empty list [] to disable fallback.
    """
    value = _from_secrets("GEMINI_FALLBACK_MODELS")
    if value is None:
        value = os.getenv("GEMINI_FALLBACK_MODELS")
    if value is None:
        return list(DEFAULT_FALLBACK_MODELS)
    if isinstance(value, str):
        value = value.split(",")
    return [str(m).strip() for m in value if str(m).strip()]
