# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 4C Complete — 3D May Visual Alignment, D-Cup Bust & Hair Physics, Bored/Attentive Modes & Live HMR Window  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## What Was Completed in Step 4C

1. **Updated 3D May Model (`apps/desktop/public/models/may.vrm` & `scripts/`):**
   * **Reference-Aligned Outfit (`scripts/build_may_vrm.py`):** Off-shoulder deep crimson knit sweater (buttonless smooth knit rib texture + curved U-scoop neckline), exposed D-cup cleavage matched cleanly to pale porcelain face skin, obsidian-black mini-skirt, jet-black layered hair, and luminous crimson eyes.
   * **Accessories (`scripts/build_om_pendant.py`):** Satin black bow choker with contoured hanging ribbon tails, standalone beveled 3D metallic Hindu Om (`ॐ`) pendant nestled in her cleavage, plus curved black lace bra strap and matte scalloped lace cup peek on the right shoulder.
   * **Physics Tuning:** Tuned VRM `SpringBone` `Bust` and `Hair` chains alongside gentle slow idle vertical breath/bounce in `MayAvatarStage.tsx` for natural bust and hair motion.
2. **Bored Idle vs. Attentive Behavior (`apps/desktop/src/components/MayAvatarStage.tsx`, `App.tsx`):**
   * Idle mode features half-lidded bored eyes, relaxed sway, and slow drift.
   * Speaking or active mood modes (`Playful`, `Focused`, `Alert`) wake her eyes wide, lock cursor attention, and drive mouth lip-sync.
3. **Live-Refreshing Desktop Window (`apps/desktop/vite.config.ts`, `src-tauri/src/main.rs`, `Start May AI.cmd`):**
   * Built `may-ai-desktop.exe` with `#![windows_subsystem = "windows"]` so no terminal or File Explorer window flashes open.
   * Added Vite HMR `may:vrm-updated` watcher so changes to React, CSS, or `may.vrm` update live inside the already-open desktop window.
4. **Workspace Cleanup:**
   * Purged finalized voice samples and old intermediate scratch renders/temp glTF blobs.

---

## Next Step (Step 5 — Right After User Visual Approval)

1. Purge final `may_front_check.png` / `may_side_check.png` once 3D May is approved.
2. Connect live `may_ai.voice` audio directly to May's mouth lip-sync & crimson reticle pulse.
3. Add `"Hey May"` local wake-word listener (`openWakeWord`) + optional Voice ID + offline STT.
4. Build May's living personality engine, instant OS commands, and safe Windows automation (`dry-run`, `background`, `drive`, `guide`, `Esc`-twice stop) + Gemini/Ollama Settings panel.
