# May AI — Session Handover

**Last Updated:** 2026-12-30  
**Current Milestone:** Step 5B Complete — 21st.dev Minimal Obsidian-Crimson HUD, Raised Bust & Neckline, Bra Strap Removed & Offline Whisper STT Fixed  
**GitHub Repository:** `https://github.com/shreesh9/May-AI` (`main`)

---

## What Was Completed in Step 5B

1. **Minimal 21st.dev Obsidian + Crimson HUD (`apps/desktop/src/App.tsx`, `src/styles.css`, `src/components/HudReticle.tsx`):**
   * Replaced bulky card clutter with a minimal top status indicator, 21st.dev frosted glass dock with `lucide-react` icons & corner reticle brackets, hairline crimson reticle with 4-point star flares, collapsible glass sheet (`Chat`, `Voice`, `Motion`, `Settings`), and centered floating command capsule with crimson star pins.
2. **3D May Proportions & Outfit Refinements (`scripts/build_may_vrm.py`, `scripts/build_om_pendant.py`, `apps/desktop/public/models/may.vrm`):**
   * Raised D-cup bust placement (`cy = 1.174`) and tasteful off-shoulder neckline dip (`y = 1.172`) with standalone 3D Hindu Om (`ॐ`) pendant positioned cleanly above the neckline.
   * Removed left bra strap & bra cup peek completely — clean shoulders and sweater top only.
3. **Offline `"Hey May"` STT Fix (`src/may_ai/server.py`, `models/stt/tiny.en/`):**
   * Fixed Windows `hf-xet` CAS download failure by staging `faster-whisper` (`tiny.en`, `int8`) locally into `models/stt/tiny.en/` via `httpx` + `certifi` (`local_files_only=True`).

---

## Next Step (Step 6 — After User Live Review)

1. Tune wake-word responsiveness and optional speaker-enrollment Voice ID so May only wakes to the owner's voice.
2. Connect full UI Automation + Vision screen-action loop (`background`, `drive`, `guide`, `Esc`-twice kill switch).
3. Add persistent local memory (`SQLite`) and custom morning/evening briefs.
