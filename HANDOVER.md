# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 4 Complete — Tauri v2 Red-Black HUD + 3D May VRM Avatar with Om (`ॐ`) Pendant  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## What Was Completed in Step 4

1. **Folder-Local Portable Toolchain (`.toolchain/`):**
   * Set up portable `Rust 1.101.0` (`x86_64-pc-windows-gnu`), WinLibs `GCC 16.2.0`, SHA-256 verified vendored Tauri v2 crates, and `Blender 5.1.2` completely inside `.toolchain/` (zero writes to `C:`).
2. **Tauri v2 Red-and-Black Desktop HUD (`apps/desktop/`):**
   * Built native Windows Tauri v2 shell (`may-ai-desktop.exe`) + React + TypeScript + Three.js (`@pixiv/three-vrm`).
   * Implemented rotating crimson sci-fi reticle rings (`HudReticle.tsx`), top HUD pill navigation, live audio telemetry/dB VU meter bar, corner-docking transition, and live avatar expression & lip-sync controls (`MayAvatarStage.tsx`).
3. **3D Animated May Character (`apps/desktop/public/models/may.vrm`):**
   * Built [`scripts/build_om_pendant.py`](scripts/build_om_pendant.py) (Blender 5.1.2) to sculpt a fitted gothic black choker, silver O-ring clasp, collarbone chain, and raised 3D Hindu **Om (`ॐ`)** onyx-and-silver medallion.
   * Built [`scripts/build_may_vrm.py`](scripts/build_may_vrm.py) to style long straight crimson hair, crimson eyes, dark winged eyeliner, black lipstick, porcelain gothic skin, obsidian-black top with crimson ribbons, and full facial expression blendshapes (`Blink`, `A/I/U/E/O` lip-sync, `Happy`, `Angry`, `Relaxed`, `Surprised`).
4. **Verified:** `npm run build` (`vite` + `tsc`), `cargo build --offline` (`may-ai-desktop.exe`), `ruff check .`, `pytest`, and Blender visual renders.

---

## Next Step (Step 5 — Right After User Approves 3D May HUD)

1. Connect the live `may_ai.voice` audio stream directly to the desktop HUD so May's mouth lip-syncs and the crimson reticle pulses to her actual spoken UK/US/Indian voice in real time.
2. Add `"Hey May"` always-listening local wake word (`openWakeWord`) + microphone dB meter + local STT.
3. Implement May's **autonomous living personality engine** + safe Windows computer-use execution (`dry-run`, `background`, `drive`, `guide`, `Esc` twice kill switch) and Gemini / Ollama Settings panel.
