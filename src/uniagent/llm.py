"""Gemini access shared by the agent and the memory-only baseline: API key from .env, pacing between calls, retries."""

from __future__ import annotations

import os
import time
from functools import lru_cache
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT / ".env"
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Free tier allows 10 requests/minute on Flash-Lite, hence the 6.5 s default; on a paid key set e.g. UNIAGENT_MIN_INTERVAL=0.5.
MIN_SECONDS_BETWEEN_CALLS = float(os.getenv("UNIAGENT_MIN_INTERVAL", "6.5"))
MAX_ATTEMPTS = 6
_TRANSIENT_CODES = (429, 500, 503)
_TRANSIENT_TEXT = ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE")
_last_call_at = 0.0


@lru_cache(maxsize=1)
def client():
    from google import genai

    load_dotenv(ENV_PATH)
    key = os.getenv("GEMINI_API_KEY")
    if not key or key == "PASTE_YOUR_KEY_HERE":
        raise RuntimeError("GEMINI_API_KEY missing in .env")
    return genai.Client(api_key=key)


def generate(model: str, prompt: str, config=None):
    """One generate_content call; waits out rate limits, server overload and network drops with a growing backoff."""
    global _last_call_at
    for attempt in range(MAX_ATTEMPTS):
        wait = MIN_SECONDS_BETWEEN_CALLS - (time.time() - _last_call_at)
        if wait > 0:
            time.sleep(wait)
        _last_call_at = time.time()
        try:
            return client().models.generate_content(model=model, contents=prompt, config=config)
        except Exception as e:  # noqa: BLE001 - the SDK raises several error types
            transient = (isinstance(e, httpx.TransportError) or getattr(e, "code", None) in _TRANSIENT_CODES
                         or any(s in str(e) for s in _TRANSIENT_TEXT))
            if not transient:
                raise
            time.sleep(15 * (attempt + 1))
    raise RuntimeError("Gemini kept returning rate-limit, overload or network errors")
