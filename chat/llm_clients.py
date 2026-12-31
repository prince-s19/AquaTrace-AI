"""Thin pure-stdlib LLM provider adapters: Gemini primary + Groq fallback (DEC-007, DEC-044).

Security rules:
- Zero hardcoded API keys. Read ONLY from environment variables at runtime.
- Zero hardcoded model names (DEC-007). Model IDs come from GEMINI_MODEL and GROQ_MODEL env vars.
- Zero PII or secret values logged.
"""

from __future__ import annotations

import json
import os
from typing import Protocol
import urllib.request


class LLMProvider(Protocol):
    name: str

    def is_configured(self) -> bool: ...

    def generate(self, system_prompt: str, user_prompt: str, *, timeout: int = 15) -> str: ...


class GeminiRestProvider:
    """Calls Gemini generateContent REST API using env GEMINI_API_KEY and GEMINI_MODEL."""

    name = "gemini"

    def is_configured(self) -> bool:
        return bool(os.environ.get("GEMINI_API_KEY", "").strip() and os.environ.get("GEMINI_MODEL", "").strip())

    def generate(self, system_prompt: str, user_prompt: str, *, timeout: int = 15) -> str:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        model = os.environ.get("GEMINI_MODEL", "").strip()
        if not api_key or not model:
            raise RuntimeError("Gemini provider requires GEMINI_API_KEY and GEMINI_MODEL env vars.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 400},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        candidates = body.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(str(p.get("text", "")) for p in parts).strip()
        if not text:
            raise RuntimeError("Gemini returned empty text.")
        return text


class GroqRestProvider:
    """Optional fallback calling Groq OpenAI-compatible chat completions API via GROQ_API_KEY & GROQ_MODEL."""

    name = "groq"

    def is_configured(self) -> bool:
        return bool(os.environ.get("GROQ_API_KEY", "").strip() and os.environ.get("GROQ_MODEL", "").strip())

    def generate(self, system_prompt: str, user_prompt: str, *, timeout: int = 15) -> str:
        api_key = os.environ.get("GROQ_API_KEY", "").strip()
        model = os.environ.get("GROQ_MODEL", "").strip()
        if not api_key or not model:
            raise RuntimeError("Groq provider requires GROQ_API_KEY and GROQ_MODEL env vars.")

        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.0,
            "max_tokens": 400,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        choices = body.get("choices") or []
        if not choices:
            raise RuntimeError("Groq returned no choices.")
        text = str(choices[0].get("message", {}).get("content", "")).strip()
        if not text:
            raise RuntimeError("Groq returned empty text.")
        return text
