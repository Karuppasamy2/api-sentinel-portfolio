# backend/app/services/llm_service.py
#
# Optional LLM gateway for summary enrichment.
# Defaults to LLM_PROVIDER=none so the portfolio demo runs deterministically
# offline without requiring external API keys.

import json
import logging
import os
from app import config

logger = logging.getLogger("llm_service")


class LLMError(Exception):
    """Raised when LLM enrichment is disabled or unavailable."""


def parse_llm_json(raw_text: str, fallback=None):
    """Parse JSON returned by an LLM, stripping optional markdown fences."""
    if not raw_text or not raw_text.strip():
        return fallback

    try:
        text = raw_text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:]).strip()
        return json.loads(text)
    except Exception as e:
        logger.warning(f"[LLMService] JSON parse failed: {e}")
        return fallback


def _call_groq(messages: list) -> str:
    api_key = config.GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise LLMError("GROQ_API_KEY is not set")

    temperature = float(os.getenv("GROQ_TEMPERATURE", "0.2"))
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
    except Exception as e:
        raise LLMError(f"Failed to initialise Groq client: {e}")

    for model in [config.GROQ_MODEL_PRIMARY, config.GROQ_MODEL_FALLBACK]:
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=2048,
            )
            content = response.choices[0].message.content
            if content and content.strip():
                return content
        except Exception as e:
            logger.warning(f"[LLM] Groq model {model} failed: {e}")

    raise LLMError("All Groq models failed")


def _call_ollama(messages: list) -> str:
    import requests as _requests

    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    model = os.getenv("OLLAMA_DEFAULT_MODEL", "llama3.1:8b")
    timeout = int(os.getenv("OLLAMA_TIMEOUT", "60"))

    try:
        response = _requests.post(
            f"{ollama_url}/api/chat",
            json={"model": model, "messages": messages, "stream": False},
            timeout=timeout,
        )
        response.raise_for_status()
        content = response.json()["message"]["content"]
        if not content:
            raise LLMError("Ollama returned empty response")
        return content
    except Exception as e:
        raise LLMError(f"Ollama unavailable: {e}")


def _call_gemini(messages: list) -> str:
    from google import genai

    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        raise LLMError("GOOGLE_API_KEY is not set")

    prompt = "\n\n".join(m.get("content", "") for m in messages if m.get("content"))
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
        )
        if not response.text:
            raise LLMError("Gemini returned empty response")
        return response.text
    except Exception as e:
        raise LLMError(f"Gemini call failed: {e}")


def call_llm(messages: list) -> str:
    provider = os.getenv("LLM_PROVIDER", "none").lower().strip()
    if provider in ("", "none", "off", "disabled"):
        raise LLMError("Offline demo mode (LLM_PROVIDER=none)")
    if provider == "groq":
        return _call_groq(messages)
    if provider == "ollama":
        return _call_ollama(messages)
    if provider == "gemini":
        return _call_gemini(messages)
    raise LLMError(f"Unsupported LLM_PROVIDER: {provider!r}")
