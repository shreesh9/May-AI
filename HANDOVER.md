# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 2A — UK Voice Audition Ready (Awaiting User Selection)  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## Locked Product & Visual Spec (`docs/VISION.md`)

* **Theme:** Deep obsidian black & crimson-red shades (`#050507`, `#FF1E42`, `#B80D2C`).
* **3D Centerpiece Character (May):**
  * Built in Blender -> `.glb` 3D animated character with real-time facial expressions (blinking, lip-sync, mood rigs, idle breathing/hair motion).
  * Long straight crimson-red hair with bangs, sharp dark-lined eyes, dark gothic dress & choker, and a **Hindu Om (`ॐ`) pendant** on her necklace.
  * Framed inside glowing crimson sci-fi HUD reticle rings; docks into a corner HUD during tasks/reports.

---

## What Was Completed in Step 2A (Voice Lab)

1. Installed `kokoro-onnx`, `soundfile`, and `misaki[en]` inside folder-local `.venv/` only.
2. Downloaded `kokoro-v1.0.int8.onnx` (`88.1 MB`) and `voices-v1.0.bin` (`26.9 MB`) into gitignored `models/tts/` (`115 MB` total).
3. Generated 8 UK English voice auditions in gitignored `.scratch/voice_preview/` (`01`–`08`) with an interactive red-and-black HTML audition player (`index.html`), testing pure UK presets, whisper-blended velvet tones, and subtle `-0.7` to `-0.9` semitone pitch/warmth tuning.

---

## Next Step (Right After User Approves Voice)

1. Lock the selected UK preset (speed + pitch + blend weights) into `src/may_ai/voice/`, then build the **US** and **Clean Indian English** starter pack presets in Settings.
2. Set up the folder-local portable Rust/Tauri v2 toolchain inside `.toolchain/` (zero writes to `C:`), build the crimson-black HUD shell + 3D Blender May `.glb` viewer, and connect `"Hey May"` wake word + Freefall-grade offline/Gemini computer control.
