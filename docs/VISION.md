# May AI — Product & Visual Vision

## Core Identity

* **Name:** May
* **Activation:** Always-listening local wake word (`"Hey May"`) with optional **Voice ID** speaker verification (ignores TV/other voices).
* **Color Palette:** Obsidian black (`#050507`) & electric/blood crimson red (`#FF1E42`, `#B80D2C`, `#5E0818`).
* **Autonomous Living Personality:**
  * May does not act like a blank command box. When opened or woken up, she reacts naturally to context (such as late-night hours, idle state, or ongoing work) with dry humor, playful teasing, and warm confidence before and while completing tasks.

## Visual Architecture

1. **Centerpiece 3D Animated Character (May):**
   * Original 3D character model (Blender + VRM -> `may.vrm`) rendered in real time inside the desktop HUD.
   * **Goth Red-and-Black Styling:** Long straight **jet-black hair** with bangs (subtle crimson rim sheen), glowing **crimson eyes** with sharp dark winged eyeliner, black lipstick, pale porcelain skin, obsidian-black gothic outfit with crimson-red corset/ribbon accents, studded leather choker, gothic drop earrings, and a **standalone 3D sculpted Hindu Om (`ॐ`) pendant** (no disc/frame).
   * Full expression & animation rig: natural blinking, mouth lip-sync driven by speech audio, eyebrow/eye mood states (idle, playful, focused, teasing, alert), breathing, cursor look-at, and hair motion.
2. **Sci-Fi HUD Framing:**
   * Rotating segmented crimson reticle rings and crosshair arcs behind May, reacting to microphone and voice output levels.
   * Smooth transition/docking to a compact corner HUD when presenting research/Bento cards or executing desktop tasks.
   * Top-right pill controls (HUD, Research, Chat, Voice, Settings) and bottom live telemetry strip (`LVL`, `PK`, waveform, `MUTE`).

## Capabilities Roadmap

* **Voice Starter Pack (Settings):** UK Velvet (mastered first), American Velvet, and Clean Indian English (`< 1 MB` presets, offline neural TTS with `[sigh]`, `[chuckle]`, `[sarcastic]`, `[whispering]`).
* **Instant OS Commands (~0.1s, zero AI call):** Time, volume, media controls, brightness, lock screen, app launching, system health, and temp cleanup.
* **UI Automation + Vision Computer Control:** Text-first Windows UI Automation lookup with screen-frame fallback (`dry-run`, `background`, `drive`, `guide`), explicit confirmation before irreversible actions, and `Esc`-twice instant kill-switch.
* **Memory, Reminders & Morning Brief:** Local preference memory (excluding secrets), reminders, weather/news briefs, and optional mobile/remote bridge.
