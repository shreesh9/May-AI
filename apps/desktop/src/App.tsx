import React, { useCallback, useEffect, useRef, useState } from "react";
import { HudReticle } from "./components/HudReticle";
import { MayAvatarStage, MayMood } from "./components/MayAvatarStage";

const API_BASE = "http://127.0.0.1:8765";

type Accent = "uk" | "us" | "indian";
type ExecMode = "dry-run" | "background" | "drive" | "guide";

interface ChatMessage {
  role: "user" | "may";
  text: string;
  ts: string;
}

interface BackendHealth {
  status: string;
  tts_ready: boolean;
  tts_loaded: boolean;
  stt_loaded: boolean;
  mic_enabled: boolean;
  mic_active: boolean;
  mic_error: string;
  keys: Record<string, boolean>;
  default_accent: Accent;
  default_mode: ExecMode;
  ollama_base_url: string;
}

const MOODS: { id: MayMood; label: string }[] = [
  { id: "neutral", label: "Idle" },
  { id: "playful", label: "Playful" },
  { id: "focused", label: "Focused" },
  { id: "sarcastic", label: "Teasing" },
  { id: "surprised", label: "Alert" },
];

const ACCENTS: { id: Accent; label: string; sample: string }[] = [
  {
    id: "uk",
    label: "UK (Default)",
    sample: "You again? [chuckle] Alright, tell me what you've broken this time.",
  },
  {
    id: "us",
    label: "US",
    sample: "Hey. I'm awake, focused, and listening. Let's get this done.",
  },
  {
    id: "indian",
    label: "Indian",
    sample: "Right on schedule. Tell me what you want on your screen next.",
  },
];

function decodeBase64Bytes(b64: string): ArrayBuffer {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) {
    out[i] = bin.charCodeAt(i);
  }
  return out.buffer;
}

export const App: React.FC = () => {
  const [mood, setMood] = useState<MayMood>("neutral");
  const [docked, setDocked] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [muted, setMuted] = useState(false);
  const [energy, setEnergy] = useState(0.06);
  const [micDb, setMicDb] = useState(-56.0);
  const [activeTab, setActiveTab] = useState("HUD");
  const [vrmVersion, setVrmVersion] = useState(0);
  const [impulseTick, setImpulseTick] = useState(0);

  const [backendOnline, setBackendOnline] = useState(false);
  const [health, setHealth] = useState<BackendHealth | null>(null);
  const [accent, setAccent] = useState<Accent>("uk");
  const [execMode, setExecMode] = useState<ExecMode>("dry-run");
  const [ollamaUrl, setOllamaUrl] = useState("http://127.0.0.1:11434/v1");
  const [geminiKeyInput, setGeminiKeyInput] = useState("");
  const [settingsMsg, setSettingsMsg] = useState("");

  const [micEnabled, setMicEnabled] = useState(false);
  const [lastHeard, setLastHeard] = useState("");
  const [caption, setCaption] = useState(
    'Say "Hey May" or enable Mic in VOICE / CHAT — click May to test physics.'
  );

  const [chatInput, setChatInput] = useState("");
  const [busyVoice, setBusyVoice] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "may",
      text: "Standing by. Turn on Wake Mic or say something in Chat to talk with me.",
      ts: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    },
  ]);

  const audioCtxRef = useRef<AudioContext | null>(null);
  const activeSourceRef = useRef<AudioBufferSourceNode | null>(null);
  const meterRafRef = useRef<number>(0);

  useEffect(() => {
    const hot = (import.meta as unknown as { hot?: { on: (e: string, cb: () => void) => void } })
      .hot;
    if (!hot) return;
    hot.on("may:vrm-updated", () => setVrmVersion((v) => v + 1));
  }, []);

  const stopAudio = useCallback(() => {
    if (activeSourceRef.current) {
      try {
        activeSourceRef.current.stop();
      } catch {
        // ignore stopped buffer
      }
      activeSourceRef.current = null;
    }
    if (meterRafRef.current) {
      cancelAnimationFrame(meterRafRef.current);
      meterRafRef.current = 0;
    }
    setSpeaking(false);
    setEnergy(0.05);
  }, []);

  const playAudioBase64 = useCallback(
    async (b64: string, spokenText?: string, targetMood?: MayMood) => {
      if (targetMood) setMood(targetMood);
      if (spokenText) setCaption(spokenText.replace(/\[[^\]]+\]/g, "").trim());
      setImpulseTick((t) => t + 1);

      if (muted || !b64) {
        if (!muted && !b64) setSpeaking(false);
        return;
      }

      stopAudio();
      try {
        const AudioCtx =
          window.AudioContext ||
          (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
        const ctx = audioCtxRef.current ?? new AudioCtx();
        audioCtxRef.current = ctx;
        if (ctx.state === "suspended") {
          await ctx.resume();
        }

        const buf = await ctx.decodeAudioData(decodeBase64Bytes(b64));
        const src = ctx.createBufferSource();
        src.buffer = buf;
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        src.connect(analyser);
        analyser.connect(ctx.destination);
        activeSourceRef.current = src;

        const data = new Uint8Array(analyser.frequencyBinCount);
        setSpeaking(true);

        const tick = () => {
          if (!activeSourceRef.current) return;
          analyser.getByteTimeDomainData(data);
          let sum = 0;
          for (let i = 0; i < data.length; i++) {
            const v = (data[i] - 128) / 128;
            sum += v * v;
          }
          const rms = Math.sqrt(sum / data.length);
          const lvl = Math.min(1, rms * 3.8);
          setEnergy(lvl);
          setMicDb(Number((-58 + lvl * 52).toFixed(1)));
          meterRafRef.current = requestAnimationFrame(tick);
        };

        src.onended = () => {
          if (activeSourceRef.current === src) {
            activeSourceRef.current = null;
          }
          if (meterRafRef.current) {
            cancelAnimationFrame(meterRafRef.current);
            meterRafRef.current = 0;
          }
          setSpeaking(false);
          setEnergy(0.05);
        };

        src.start(0);
        meterRafRef.current = requestAnimationFrame(tick);
      } catch (err) {
        console.error("Audio playback error:", err);
        setSpeaking(false);
      }
    },
    [muted, stopAudio]
  );

  // Sync backend health & settings
  const refreshHealth = useCallback(async () => {
    try {
      const resp = await fetch(`${API_BASE}/api/health`);
      if (!resp.ok) throw new Error("not ok");
      const h = (await resp.json()) as BackendHealth;
      setBackendOnline(true);
      setHealth(h);
      setAccent(h.default_accent);
      setExecMode(h.default_mode);
      setOllamaUrl(h.ollama_base_url);
      setMicEnabled(h.mic_enabled);
    } catch {
      setBackendOnline(false);
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
    const id = window.setInterval(() => void refreshHealth(), 5000);
    return () => window.clearInterval(id);
  }, [refreshHealth]);

  // Poll live mic level + wake word voice_turn events from local Python backend
  useEffect(() => {
    if (!backendOnline) return;
    const id = window.setInterval(async () => {
      try {
        const resp = await fetch(`${API_BASE}/api/poll`);
        if (!resp.ok) return;
        const p = (await resp.json()) as {
          mic_enabled: boolean;
          mic_active: boolean;
          mic_db: number;
          mic_level: number;
          last_transcript: string;
          mic_error: string;
          events: {
            type: string;
            heard: string;
            reply: string;
            mood: MayMood;
            audio_base64: string;
          }[];
        };
        setMicEnabled(p.mic_enabled);
        if (!speaking && p.mic_active) {
          setMicDb(p.mic_db);
          setEnergy(Math.max(0.04, p.mic_level));
        }
        if (p.last_transcript) setLastHeard(p.last_transcript);
        if (p.mic_error) setSettingsMsg(p.mic_error);
        for (const ev of p.events) {
          if (ev.type === "voice_turn") {
            const nowStr = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
            setMessages((prev) => [
              ...prev,
              { role: "user", text: ev.heard, ts: nowStr },
              { role: "may", text: ev.reply.replace(/\[[^\]]+\]/g, "").trim(), ts: nowStr },
            ]);
            await playAudioBase64(ev.audio_base64, ev.reply, ev.mood);
          }
        }
      } catch {
        // transient poll miss ignored
      }
    }, 240);
    return () => window.clearInterval(id);
  }, [backendOnline, playAudioBase64, speaking]);

  const speakLine = useCallback(
    async (text: string, targetAccent: Accent = accent, targetMood: MayMood = "playful") => {
      if (!backendOnline) {
        setCaption("Audio engine offline — start `may_ai.server` on 127.0.0.1:8765.");
        return;
      }
      setBusyVoice(true);
      setCaption("Synthesizing voice...");
      try {
        const resp = await fetch(`${API_BASE}/api/speak`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, accent: targetAccent }),
        });
        if (!resp.ok) throw new Error(await resp.text());
        const data = (await resp.json()) as { audio_base64: string };
        await playAudioBase64(data.audio_base64, text, targetMood);
      } catch (err) {
        setCaption(`Voice error: ${String(err)}`);
      } finally {
        setBusyVoice(false);
      }
    },
    [accent, backendOnline, playAudioBase64]
  );

  const sendChat = useCallback(
    async (promptText: string) => {
      const clean = promptText.trim();
      if (!clean) return;
      const nowStr = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      setMessages((prev) => [...prev, { role: "user", text: clean, ts: nowStr }]);
      setChatInput("");
      setBusyVoice(true);
      try {
        const resp = await fetch(`${API_BASE}/api/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt: clean, accent, speak: !muted }),
        });
        if (!resp.ok) throw new Error(await resp.text());
        const data = (await resp.json()) as {
          reply: string;
          mood: MayMood;
          audio_base64: string;
        };
        const displayReply = data.reply.replace(/\[[^\]]+\]/g, "").trim();
        setMessages((prev) => [...prev, { role: "may", text: displayReply, ts: nowStr }]);
        await playAudioBase64(data.audio_base64, data.reply, data.mood);
      } catch (err) {
        setMessages((prev) => [
          ...prev,
          { role: "may", text: `Backend unreachable (${String(err)}).`, ts: nowStr },
        ]);
      } finally {
        setBusyVoice(false);
      }
    },
    [accent, muted, playAudioBase64]
  );

  const toggleMic = useCallback(async () => {
    if (!backendOnline) {
      setCaption("Start local May server first to enable Wake Mic.");
      return;
    }
    const next = !micEnabled;
    try {
      const resp = await fetch(`${API_BASE}/api/mic`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: next }),
      });
      if (resp.ok) {
        const d = (await resp.json()) as { mic_enabled: boolean; mic_error: string };
        setMicEnabled(d.mic_enabled);
        if (d.mic_error) setSettingsMsg(d.mic_error);
        setCaption(
          d.mic_enabled
            ? 'Mic armed — say "Hey May" followed by anything.'
            : "Mic paused."
        );
      }
    } catch (err) {
      setSettingsMsg(String(err));
    }
  }, [backendOnline, micEnabled]);

  const saveSettings = useCallback(
    async (patch?: { accent?: Accent; mode?: ExecMode }) => {
      if (!backendOnline) return;
      try {
        const resp = await fetch(`${API_BASE}/api/settings`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            default_accent: patch?.accent ?? accent,
            default_mode: patch?.mode ?? execMode,
            ollama_base_url: ollamaUrl,
            gemini_api_key: geminiKeyInput || undefined,
          }),
        });
        if (resp.ok) {
          setGeminiKeyInput("");
          setSettingsMsg("Saved settings locally.");
          await refreshHealth();
        }
      } catch (err) {
        setSettingsMsg(String(err));
      }
    },
    [accent, backendOnline, execMode, geminiKeyInput, ollamaUrl, refreshHealth]
  );

  const isAttentive = speaking || mood === "focused" || mood === "playful" || mood === "surprised";
  const bars = Array.from({ length: 14 }, (_, i) => {
    const wave = Math.sin(i * 0.65 + energy * 12) * 0.35 + 0.65;
    return Math.max(3, Math.round(energy * 20 * wave));
  });

  const sampleLine = ACCENTS.find((a) => a.id === accent)?.sample ?? ACCENTS[0].sample;

  return (
    <div className="hud-shell">
      <div className="hud-grid" />

      <div className="top-bar">
        <div className="brand-pill">
          <span className="brand-dot" />
          <span>
            {isAttentive ? "MAY AI // ATTENTIVE" : "MAY AI // STANDBY (BORED)"} ·{" "}
            {backendOnline ? "CORE ONLINE" : "CORE OFFLINE"}
          </span>
        </div>

        <div className="pill-group">
          <button
            className={`hud-pill ${micEnabled ? "active" : ""}`}
            onClick={() => void toggleMic()}
          >
            {micEnabled ? "MIC: HEY MAY ON" : "MIC: OFF"}
          </button>
          {["HUD", "CHAT", "VOICE", "SETTINGS", "RESEARCH"].map((tab) => (
            <button
              key={tab}
              className={`hud-pill ${activeTab === tab ? "active" : ""}`}
              onClick={() => setActiveTab((cur) => (cur === tab && tab !== "HUD" ? "HUD" : tab))}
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
        <div className="mood-title">EXPRESSION &amp; PHYSICS</div>
        <div className="mood-grid">
          {MOODS.map((m) => (
            <button
              key={m.id}
              className={`hud-pill ${mood === m.id ? "active" : ""}`}
              onClick={() => {
                setMood(m.id);
                setImpulseTick((t) => t + 1);
              }}
            >
              {m.label}
            </button>
          ))}
          <button
            className={`hud-pill ${speaking || busyVoice ? "active" : ""}`}
            onClick={() => {
              if (speaking) {
                stopAudio();
              } else {
                void speakLine(sampleLine, accent, "sarcastic");
              }
            }}
          >
            {busyVoice ? "THINKING..." : speaking ? "STOP VOICE" : "TEST VOICE"}
          </button>
        </div>
        <button
          className="hud-pill full-btn"
          onClick={() => setImpulseTick((t) => t + 1)}
        >
          PHYSICS BOUNCE
        </button>
      </div>

      {activeTab !== "HUD" && (
        <div className="side-drawer">
          <div className="drawer-header">
            <span>{activeTab}</span>
            <button className="hud-pill" onClick={() => setActiveTab("HUD")}>
              CLOSE
            </button>
          </div>

          {activeTab === "CHAT" && (
            <div className="drawer-body chat-body">
              <div className="chat-log">
                {messages.map((m, i) => (
                  <div key={i} className={`chat-msg ${m.role}`}>
                    <div className="chat-meta">
                      {m.role === "may" ? "MAY" : "YOU"} · {m.ts}
                    </div>
                    <div>{m.text}</div>
                  </div>
                ))}
              </div>
              <form
                className="chat-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  void sendChat(chatInput);
                }}
              >
                <input
                  className="hud-input"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  placeholder="Talk to May (e.g. Open Notepad, What time is it?)"
                />
                <button className="hud-pill active" type="submit" disabled={busyVoice}>
                  SEND
                </button>
              </form>
            </div>
          )}

          {activeTab === "VOICE" && (
            <div className="drawer-body">
              <div className="drawer-label">STARTER ACCENT PACK</div>
              <div className="stack-col">
                {ACCENTS.map((a) => (
                  <button
                    key={a.id}
                    className={`hud-pill ${accent === a.id ? "active" : ""}`}
                    onClick={() => {
                      setAccent(a.id);
                      void saveSettings({ accent: a.id });
                      void speakLine(a.sample, a.id, "playful");
                    }}
                  >
                    {a.label}
                  </button>
                ))}
              </div>

              <div className="drawer-label">WAKE WORD &amp; MICROPHONE</div>
              <button
                className={`hud-pill ${micEnabled ? "active" : ""}`}
                onClick={() => void toggleMic()}
              >
                {micEnabled ? 'LISTENING FOR "HEY MAY"...' : 'ENABLE "HEY MAY" MIC'}
              </button>
              <div className="info-box">
                <div>TTS Model: {health?.tts_ready ? "Chatterbox ONNX Ready" : "Missing ONNX files"}</div>
                <div>Whisper STT: {health?.stt_loaded ? "Loaded (tiny.en)" : "Loads when Mic enabled"}</div>
                <div>Last Heard: {lastHeard || "—"}</div>
              </div>
            </div>
          )}

          {activeTab === "SETTINGS" && (
            <div className="drawer-body">
              <div className="drawer-label">AUTOMATION SAFETY MODE</div>
              <div className="mood-grid">
                {(["dry-run", "background", "drive", "guide"] as ExecMode[]).map((mode) => (
                  <button
                    key={mode}
                    className={`hud-pill ${execMode === mode ? "active" : ""}`}
                    onClick={() => {
                      setExecMode(mode);
                      void saveSettings({ mode });
                    }}
                  >
                    {mode}
                  </button>
                ))}
              </div>

              <div className="drawer-label">GEMINI API KEY (SAVED LOCALLY ONLY)</div>
              <input
                className="hud-input"
                type="password"
                value={geminiKeyInput}
                onChange={(e) => setGeminiKeyInput(e.target.value)}
                placeholder={health?.keys?.GEMINI_API_KEY ? "Configured (enter new key to replace)" : "Paste AIza... key"}
              />

              <div className="drawer-label">LOCAL OLLAMA URL</div>
              <input
                className="hud-input"
                value={ollamaUrl}
                onChange={(e) => setOllamaUrl(e.target.value)}
              />

              <button className="hud-pill active" onClick={() => void saveSettings()}>
                SAVE SETTINGS
              </button>
              {settingsMsg && <div className="info-box">{settingsMsg}</div>}
            </div>
          )}

          {activeTab === "RESEARCH" && (
            <div className="drawer-body">
              <div className="drawer-label">QUICK COMMANDS</div>
              <div className="stack-col">
                {["What time is it?", "Open Notepad", "Open File Explorer", "How are you?"].map(
                  (cmd) => (
                    <button
                      key={cmd}
                      className="hud-pill"
                      onClick={() => void sendChat(cmd)}
                    >
                      {cmd}
                    </button>
                  )
                )}
              </div>
              <div className="info-box">
                <div>Core API: {backendOnline ? "http://127.0.0.1:8765" : "Offline"}</div>
                <div>Gemini Key: {health?.keys?.GEMINI_API_KEY ? "Set" : "Not Set"}</div>
                <div>Execution Mode: {execMode}</div>
              </div>
            </div>
          )}
        </div>
      )}

      <div className={`stage-container ${docked ? "docked" : ""}`}>
        <HudReticle energy={energy} speaking={speaking} />
        <MayAvatarStage
          mood={mood}
          speaking={speaking}
          energy={energy}
          impulseTick={impulseTick}
          onPoke={() => setImpulseTick((t) => t + 1)}
          modelUrl={vrmVersion ? `/models/may.vrm?v=${vrmVersion}` : "/models/may.vrm"}
        />
      </div>

      <div className="bottom-bar">
        <div className="telemetry-left">
          <span>LVL {micDb.toFixed(1)} dB</span>
          <div className="vu-bars">
            {bars.map((h, i) => (
              <div key={i} className="vu-bar" style={{ height: `${h}px` }} />
            ))}
          </div>
          <button
            className={`hud-pill ${muted ? "active" : ""}`}
            onClick={() => {
              if (!muted) stopAudio();
              setMuted((v) => !v);
            }}
          >
            {muted ? "UNMUTE" : "MUTE"}
          </button>
        </div>
        <div className="speech-caption">{caption}</div>
      </div>
    </div>
  );
};
export default App;
