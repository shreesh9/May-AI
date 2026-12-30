"""Environment and setup diagnostics for May AI."""

from __future__ import annotations

import platform
import sys
from dataclasses import dataclass
from pathlib import Path

from . import __version__
from .config import configured_key_status, load_config


@dataclass(frozen=True)
class DoctorReport:
    """Structured local readiness report without any sensitive values."""

    app_version: str
    python_version: str
    python_executable: str
    platform_name: str
    in_local_venv: bool
    default_mode: str
    default_accent: str
    ollama_base_url: str
    provider_keys: dict[str, bool]


def run_doctor(project_root: Path | None = None) -> DoctorReport:
    """Collect safe runtime diagnostics for the current folder."""
    cfg = load_config(project_root=project_root)
    return DoctorReport(
        app_version=__version__,
        python_version=platform.python_version(),
        python_executable=sys.executable,
        platform_name=f"{platform.system()} {platform.release()}",
        in_local_venv=(sys.prefix != sys.base_prefix),
        default_mode=cfg.default_mode.value,
        default_accent=cfg.default_accent.value,
        ollama_base_url=cfg.ollama_base_url,
        provider_keys=configured_key_status(),
    )


def format_doctor_report(report: DoctorReport) -> str:
    """Format diagnostics cleanly for CLI output."""
    lines = [
        f"May AI v{report.app_version}",
        f"Platform      : {report.platform_name}",
        f"Python        : {report.python_version} (venv={report.in_local_venv})",
        f"Default Mode  : {report.default_mode}",
        f"Voice Accent  : {report.default_accent}",
        f"Ollama URL    : {report.ollama_base_url}",
        "Provider Keys :",
    ]
    for name, present in report.provider_keys.items():
        status = "configured" if present else "not set"
        lines.append(f"  - {name}: {status}")
    return "\n".join(lines)
