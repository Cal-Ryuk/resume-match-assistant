"""Thin wrapper around the Google Gen AI SDK (Gemini).

All agents talk to the model through this one class, so retries, JSON parsing
and error handling live in a single place.
"""

import json
import re
import time

from google import genai
from google.genai import types


class LLMError(Exception):
    """Raised when the model call fails or returns unusable output."""


# HTTP status codes that are worth retrying (rate limit / temporary server issues).
_RETRYABLE_CODES = {408, 429, 500, 502, 503, 504}


class GeminiClient:
    def __init__(self, api_key: str, model: str, max_retries: int = 3):
        if not api_key:
            raise LLMError("Missing Gemini API key.")
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.max_retries = max_retries

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def generate(
        self,
        prompt: str,
        system_instruction: str | None = None,
        json_mode: bool = False,
    ) -> str:
        """Send a prompt and return the raw text response."""
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json" if json_mode else "text/plain",
        )

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=config,
                )
                text = (response.text or "").strip()
                if not text:
                    raise LLMError("The model returned an empty response.")
                return text
            except Exception as exc:  # noqa: BLE001 - we re-raise as LLMError
                last_error = exc
                code = getattr(exc, "code", None)
                # Don't retry errors that will never succeed (bad key, bad model name...).
                if code is not None and code not in _RETRYABLE_CODES:
                    break
                if attempt < self.max_retries:
                    time.sleep(2**attempt)  # 2s, 4s, ...

        raise LLMError(_friendly_error(last_error)) from last_error

    def generate_json(self, prompt: str, system_instruction: str | None = None) -> dict:
        """Send a prompt and return the response parsed as a JSON object."""
        last_error: Exception | None = None
        for _ in range(2):  # one extra try if the model returns malformed JSON
            text = self.generate(prompt, system_instruction, json_mode=True)
            try:
                return parse_json(text)
            except ValueError as exc:
                last_error = exc
        raise LLMError(f"Could not parse the model's JSON output: {last_error}")


# ---------------------------------------------------------------------- #
# Helpers
# ---------------------------------------------------------------------- #
def parse_json(text: str) -> dict:
    """Parse JSON, tolerating ```json fences or extra text around the object."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            raise ValueError("No JSON object found in response.")
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise ValueError(str(exc)) from exc

    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object at the top level.")
    return data


def _friendly_error(exc: Exception | None) -> str:
    if exc is None:
        return "Unknown error calling Gemini."
    code = getattr(exc, "code", None)
    msg = str(exc)
    if code in (401, 403) or "API key" in msg:
        return "Gemini rejected the API key. Check GEMINI_API_KEY in your Streamlit secrets."
    if code == 404:
        return "Model not found. Check the GEMINI_MODEL name in your Streamlit secrets."
    if code == 429:
        return "Gemini rate limit / quota reached. Wait a minute and try again."
    return f"Gemini request failed: {msg}"
