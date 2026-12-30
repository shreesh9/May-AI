"""Runtime configuration and secret-safe helpers for May AI."""

from __future__ import annotations

import os
import re
from enum import StrEnum
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

KNOWN_KEY_VARS: tuple[str, ...] = (
    "MAY_API_KEY",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
)

_SECRET_PATTERN = re.compile(
    r"(AIza[0-9A-Za-z\-_]{20,}|AQ\.[0-9A-Za-z\-_]{20,}|sk-[0-9A-Za-z\-_]{16,}|Bearer\s+[0-9A-Za-z\-_\.]{16,})"
)


class ExecutionMode(StrEnum):
    """Supported desktop automation safety modes."""

    DRY_RUN = "dry-run"
    BACKGROUND = "background"
    DRIVE = "drive"
    GUIDE = "guide"


class VoiceAccent(StrEnum):
    """Starter pack voice accents."""

    UK = "uk"
    US = "us"
    INDIAN = "indian"


class MayConfig(BaseModel):
    """Validated runtime configuration loaded from local environment."""

    default_mode: ExecutionMode = ExecutionMode.DRY_RUN
    default_accent: VoiceAccent = VoiceAccent.UK
    ollama_base_url: str = Field(default="http://127.0.0.1:11434/v1")
    wake_phrase: str = Field(default="hey may")


def scrub_secrets(text: str) -> str:
    """Redact common API key and bearer token patterns from diagnostic output."""
    return _SECRET_PATTERN.sub("[REDACTED]", text)


def configured_key_status(environ: dict[str, str] | None = None) -> dict[str, bool]:
    """Return whether each supported provider key is set, never exposing values."""
    env = environ if environ is not None else os.environ
    return {name: bool(env.get(name, "").strip()) for name in KNOWN_KEY_VARS}


def load_config(project_root: Path | None = None) -> MayConfig:
    """Load configuration from an optional local .env file and environment variables."""
    root = project_root or Path.cwd()
    env_file = root / ".env"
    if env_file.is_file():
        load_dotenv(env_file, override=False)

    mode_raw = os.getenv("MAY_DEFAULT_MODE", ExecutionMode.DRY_RUN.value).strip().lower()
    accent_raw = os.getenv("MAY_DEFAULT_ACCENT", VoiceAccent.UK.value).strip().lower()
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1").strip()

    return MayConfig(
        default_mode=ExecutionMode(mode_raw),
        default_accent=VoiceAccent(accent_raw),
        ollama_base_url=ollama_url or "http://127.0.0.1:11434/v1",
    )
