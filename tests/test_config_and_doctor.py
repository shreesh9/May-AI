"""Offline unit tests for May AI configuration, scrubbing, and diagnostics."""

from __future__ import annotations

from pathlib import Path

from may_ai.cli import main
from may_ai.config import (
    ExecutionMode,
    VoiceAccent,
    configured_key_status,
    load_config,
    scrub_secrets,
)
from may_ai.doctor import format_doctor_report, run_doctor


def test_default_config_without_env(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("MAY_DEFAULT_MODE", raising=False)
    monkeypatch.delenv("MAY_DEFAULT_ACCENT", raising=False)
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)

    cfg = load_config(project_root=tmp_path)
    assert cfg.default_mode == ExecutionMode.DRY_RUN
    assert cfg.default_accent == VoiceAccent.UK
    assert cfg.wake_phrase == "hey may"


def test_configured_key_status_never_exposes_values() -> None:
    fake_secret = "AIzaFakeSecretValue1234567890123456"
    status = configured_key_status({"GEMINI_API_KEY": fake_secret, "OPENAI_API_KEY": "  "})
    assert status["GEMINI_API_KEY"] is True
    assert status["OPENAI_API_KEY"] is False
    assert fake_secret not in repr(status)


def test_scrub_secrets_redacts_tokens() -> None:
    sample = (
        "Error with AIzaFakeKey98765432109876543210, "
        "AQ.FakeToken1234567890abcdefghijklmnop, "
        "and sk-testsecret1234567890"
    )
    scrubbed = scrub_secrets(sample)
    assert "AIzaFakeKey" not in scrubbed
    assert "AQ.FakeToken" not in scrubbed
    assert "sk-testsecret" not in scrubbed
    assert scrubbed.count("[REDACTED]") == 3


def test_doctor_report_and_cli_hide_secret_values(capsys, monkeypatch, tmp_path: Path) -> None:
    secret_val = "sk-shouldNeverAppearInOutput999999"
    monkeypatch.setenv("OPENAI_API_KEY", secret_val)

    report = run_doctor(project_root=tmp_path)
    rendered = format_doctor_report(report)
    assert "OPENAI_API_KEY: configured" in rendered
    assert secret_val not in rendered

    exit_code = main(["doctor"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "May AI v" in captured.out
    assert secret_val not in captured.out
