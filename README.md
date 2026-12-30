# May AI

An open-source, voice-activated desktop AI companion featuring a reactive 3D HUD, expressive neural speech, and safety-gated computer control.

> **Status:** Early active build (Step 1 — Core Foundation). Follow [`HANDOVER.md`](HANDOVER.md) for current progress and architecture milestones.

## Vision

* **Wake-Word First (`"Hey May"`):** Lightweight, always-listening local wake-word detection.
* **Cinema-Grade Reactive HUD:** High-FPS 3D orbital gyroscope aesthetic with crimson-rose glow, dynamic corner docking, live audio telemetry, and Bento-grid result panels.
* **Expressive Voice Starter Pack:** Natural, low-latency neural speech with tunable pitch, speed, and three starter accents (**UK**, **American**, and **Clean Indian English**).
* **Model-Agnostic Brain:** Starts cleanly offline in safe `dry-run` mode, with pluggable support for **Gemini**, **OpenRouter**, **OpenAI**, **Anthropic**, and local **Ollama** servers.
* **Safety-First Automation:** Explicit confirmation before destructive actions, instant `Esc` twice kill-switch, and zero-leak credential handling.

## Quickstart (Local Development)

All dependencies live inside the project folder so your global Python environment stays untouched.

```powershell
# Create an isolated Python 3.12 virtual environment inside this folder
uv venv --python 3.12 .venv

# Install May AI in editable mode with dev tools
uv pip install --python .\.venv\Scripts\python.exe -e ".[dev]"

# Verify environment and key visibility (prints key names only, never values)
.\.venv\Scripts\python.exe -m may_ai.cli doctor

# Run offline test suite
.\.venv\Scripts\pytest.exe
```

Copy [`.env.example`](.env.example) to `.env` if you want to configure optional API keys locally. `.env` is gitignored and never committed.

## License

MIT — see [`LICENSE`](LICENSE).
