# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 2C — Expressive Voice Audition Ready (`Chatterbox-Turbo ONNX` + `Kokoro Dynamic`)  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## Locked Product & Personality Spec (`docs/VISION.md`)

* **Theme:** Deep obsidian black & crimson-red shades (`#050507`, `#FF1E42`, `#B80D2C`).
* **3D Centerpiece Character (May):**
  * Built in Blender -> `.glb` 3D animated character with real-time facial expressions (blinking, lip-sync, mood rigs, idle breathing/hair motion).
  * Long straight crimson-red hair with bangs, sharp dark-lined eyes, dark gothic dress & choker, and a **Hindu Om (`ॐ`) pendant** on her necklace.
  * Framed inside glowing crimson sci-fi HUD reticle rings; docks into a corner HUD during tasks/reports.
* **Living Personality:** Context-aware reactive remarks (time of day, witty banter, teasing *"boss"* humor before/during tasks, natural human reactions even without explicit prompting).

---

## What Was Completed in Step 2C (Expressive Voice Lab)

1. Verified **Kokoro-82M INT8 (`115 MB`)** with dynamic phrase-level pacing (`06A_dynamic_pacing.wav`) — clean and tiny, though lacks native human sighs/chuckles.
2. Tested **Chatterbox-Turbo ONNX (`q4f16`, MIT license)** with native paralinguistic emotion tags (`[sigh]`, `[chuckle]`, `[sarcastic]`, `[whispering]`) and dynamic word-level speed/pitch inflection.
3. Baked an original **`331.3 KB` UK Velvet speaker preset** (`may_uk_preset.npz`) so end-users only need `~366 MB` of runtime ONNX files (no `speech_encoder` download needed, well under 1 GB).
4. Built A/B audition comparison (`CB-01`, `CB-03`, `CB-04`, `CB-05`, `K-06A`) in `.scratch/voice_preview/index.html`.

---

## Next Step (Right After User Approves Voice Engine & Clip)

1. Lock the chosen UK voice engine & tuning into `src/may_ai/voice/`, then build & audition **American** and **Clean Indian English** starter pack presets.
2. Set up the folder-local portable Rust/Tauri v2 toolchain inside `.toolchain/`, build the crimson-black HUD + 3D Blender May `.glb` viewer, and connect `"Hey May"` wake word + offline/Gemini desktop control.
