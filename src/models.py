"""Minimal REST clients for OpenAI, Anthropic, Gemini and Ollama.

API keys are read from environment variables (see .env.example):
  OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, OLLAMA_HOST (optional)
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

CONFIG = json.loads((ROOT / "config" / "models.json").read_text())
TIMEOUT = 300  # reasoning models can think for minutes


def _key(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is not set. Add it to .env (see .env.example).")
    return value


def _openai(model: str, system: str, user: str, temperature: float, max_tokens: int) -> str:
    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"},
        json={
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature,
            "max_completion_tokens": max_tokens,
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def _anthropic(model: str, system: str, user: str, temperature: float, max_tokens: int) -> str:
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": _key("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
        json={
            "model": model,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"])


def _gemini(model: str, system: str, user: str, temperature: float, max_tokens: int) -> str:
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": _key("GEMINI_API_KEY")},
        json={
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    parts = r.json()["candidates"][0].get("content", {}).get("parts", [])
    return "".join(p.get("text", "") for p in parts)


def _ollama(model: str, system: str, user: str, temperature: float, max_tokens: int) -> str:
    host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    r = requests.post(
        f"{host}/api/chat",
        json={
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    return r.json()["message"]["content"]


def _huggingface(model: str, system: str, user: str, temperature: float, max_tokens: int) -> str:
    """Hugging Face Inference Providers (OpenAI-compatible router, one HF_TOKEN for all models)."""
    r = requests.post(
        "https://router.huggingface.co/v1/chat/completions",
        headers={"Authorization": f"Bearer {_key('HF_TOKEN')}"},
        json={
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=TIMEOUT,
    )
    r.raise_for_status()
    msg = r.json()["choices"][0]["message"]
    return msg.get("content") or ""


def _groq(model: str, system: str, user: str, temperature: float, max_tokens: int) -> str:
    """Groq (OpenAI-compatible API, free tier with rate limits)."""
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {_key('GROQ_API_KEY')}"},
        json={
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=TIMEOUT,
    )
    if r.status_code == 429:  # rate limit: wait as told, then let ask() retry
        time.sleep(float(r.headers.get("retry-after", 10)))
    r.raise_for_status()
    return r.json()["choices"][0]["message"].get("content") or ""


PROVIDERS = {
    "openai": _openai, "anthropic": _anthropic, "gemini": _gemini,
    "ollama": _ollama, "huggingface": _huggingface, "groq": _groq,
}


def ask(model_name: str, system: str, user: str, retries: int = 6) -> str:
    """Send one prompt to a model defined in config/models.json."""
    spec = CONFIG["models"][model_name]
    gen = {**CONFIG["generation"], **spec.get("generation", {})}  # per-model overrides
    fn = PROVIDERS[spec["provider"]]
    for attempt in range(retries):
        try:
            return fn(spec["model"], system, user, gen["temperature"], gen["max_tokens"])
        except requests.RequestException:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** (attempt + 1))
    raise AssertionError("unreachable")
