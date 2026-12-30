"""Tests for May AI's conversational brain and FastAPI local backend."""

from __future__ import annotations

from fastapi.testclient import TestClient

from may_ai.brain import _resolve_api_credentials, generate_reply
from may_ai.config import ExecutionMode, MayConfig
from may_ai.server import app


def test_instant_clock_and_dry_run_app_guard() -> None:
    cfg = MayConfig(default_mode=ExecutionMode.DRY_RUN)
    clock_reply = generate_reply("what time is it right now?", cfg)
    assert clock_reply.action_taken == "clock"
    assert ":" in clock_reply.text

    guard_reply = generate_reply("open notepad please", cfg)
    assert guard_reply.action_taken == "dry-run:Notepad"
    assert "Dry-run" in guard_reply.text


def test_universal_provider_detection(monkeypatch) -> None:
    monkeypatch.setenv("MAY_API_PROVIDER", "auto")
    monkeypatch.setenv("MAY_API_KEY", "AQ.ExampleToken1234567890123456")
    assert _resolve_api_credentials()[0] == "gemini"

    monkeypatch.setenv("MAY_API_KEY", "sk-or-v1-exampletoken1234567890")
    assert _resolve_api_credentials()[0] == "openrouter"

    monkeypatch.setenv("MAY_API_KEY", "sk-ant-exampletoken1234567890")
    assert _resolve_api_credentials()[0] == "anthropic"

    monkeypatch.setenv("MAY_API_KEY", "sk-proj-exampletoken1234567890")
    assert _resolve_api_credentials()[0] == "openai"


def test_server_health_settings_and_offline_chat(monkeypatch) -> None:
    monkeypatch.delenv("MAY_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = TestClient(app)
    health = client.get("/api/health")
    assert health.status_code == 200
    payload = health.json()
    assert payload["status"] == "ok"
    assert payload["default_accent"] in {"uk", "us", "indian"}
    assert "has_api_key" in payload

    chat = client.post(
        "/api/chat",
        json={"prompt": "Hey May", "accent": "uk", "mood": "sarcastic", "speak": False},
    )
    assert chat.status_code == 200
    data = chat.json()
    assert data["reply"]
    assert data["mood"] in {"sarcastic", "playful", "focused", "surprised", "neutral"}
    assert data["audio_base64"] == ""
