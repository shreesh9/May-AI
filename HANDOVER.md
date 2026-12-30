# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 2B — Option 06 UK Voice Fine-Tuning A/B Ready  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## Locked Product & Personality Spec (`docs/VISION.md`)

* **Theme:** Deep obsidian black & crimson-red shades (`#050507`, `#FF1E42`, `#B80D2C`).
* **3D Centerpiece Character (May):**
  * Built in Blender -> `.glb` 3D animated character with real-time facial expressions (blinking, lip-sync, mood rigs, idle breathing/hair motion).
  * Long straight crimson-red hair with bangs, sharp dark-lined eyes, dark gothic dress & choker, and a **Hindu Om (`ॐ`) pendant** on her necklace.
  * Framed inside glowing crimson sci-fi HUD reticle rings; docks into a corner HUD during tasks/reports.
* **Living Personality:** Context-aware reactive remarks (time of day, witty banter, teasing *"boss"* humor before/during tasks, natural greetings on launch without waiting solely for prompts).

---

## What Was Completed in Step 2B (Voice Matching)

1. Measured target acoustic profile from the reference voice (`F0 median = 190.5 Hz`, warm studio spectral centroid `~2780 Hz`).
2. Confirmed Option 06 (`bf_isabella` + `af_nicole`) matches `190.5 Hz` exact median pitch, and tuned 4 clean single-pass studio-EQ variants (`06A`–`06D`) matching `~2737–2872 Hz` warmth and removing trailing breath hiss.
3. Updated `.scratch/voice_preview/index.html` with side-by-side A/B playback against the reference clips.

---

## Next Step (Right After User Picks 06A–06D)

1. Lock the winning UK profile into `src/may_ai/voice/`, then build & audition the **American** and **Clean Indian English** starter pack voices.
2. Set up the folder-local portable Rust/Tauri v2 toolchain inside `.toolchain/`, build the crimson-black HUD + 3D Blender May `.glb` viewer, and connect `"Hey May"` wake word + offline/Gemini desktop control.
