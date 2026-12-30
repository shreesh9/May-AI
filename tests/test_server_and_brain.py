"""Tests for May AI's conversational brain and FastAPI local backend."""

from __future__ import annotations

from fastapi.testclient import TestClient

from may_ai.brain import generate_reply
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


def test_server_health_settings_and_offline_chat() -> None:
    client = TestClient(app)
    health = client.get("/api/health")
    assert health.status_code == 200
    payload = health.json()
    assert payload["status"] == "ok"
    assert payload["default_accent"] in {"uk", "us", "indian"}

    chat = client.post(
        "/api/chat",
        json={"prompt": "Hey May", "accent": "uk", "speak": False},
    )
    assert chat.status_code == 200
    data = chat.json()
    assert data["reply"]
    assert data["audio_base64"] == ""
