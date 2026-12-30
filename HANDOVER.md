# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 4B Complete — Goth Black-Hair 3D May Avatar + Standalone Om (`ॐ`) Pendant + 1-Click Launcher  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## What Was Completed in Step 4B

1. **Upgraded 3D May Avatar (`apps/desktop/public/models/may.vrm`):**
   * **Standalone 3D Hindu Om (`ॐ`) Pendant:** Removed the backing disc/circle; sculpted a standalone beveled metallic 3D `ॐ` charm (`scripts/build_om_pendant.py`) hanging from a silver bail loop & collarbone chain.
   * **Red & Black Goth Aesthetic (`scripts/build_may_vrm.py`):** Styled jet-black straight hair (with faint crimson rim highlights), piercing crimson eyes, sharp dark winged eyeliner, black lipstick, pale porcelain skin, studded black leather choker with O-ring, gothic crimson drop earrings, and obsidian-black goth outfit with blood-crimson ribbons.
2. **1-Click Desktop Launcher & Window Polish:**
   * Added `Start May AI.cmd` at project root (keeps WebView2 cache inside `.toolchain/webview2`, zero `C:` clutter) and centered/focused window settings in `tauri.conf.json`.
3. **Expanded Roadmap (`docs/VISION.md`):**
   * Added Voice ID (speaker-only wake), 0.1s instant OS commands, UI Automation text-first + Vision fallback, local memory/reminders/morning brief, and optional phone bridge.

---

## Next Step (Step 5 — Right After User Visual Approval)

1. Connect live `may_ai.voice` audio directly to May's mouth lip-sync & crimson reticle pulse.
2. Add `"Hey May"` local wake-word listener (`openWakeWord`) + optional Voice ID + offline STT.
3. Build May's living personality engine, instant OS commands, and safe Windows automation (`dry-run`, `background`, `drive`, `guide`, `Esc`-twice stop) + Gemini/Ollama Settings panel.
