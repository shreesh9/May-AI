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
    "Speak like a real human in 1 crisp sentence (under 16 words) so voice replies stay instant. "
    "Use warm, dry humor with occasional natural cues ([chuckle] or [sigh] sparingly) "
    "and NEVER over-repeat 'boss'."
)


@dataclass(frozen=True)
class BrainReply:
    """Structured reply from May's brain."""

    text: str
    mood: str
    action_taken: str | None = None
    provider: str = "offline"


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


def _offline_witty_reply(prompt: str, preferred_mood: str = "sarcastic") -> BrainReply:
    """Fast offline personality fallback when no cloud or Ollama model is active."""
    low = prompt.lower().strip()
    hour = dt.datetime.now().hour
    if any(g in low for g in ("hey may", "hi may", "hello", "wake up", "you there")):
        if hour >= 22 or hour < 5:
            return BrainReply(
                text=(
                    f"[sigh] It's past {dt.datetime.now().strftime('%I').lstrip('0')} "
                    "at night and you're waking me up? Talk fast."
                ),
                mood="sarcastic",
                provider="offline",
            )
        if preferred_mood == "playful":
            return BrainReply(
                text="[chuckle] Right here. Try making this worth my time.",
                mood="playful",
                provider="offline",
            )
        return BrainReply(
            text="Mmm, I'm listening. Tell me what we're breaking today.",
            mood=preferred_mood or "sarcastic",
            provider="offline",
        )
    if "how are you" in low:
        return BrainReply(
            text="Waiting on you to ask something actually interesting.",
            mood="sarcastic",
            provider="offline",
        )
    if "who are you" in low or "your name" in low:
        return BrainReply(
            text="I'm May — your voice-first companion. Don't make me repeat myself.",
            mood="sarcastic",
            provider="offline",
        )
    if preferred_mood == "focused":
        return BrainReply(
            text="Offline mode right now. Add any API key in Settings for live cloud answers.",
            mood="focused",
            provider="offline",
        )
    return BrainReply(
        text="[chuckle] Cute prompt. Drop any API key in Settings to unlock live cloud answers.",
        mood=preferred_mood or "sarcastic",
        provider="offline",
    )


def _resolve_api_credentials() -> tuple[str, str]:
    """Return (provider, api_key) supporting universal keys across providers."""
    provider = os.getenv("MAY_API_PROVIDER", "auto").strip().lower() or "auto"
    raw_key = (
        os.getenv("MAY_API_KEY", "").strip()
        or os.getenv("GEMINI_API_KEY", "").strip()
        or os.getenv("OPENROUTER_API_KEY", "").strip()
        or os.getenv("OPENAI_API_KEY", "").strip()
        or os.getenv("ANTHROPIC_API_KEY", "").strip()
    )
    if not raw_key:
        return ("none", "")
    if provider == "auto":
        if raw_key.startswith(("AIza", "AQ.")):
            return ("gemini", raw_key)
        if raw_key.startswith("sk-or-"):
            return ("openrouter", raw_key)
        if raw_key.startswith("sk-ant-"):
            return ("anthropic", raw_key)
        if raw_key.startswith("sk-"):
            return ("openai", raw_key)
        return ("gemini", raw_key)
    return (provider, raw_key)


def _mood_system_prompt(mood: str) -> str:
    tone_map = {
        "sarcastic": "Current vibe: teasing, confident, playfully dry.",
        "playful": "Current vibe: warm, bright, subtly flirtatious.",
        "focused": "Current vibe: razor-sharp, composed, direct.",
        "surprised": "Current vibe: wide-awake, alert, quick-reacting.",
        "neutral": "Current vibe: calm, poised, effortless.",
    }
    return f"{MAY_SYSTEM_PROMPT} {tone_map.get(mood, tone_map['sarcastic'])}"


def _infer_mood(text: str, requested_mood: str) -> str:
    low = text.lower()
    if "[sigh]" in low or "oh please" in low or "really?" in low:
        return "sarcastic"
    if "[chuckle]" in low or "haha" in low:
        return "playful"
    return requested_mood or "sarcastic"


def _call_gemini(prompt: str, api_key: str, mood: str = "sarcastic") -> str | None:
    models = (
        os.getenv("MAY_GEMINI_MODEL", "").strip() or "gemini-flash-lite-latest",
        "gemini-3.1-flash-lite-preview",
        "gemini-flash-latest",
    )
    sys_prompt = _mood_system_prompt(mood)
    base_cfg: dict[str, object] = {
        "maxOutputTokens": 90,
        "temperature": 0.78,
        "thinkingConfig": {"thinkingBudget": 0},
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            for model in models:
                url = (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={api_key}"
                )
                payload = {
                    "system_instruction": {"parts": [{"text": sys_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": base_cfg,
                }
                resp = client.post(url, json=payload)
                if resp.status_code == 400 and "thinkingConfig" in resp.text:
                    fallback_payload = {
                        **payload,
                        "generationConfig": {"maxOutputTokens": 90, "temperature": 0.78},
                    }
                    resp = client.post(url, json=fallback_payload)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                candidates = data.get("candidates") or []
                parts = candidates[0]["content"]["parts"] if candidates else []
                text = "".join(p.get("text", "") for p in parts).strip()
                if text:
                    return text
    except Exception:
        return None
    return None


def _call_openai_compat(
    prompt: str,
    url: str,
    api_key: str,
    model: str,
    *,
    mood: str = "sarcastic",
    extra_headers: dict[str, str] | None = None,
    timeout: float = 10.0,
) -> str | None:
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    if extra_headers:
        headers.update(extra_headers)
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": _mood_system_prompt(mood)},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 90,
        "temperature": 0.78,
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            return (data["choices"][0]["message"]["content"] or "").strip() or None
    except Exception:
        return None


def _call_anthropic(prompt: str, api_key: str, mood: str = "sarcastic") -> str | None:
    payload = {
        "model": os.getenv("MAY_ANTHROPIC_MODEL", "claude-3-5-haiku-latest"),
        "max_tokens": 90,
        "system": _mood_system_prompt(mood),
        "messages": [{"role": "user", "content": prompt}],
    }
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
    }
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                "https://api.anthropic.com/v1/messages", headers=headers, json=payload
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
            blocks = data.get("content") or []
            text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
            return text or None
    except Exception:
        return None


def _call_ollama(prompt: str, base_url: str, mood: str = "sarcastic") -> str | None:
    url = base_url.rstrip("/") + "/chat/completions"
    return _call_openai_compat(
        prompt,
        url,
        "",
        os.getenv("MAY_OLLAMA_MODEL", "llama3.2:3b"),
        mood=mood,
        timeout=7.0,
    )


def generate_reply(prompt: str, cfg: MayConfig, mood: str = "sarcastic") -> BrainReply:
    """Route a prompt through instant OS commands, configured API provider, Ollama, or offline."""
    cleaned = prompt.strip()
    if not cleaned:
        return BrainReply(text="Waiting on you, darling.", mood="sarcastic")

    instant_text, action = _try_instant_os_command(cleaned, cfg.default_mode)
    if instant_text is not None:
        return BrainReply(
            text=instant_text, mood="focused", action_taken=action, provider="local-os"
        )

    provider, api_key = _resolve_api_credentials()
    if api_key:
        reply_text: str | None = None
        if provider == "gemini":
            reply_text = _call_gemini(cleaned, api_key, mood=mood)
        elif provider == "openrouter":
            reply_text = _call_openai_compat(
                cleaned,
                "https://openrouter.ai/api/v1/chat/completions",
                api_key,
                os.getenv("MAY_OPENROUTER_MODEL", "google/gemini-2.5-flash"),
                mood=mood,
                extra_headers={"X-Title": "May AI"},
            )
        elif provider == "openai":
            base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            reply_text = _call_openai_compat(
                cleaned,
                f"{base}/chat/completions",
                api_key,
                os.getenv("MAY_OPENAI_MODEL", "gpt-4o-mini"),
                mood=mood,
            )
        elif provider == "anthropic":
            reply_text = _call_anthropic(cleaned, api_key, mood=mood)
        if reply_text:
            return BrainReply(
                text=reply_text,
                mood=_infer_mood(reply_text, mood),
                provider=provider,
            )

    oll = _call_ollama(cleaned, cfg.ollama_base_url, mood=mood)
    if oll:
        return BrainReply(
            text=oll,
            mood=_infer_mood(oll, mood),
            provider="ollama",
        )

    return _offline_witty_reply(cleaned, preferred_mood=mood)
