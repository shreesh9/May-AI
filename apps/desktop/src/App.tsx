import React, { useEffect, useState } from "react";
import { HudReticle } from "./components/HudReticle";
import { MayAvatarStage, MayMood } from "./components/MayAvatarStage";

const MOODS: { id: MayMood; label: string }[] = [
  { id: "neutral", label: "Idle" },
  { id: "playful", label: "Playful" },
  { id: "focused", label: "Focused" },
  { id: "sarcastic", label: "Teasing" },
  { id: "surprised", label: "Alert" },
];

export const App: React.FC = () => {
  const [mood, setMood] = useState<MayMood>("neutral");
  const [docked, setDocked] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [muted, setMuted] = useState(false);
  const [energy, setEnergy] = useState(0.08);
  const [activeTab, setActiveTab] = useState("HUD");
  const [vrmVersion, setVrmVersion] = useState(0);

  useEffect(() => {
    const hot = (import.meta as unknown as { hot?: { on: (e: string, cb: () => void) => void } }).hot;
    if (!hot) return;
    hot.on("may:vrm-updated", () => setVrmVersion((v) => v + 1));
  }, []);

  const isAttentive = speaking || mood === "focused" || mood === "playful" || mood === "surprised";

  useEffect(() => {
    const id = window.setInterval(() => {
      if (muted) {
        setEnergy(0.02);
        return;
      }
      setEnergy(speaking ? 0.25 + Math.random() * 0.68 : 0.04 + Math.random() * 0.10);
    }, 85);
    return () => window.clearInterval(id);
  }, [speaking, muted]);

  const db = (-60 + energy * 52).toFixed(1);
  const bars = Array.from({ length: 14 }, (_, i) => {
    const wave = Math.sin(i * 0.6 + energy * 10) * 0.35 + 0.65;
    return Math.max(3, Math.round(energy * 18 * wave));
  });

  return (
    <div className="hud-shell">
      <div className="hud-grid" />

      <div className="top-bar">
        <div className="brand-pill">
          <span className="brand-dot" />
          <span>{isAttentive ? "MAY AI // ATTENTIVE" : "MAY AI // STANDBY (BORED)"}</span>
        </div>

        <div className="pill-group">
          {["HUD", "RESEARCH", "CHAT", "VOICE", "SETTINGS"].map((tab) => (
            <button
              key={tab}
              className={`hud-pill ${activeTab === tab ? "active" : ""}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab}
            </button>
          ))}
          <button
            className={`hud-pill ${docked ? "active" : ""}`}
            onClick={() => setDocked((v) => !v)}
          >
            {docked ? "CENTER HUD" : "DOCK CORNER"}
          </button>
        </div>
      </div>

      <div className="mood-panel">
        <div className="mood-title">AVATAR EXPRESSION TEST</div>
        <div className="mood-grid">
          {MOODS.map((m) => (
            <button
              key={m.id}
              className={`hud-pill ${mood === m.id ? "active" : ""}`}
              onClick={() => setMood(m.id)}
            >
              {m.label}
            </button>
          ))}
          <button
            className={`hud-pill ${speaking ? "active" : ""}`}
            onClick={() => setSpeaking((v) => !v)}
          >
            {speaking ? "STOP TALK" : "LIP-SYNC"}
          </button>
        </div>
      </div>

      <div className={`stage-container ${docked ? "docked" : ""}`}>
        <HudReticle energy={energy} speaking={speaking} />
        <MayAvatarStage
          mood={mood}
          speaking={speaking}
          energy={energy}
          modelUrl={vrmVersion ? `/models/may.vrm?v=${vrmVersion}` : "/models/may.vrm"}
        />
      </div>

      <div className="bottom-bar">
        <div className="telemetry-left">
          <span>LVL {db} dB</span>
          <div className="vu-bars">
            {bars.map((h, i) => (
              <div key={i} className="vu-bar" style={{ height: `${h}px` }} />
            ))}
          </div>
          <button
            className={`hud-pill ${muted ? "active" : ""}`}
            onClick={() => setMuted((v) => !v)}
          >
            {muted ? "UNMUTE" : "MUTE"}
          </button>
        </div>
        <div className="speech-caption">
          {speaking
            ? "“You... it is late again, and you still expect miracles. Give me a second.”"
            : "Say “Hey May” to wake — cursor tracking & live expressions active."}
        </div>
      </div>
    </div>
  );
};
export default App;
