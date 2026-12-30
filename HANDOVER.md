# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 5 Complete — Fixed Live 3D Canvas, Responsive Bust/Hair Physics, Working HUD Tabs, Real Chatterbox Audio & Offline "Hey May" Wake Listener  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## What Was Fixed & Built in Step 5

1. **Fixed Missing 3D Avatar & Framing (`apps/desktop/src/components/MayAvatarStage.tsx`, `src/styles.css`):**
   * Isolated `<div class="avatar-canvas-host" ref={mountRef} />` from React's conditional `{status && ...}` banner so React 19 reconciliation never detaches the Three.js WebGL `<canvas>` when loading finishes.
   * Pulled camera back (`(0, 1.28, 1.88)` looking at `(0, 1.20, 0)`) with balanced studio lighting so May's full head/hair, Om (`ॐ`) pendant cleavage, off-shoulder crimson sweater, and mini-skirt frame cleanly inside the reticle.
2. **Cleaned 3D Outfit Mesh & Physics (`scripts/build_may_vrm.py`, `apps/desktop/public/models/may.vrm`):**
   * Removed original `J_Sec_L/R_HoodString` and `Hood` triangles from `Tops` (`Body.baked` prim 4) and masked covered lower-torso skin alpha cleanly underneath the sweater so physics bounces never poke skin through fabric.
   * Tuned VRM `SpringBone` `Bust` (`stiffiness=0.32, dragForce=0.14`) and `Hair` (`stiffiness=0.56, dragForce=0.32`), plus added `PHYSICS BOUNCE` and click-to-poke recoil impulse in `MayAvatarStage.tsx`.
3. **Real Local Voice, Wake Mic & Conversational Core (`src/may_ai/server.py`, `src/may_ai/brain.py`):**
   * **FastAPI Runtime (`127.0.0.1:8765`):** Serves `/api/health`, `/api/speak`, `/api/chat`, `/api/mic`, `/api/poll`, and `/api/settings` (auto-launched headless by `apps/desktop/src-tauri/src/lib.rs`).
   * **Live Chatterbox Voice + WebAudio Lip-Sync:** Real ONNX synthesis (`UK`, `US`, `Indian` starter pack accents) played through WebAudio `AnalyserNode`, driving mouth expressions and reticle glow from live audio RMS.
   * **Offline `"Hey May"` Mic Wake Listener:** Uses `sounddevice` 16 kHz capture + VAD + offline `faster-whisper` (`tiny.en`, `int8`, cached in `models/stt/`) to hear `"Hey May ..."` and trigger a full voice turn.
   * **Interactive HUD Drawers (`apps/desktop/src/App.tsx`):** Implemented live drawers for `CHAT`, `VOICE`, `SETTINGS`, and `RESEARCH`.

---

## Next Step (Step 6 — After User Live Test & Feedback)

1. Tune wake-word responsiveness and optional speaker-enrollment Voice ID so May only wakes to the owner's voice.
2. Connect full UI Automation + Vision screen-action loop (`background`, `drive`, `guide`, `Esc`-twice kill switch) for multi-step desktop control.
3. Add persistent local memory (`SQLite`), custom morning/evening briefs, and optional headless Windows release packaging (`PyInstaller` / NSIS installer).
