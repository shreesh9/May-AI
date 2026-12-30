type SfxKind = "hover" | "click";

let ctx: AudioContext | null = null;

function audioContext(): AudioContext | null {
  if (typeof window === "undefined") return null;
  if (!ctx) {
    const Ctor =
      window.AudioContext ??
      (window as unknown as { webkitAudioContext?: typeof AudioContext })
        .webkitAudioContext;
    if (!Ctor) return null;
    ctx = new Ctor();
  }
  if (ctx.state === "suspended") void ctx.resume();
  return ctx;
}

/** Must be called from a user gesture before any sound can play. */
export function primeSfx() {
  audioContext();
}

const PRESETS: Record<
  SfxKind,
  { from: number; to: number; dur: number; vol: number; type: OscillatorType }
> = {
  hover: { from: 1320, to: 990, dur: 0.055, vol: 0.018, type: "sine" },
  click: { from: 460, to: 190, dur: 0.095, vol: 0.036, type: "triangle" },
};

/** Tiny, low-volume interface ticks (zero audio files needed). */
export function playSfx(kind: SfxKind, muted = false) {
  if (muted) return;
  const context = audioContext();
  if (!context) return;

  const preset = PRESETS[kind];
  const now = context.currentTime;
  const osc = context.createOscillator();
  const gain = context.createGain();

  osc.type = preset.type;
  osc.frequency.setValueAtTime(preset.from, now);
  osc.frequency.exponentialRampToValueAtTime(preset.to, now + preset.dur);

  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(preset.vol, now + 0.008);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + preset.dur);

  osc.connect(gain).connect(context.destination);
  osc.start(now);
  osc.stop(now + preset.dur + 0.02);
}
