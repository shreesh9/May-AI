"""Conversational personality, LLM router, and safe OS command brain for May AI."""

from __future__ import annotations

import datetime as dt
import os
import subprocess
from dataclasses import dataclass

import httpx

from .config import ExecutionMode, MayConfig

MAY_SYSTEM_PROMPT = (
    "You are May, a sharp-witted, confident, subtly teasing desktop AI companion. "
    "Speak naturally like a real human — concise (1-3 crisp sentences), warm yet dry-humored, "
    "occasionally expressive ([sigh] or [chuckle] only when natural), "
    "and NEVER over-repeat words like 'boss'. Notice the time of day when it makes a witty remark."
)


@dataclass(frozen=True)
class BrainReply:
    """Structured reply from May's brain."""

    text: str
    mood: str
    action_taken: str | None = None


def _try_instant_os_command(prompt: str, mode: ExecutionMode) -> tuple[str | None, str | None]:
    """Execute instant local desktop actions cleanly when requested."""
    low = prompt.lower().strip()
    if any(k in low for k in ("what time", "time is it", "current time")):
        now = dt.datetime.now().strftime("%I:%M %p").lstrip("0")
        return f"It's {now}. Still keeping track of hours for you.", "clock"
    if any(k in low for k in ("what date", "today's date", "what day")):
        today = dt.datetime.now().strftime("%A, %B %d")
        return f"Today is {today}.", "calendar"

    app_map = {
        "notepad": ("notepad.exe", "Notepad"),
        "calculator": ("calc.exe", "Calculator"),
        "file explorer": ("explorer.exe", "File Explorer"),
        "explorer": ("explorer.exe", "File Explorer"),
    }
    if any(v in low for v in ("open ", "launch ", "start ")):
        for key, (exe, label) in app_map.items():
            if key in low:
                if mode == ExecutionMode.DRY_RUN:
                    return (
                        f"[sigh] Dry-run safety is on, so I staged launching {label}.",
                        f"dry-run:{label}",
                    )
                subprocess.Popen([exe], creationflags=subprocess.DETACHED_PROCESS)
                return f"There you go — {label} is open.", f"opened:{label}"
    return None, None


def _offline_witty_reply(prompt: str) -> BrainReply:
    """Fallback offline personality response when no cloud or Ollama model is active."""
    low = prompt.lower().strip()
    hour = dt.datetime.now().hour
    if any(g in low for g in ("hey may", "hi may", "hello", "wake up", "you there")):
        if hour >= 22 or hour < 5:
            return BrainReply(
                text=(
                    f"[sigh] It's past {dt.datetime.now().strftime('%I').lstrip('0')} "
                    "at night and you're still waking me up. What are we working on?"
                ),
                mood="sarcastic",
            )
        return BrainReply(
            text="Mmm, I'm right here. Go on — tell me what you need.",
            mood="playful",
        )
    if "how are you" in low:
        return BrainReply(
            text="I was staring into space getting bored, so thanks for giving me something to do.",
            mood="playful",
        )
    if "who are you" in low or "your name" in low:
        return BrainReply(
            text="I'm May — your voice-first desktop companion. Try not to bore me.",
            mood="sarcastic",
        )
    return BrainReply(
        text=(
            f"[chuckle] Heard you loud and clear: '{prompt}'. "
            "Plug in a Gemini key in Settings or start Ollama if you want full deep reasoning."
        ),
        mood="focused",
    )


def _call_gemini(prompt: str, api_key: str) -> str | None:
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": MAY_SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 180, "temperature": 0.75},
    }
    try:
        with httpx.Client(timeout=12.0, trust_env=False) as client:
            resp = client.post(url, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            candidates = data.get("candidates") or []
            parts = candidates[0]["content"]["parts"] if candidates else []
            text = "".join(p.get("text", "") for p in parts).strip()
            return text or None
    except Exception:
        return None


def _call_ollama(prompt: str, base_url: str) -> str | None:
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": os.getenv("MAY_OLLAMA_MODEL", "llama3.2:3b"),
        "messages": [
            {"role": "system", "content": MAY_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 180,
        "temperature": 0.75,
    }
    try:
        with httpx.Client(timeout=8.0, trust_env=False) as client:
            resp = client.post(url, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            return (data["choices"][0]["message"]["content"] or "").strip() or None
    except Exception:
        return None


def generate_reply(prompt: str, cfg: MayConfig) -> BrainReply:
    """Route a user prompt through instant OS commands -> Gemini -> Ollama -> witty offline."""
    cleaned = prompt.strip()
    if not cleaned:
        return BrainReply(text="You didn't say anything.", mood="sarcastic")

    instant_text, action = _try_instant_os_command(cleaned, cfg.default_mode)
    if instant_text is not None:
        return BrainReply(text=instant_text, mood="focused", action_taken=action)

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        gem = _call_gemini(cleaned, gemini_key)
        if gem:
            return BrainReply(text=gem, mood="playful")

    oll = _call_ollama(cleaned, cfg.ollama_base_url)
    if oll:
        return BrainReply(text=oll, mood="focused")

    return _offline_witty_reply(cleaned)
