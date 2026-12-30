# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 3 Complete — Production Expressive Voice Engine & 3-Accent Starter Pack  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## Locked Product & Personality Spec (`docs/VISION.md`)

* **Theme:** Deep obsidian black & crimson-red shades (`#050507`, `#FF1E42`, `#B80D2C`).
* **3D Centerpiece Character (May):**
  * Built in Blender -> `.glb` 3D animated character with real-time facial expressions (blinking, lip-sync, mood rigs, idle breathing/hair motion).
  * Long straight crimson-red hair with bangs, sharp dark-lined eyes, dark gothic dress & choker, and a **Hindu Om (`ॐ`) pendant** on her necklace.
  * Framed inside glowing crimson sci-fi HUD reticle rings; docks into a corner HUD during tasks/reports.
* **Living Personality:** Context-aware reactive remarks (time of day, witty banter, teasing humor before/during tasks, natural human reactions without overusing `"boss"`).

---

## What Was Completed in Step 3 (Voice Engine + Starter Pack)

1. **Production Voice Engine (`src/may_ai/voice/`):**
   * `engine.py`: Offline `ChatterboxVoiceEngine` using quantized ONNX Runtime (`~366 MB` runtime download via `may-ai voice-setup`), supporting native paralinguistic cues (`[sigh]`, `[chuckle]`, `[sarcastic]`, `[whispering]`), dynamic word pacing, and studio warmth EQ.
   * `presets.py` & `assets/voice_presets/`: Pre-baked compact speaker presets (`uk.npz` `319.2 KB`, `us.npz` `331.8 KB`, `indian.npz` `327.7 KB` — `< 1 MB` total in repo).
   * `cli.py`: Added `may-ai voice-setup` and `may-ai speak "..." --accent uk|us|indian`.
2. **Verified Checks:** `ruff check .` passed and `pytest` (`9 passed in 0.29s`).

---

## Next Step (Step 4 — Folder-Local Tauri v2 Desktop Shell + Core Automation Brain)

1. Set up portable Rust + GNU toolchain cleanly inside `.toolchain/` (zero writes to `C:`).
2. Create the Tauri v2 crimson-black desktop window with the glowing sci-fi HUD reticle & 3D character showcase (`.glb` pipeline), plus `"Hey May"` wake word (`openWakeWord`) and core offline/Gemini automation engine.
