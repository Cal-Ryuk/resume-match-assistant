"""Thin wrapper around the Google Gen AI SDK (Gemini).

All agents talk to the model through this one class, so retries, model
fallback, JSON parsing and error handling live in a single place.

Resilience strategy for each request:
  1. Try the primary model, retrying temporary errors (429 rate limit,
     503 overloaded, ...) with exponential backoff + jitter. If Gemini says
     "retry in N seconds", we wait that long (up to a cap).
  2. If the primary model is still unavailable, try each fallback model.
  3. If a model's DAILY quota is used up, skip it immediately (waiting won't help).
  4. Errors that will never succeed (bad API key, bad request) stop immediately.
"""

import json
import random
import re
import threading
import time

from google import genai
from google.genai import types


class LLMError(Exception):
    """Raised when the model call fails or returns unusable output."""


# HTTP status codes that are worth retrying (rate limit / temporary server issues).
_RETRYABLE_CODES = {408, 429, 500, 502, 503, 504}
# Model doesn't exist / not available for this key -> skip to the next model.
_SKIP_MODEL_CODES = {404}

MAX_BACKOFF_SECONDS = 20
REQUEST_TIMEOUT_MS = 90_000  # give up on a single hung request after 90s


class GeminiClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        fallback_models: list[str] | None = None,
        max_retries: int = 3,
    ):
        if not api_key:
            raise LLMError("Missing Gemini API key.")
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS),
        )
        self.model = model
        self.fallback_models = [m for m in (fallback_models or []) if m and m != model]
        self.max_retries = max_retries
        self.models_used: set[str] = set()  # which models actually answered
        self._lock = threading.Lock()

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
        tried: list[str] = []

        for model in [self.model, *self.fallback_models]:
            tried.append(model)
            for attempt in range(1, self.max_retries + 1):
                try:
                    response = self.client.models.generate_content(
                        model=model,
                        contents=prompt,
                        config=config,
                    )
                    text = (response.text or "").strip()
                    if not text:
                        raise LLMError("The model returned an empty response.")
                    with self._lock:
                        self.models_used.add(model)
                    return text
                except Exception as exc:  # noqa: BLE001 - re-raised as LLMError below
                    last_error = exc
                    code = getattr(exc, "code", None)

                    if code in _SKIP_MODEL_CODES or _is_daily_quota_error(exc):
                        break  # model unavailable / daily quota used up -> next model
                    if code is not None and code not in _RETRYABLE_CODES:
                        # Bad key / bad request: no point retrying or switching models.
                        raise LLMError(_friendly_error(exc, tried)) from exc
                    if attempt == self.max_retries:
                        break  # give up on this model -> next model

                    wait = _retry_delay(exc, attempt)
                    if wait is None:
                        break  # Gemini asked for a very long wait -> next model
                    time.sleep(wait)

        raise LLMError(_friendly_error(last_error, tried)) from last_error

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
def _is_daily_quota_error(exc: Exception) -> bool:
    """True if a 429 is about the per-DAY quota (resets daily, so retrying is pointless)."""
    return getattr(exc, "code", None) == 429 and "perday" in str(exc).lower()


def _retry_delay(exc: Exception, attempt: int) -> float | None:
    """Seconds to wait before the next attempt, or None to switch model instead."""
    # 429 responses often include e.g. "retryDelay": "37s" - respect it.
    match = re.search(r"retryDelay['\"]?\s*:\s*['\"]?(\d+(?:\.\d+)?)s", str(exc))
    if match:
        suggested = float(match.group(1))
        if suggested > MAX_BACKOFF_SECONDS * 2:
            return None
        return suggested + random.uniform(0, 1)
    # Exponential backoff with jitter: ~3s, ~6s, ~12s ... capped.
    return min(MAX_BACKOFF_SECONDS, 3 * 2 ** (attempt - 1)) + random.uniform(0, 2)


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


def _friendly_error(exc: Exception | None, tried: list[str]) -> str:
    if exc is None:
        return "Unknown error calling Gemini."
    code = getattr(exc, "code", None)
    msg = str(exc)
    models = ", ".join(tried)
    if code in (401, 403) or "API key" in msg:
        return "Gemini rejected the API key. Check GEMINI_API_KEY in your Streamlit secrets."
    if code == 404:
        return f"Model not found (tried: {models}). Check GEMINI_MODEL in your Streamlit secrets."
    if code == 429 and _is_daily_quota_error(exc):
        return (
            f"Daily free quota is used up for: {models}. It resets at midnight Pacific time. "
            "Add another model to GEMINI_FALLBACK_MODELS in Secrets, or try again tomorrow."
        )
    if code == 429:
        return (
            f"Gemini rate limit / quota reached (tried: {models}). "
            "Wait 1-2 minutes and try again, or check your quota in Google AI Studio."
        )
    if code in (500, 502, 503, 504):
        return (
            f"Gemini is overloaded right now (tried: {models}). This is temporary on "
            "Google's side - please try again in a few minutes."
        )
    return f"Gemini request failed: {msg}"
