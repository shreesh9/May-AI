# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 1 Complete — Clean Repository & Isolated Folder-Local Foundation  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## What Was Completed in Step 1

1. **Git & Privacy Hygiene:**
   * Initialized Git repository on `main` with repo-local identity (`shreesh9` / `shreeshnalawade09@gmail.com`) and OpenSSL TLS verification.
   * Added strict [`.gitignore`](.gitignore) so `reference/`, `.venv/`, `.toolchain/`, `.env`, keys, model weights, audio clips, and runtime logs are never pushed.
   * Added [`.env.example`](.env.example), [`LICENSE`](LICENSE) (MIT), [`SECURITY.md`](SECURITY.md), [`CONTRIBUTING.md`](CONTRIBUTING.md), [`README.md`](README.md), and [`.github/workflows/ci.yml`](.github/workflows/ci.yml).
2. **Isolated Folder-Local Python Environment:**
   * Installed Python `3.12.13` inside `.toolchain/python` and created `.venv/` inside the `MAY AI` folder (leaving system Python `3.14.7` and all other `D:` projects completely untouched).
3. **Core Python Package Scaffold (`src/may_ai`):**
   * Implemented secret-safe config loader, secret pattern scrubber (`scrub_secrets`), provider key status checker (`configured_key_status` — names only, never values), and `may-ai doctor` CLI.
   * Verified offline tests (`pytest`) and lint (`ruff check .`) pass cleanly.

---

## Locked Architecture Decisions

* **Desktop UI Shell:** Tauri v2 (Rust + Windows WebView2) + React + TypeScript + Three.js/WebGL2 GLSL shaders (chosen for ~10–20 MB shell size, low idle RAM, and 60–120fps shader visuals).
* **Voice & Wake-Word:**
  * Wake-word: `"hey may"` via `openWakeWord` (~3 MB ONNX).
  * TTS Engine: `Kokoro-82M` INT8 ONNX (~120–140 MB total). Order of voice mastery:
    1. **UK voice first** (match reel pitch, speed, warmth, and cadence)
    2. **American accent second**
    3. **Clean, respectable Indian English accent third** (benchmark `en-IN` open-source options)
* **AI Brain Rollout:** Offline `dry-run` / scripted command mode first -> Gemini API key integration -> keep Ollama/local server support functional in Settings for users who opt in.

---

## Next Step (Awaiting User Approval)

**Step 2 — Folder-Local Tauri / Rust Toolchain & Core Engine Skeleton:**
1. Set up portable Rust + GNU/MSVC toolchain cleanly inside `.toolchain/` (zero writes to `C:` if using portable toolchain, or verify user preference for Windows linker).
2. Build the offline May AI core brain loop (`dry-run` planner, Windows screen capture + safe action executor + `Esc`-twice stop hook) and verify via offline tests before starting the 3D HUD.
