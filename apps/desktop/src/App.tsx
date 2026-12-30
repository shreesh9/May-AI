import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Command,
  CornerDownLeft,
  Mic,
  MicOff,
  Minimize2,
  Maximize2,
  Play,
  Sparkles,
  Square,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import { HudReticle } from "./components/HudReticle";
import { MayAvatarStage, MayMood } from "./components/MayAvatarStage";
import { QuantumNebula } from "./components/QuantumNebula";
import { SlideTabItem, SlideTabs } from "./components/SlideTabs";
import { playSfx, primeSfx } from "./lib/sfx";

const API_BASE = "http://127.0.0.1:8765";

type Accent = "uk" | "us" | "indian";
type ExecMode = "dry-run" | "background" | "drive" | "guide";
type DrawerTab = "NONE" | "CHAT" | "VOICE" | "MOOD" | "SETTINGS";
type PanelTab = Exclude<DrawerTab, "NONE">;
type ApiProvider = "auto" | "gemini" | "openrouter" | "openai" | "anthropic";

const NAV_TABS: SlideTabItem<PanelTab>[] = [
  { id: "VOICE", label: "Voice" },
  { id: "CHAT", label: "Chat" },
  { id: "MOOD", label: "Motion" },
  { id: "SETTINGS", label: "Settings" },
];

const PROVIDERS: { id: ApiProvider; label: string }[] = [
  { id: "auto", label: "Auto" },
  { id: "gemini", label: "Gemini" },
  { id: "openrouter", label: "OpenRouter" },
  { id: "openai", label: "OpenAI" },
  { id: "anthropic", label: "Anthropic" },
];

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
  has_api_key: boolean;
  api_provider: ApiProvider;
  default_accent: Accent;
  default_mode: ExecMode;
  ollama_base_url: string;
}

const MOODS: { id: MayMood; label: string; sample: string }[] = [
  {
    id: "sarcastic",
    label: "Teasing",
    sample: "[chuckle] Trying to keep up with me? Go on then.",
  },
  {
    id: "playful",
    label: "Playful",
    sample: "Mmm, alright — now you actually have my attention!",
  },
  {
    id: "focused",
    label: "Focused",
    sample: "Locked in. Give me the target and watch.",
  },
  {
    id: "surprised",
    label: "Alert",
    sample: "Wait — say that again? That caught me off guard.",
  },
  {
    id: "neutral",
    label: "Calm",
    sample: "Right here, taking it slow. What do you need?",
  },
];

const ACCENTS: { id: Accent; short: string; label: string; sample: string }[] = [
  {
    id: "uk",
    short: "UK",
    label: "UK (Default)",
    sample: "You again? [chuckle] Alright, tell me what you've broken this time.",
  },
  {
    id: "us",
    short: "US",
    label: "United States",
    sample: "Hey. I'm awake, focused, and listening. Let's get this done.",
  },
  {
    id: "indian",
    short: "IN",
    label: "Clean Indian",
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
  const [mood, setMood] = useState<MayMood>("sarcastic");
  const [docked, setDocked] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [muted, setMuted] = useState(false);
  const [energy, setEnergy] = useState(0.04);
  const [drawer, setDrawer] = useState<DrawerTab>("NONE");
  const [vrmVersion, setVrmVersion] = useState(0);
  const [impulseTick, setImpulseTick] = useState(0);

  const [backendOnline, setBackendOnline] = useState(false);
  const [health, setHealth] = useState<BackendHealth | null>(null);
  const [accent, setAccent] = useState<Accent>("uk");
  const [execMode, setExecMode] = useState<ExecMode>("dry-run");
  const [apiProvider, setApiProvider] = useState<ApiProvider>("auto");
  const [ollamaUrl, setOllamaUrl] = useState("http://127.0.0.1:11434/v1");
  const [apiKeyInput, setApiKeyInput] = useState("");
  const [settingsMsg, setSettingsMsg] = useState("");

  const [micEnabled, setMicEnabled] = useState(false);
  const [lastHeard, setLastHeard] = useState("");
  const [whisper, setWhisper] = useState("");
  const [commandInput, setCommandInput] = useState("");
  const [busyVoice, setBusyVoice] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "may",
      text: "Standing by. Click Mic or type below to talk.",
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

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setDrawer("NONE");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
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
    setEnergy(0.04);
  }, []);

  const playAudioBase64 = useCallback(
    async (b64: string, spokenText?: string, targetMood?: MayMood) => {
      if (targetMood) setMood(targetMood);
      if (spokenText) setWhisper(spokenText.replace(/\[[^\]]+\]/g, "").trim());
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
        if (ctx.state === "suspended") await ctx.resume();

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
          setEnergy(Math.min(1, rms * 3.8));
          meterRafRef.current = requestAnimationFrame(tick);
        };

        src.onended = () => {
          if (activeSourceRef.current === src) activeSourceRef.current = null;
          if (meterRafRef.current) {
            cancelAnimationFrame(meterRafRef.current);
            meterRafRef.current = 0;
          }
          setSpeaking(false);
          setEnergy(0.04);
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

  const refreshHealth = useCallback(async () => {
    try {
      const resp = await fetch(`${API_BASE}/api/health`);
      if (!resp.ok) throw new Error("not ok");
      const h = (await resp.json()) as BackendHealth;
      setBackendOnline(true);
      setHealth(h);
      setAccent(h.default_accent);
      setExecMode(h.default_mode);
      if (h.api_provider) setApiProvider(h.api_provider);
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

  useEffect(() => {
    if (!backendOnline) return;
    const id = window.setInterval(async () => {
      try {
        const resp = await fetch(`${API_BASE}/api/poll`);
        if (!resp.ok) return;
        const p = (await resp.json()) as {
          mic_enabled: boolean;
          mic_active: boolean;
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
          setEnergy(Math.max(0.03, p.mic_level));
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
        // ignore transient poll miss
      }
    }, 240);
    return () => window.clearInterval(id);
  }, [backendOnline, playAudioBase64, speaking]);

  const speakLine = useCallback(
    async (text: string, targetAccent: Accent = accent, targetMood: MayMood = mood) => {
      if (!backendOnline) {
        setWhisper("Core audio engine offline — waiting for 127.0.0.1:8765.");
        return;
      }
      setBusyVoice(true);
      try {
        const resp = await fetch(`${API_BASE}/api/speak`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, accent: targetAccent, mood: targetMood }),
        });
        if (!resp.ok) throw new Error(await resp.text());
        const data = (await resp.json()) as { audio_base64: string };
        await playAudioBase64(data.audio_base64, text, targetMood);
      } catch (err) {
        setWhisper(`Voice error: ${String(err)}`);
      } finally {
        setBusyVoice(false);
      }
    },
    [accent, backendOnline, mood, playAudioBase64]
  );

  const sendChat = useCallback(
    async (promptText: string) => {
      const clean = promptText.trim();
      if (!clean) return;
      const nowStr = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
      setMessages((prev) => [...prev, { role: "user", text: clean, ts: nowStr }]);
      setCommandInput("");
      setBusyVoice(true);
      try {
        const resp = await fetch(`${API_BASE}/api/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prompt: clean, accent, mood, speak: !muted }),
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
        const msg = `Core offline (${String(err)}).`;
        setWhisper(msg);
        setMessages((prev) => [...prev, { role: "may", text: msg, ts: nowStr }]);
      } finally {
        setBusyVoice(false);
      }
    },
    [accent, mood, muted, playAudioBase64]
  );

  const toggleMic = useCallback(async () => {
    if (!backendOnline) {
      setWhisper("Core backend offline — start may_ai.server to arm Wake Mic.");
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
        setWhisper(d.mic_enabled ? 'Listening for "Hey May"...' : "Mic paused.");
      }
    } catch (err) {
      setSettingsMsg(String(err));
    }
  }, [backendOnline, micEnabled]);

  const saveSettings = useCallback(
    async (patch?: { accent?: Accent; mode?: ExecMode; provider?: ApiProvider }) => {
      if (!backendOnline) return;
      try {
        const resp = await fetch(`${API_BASE}/api/settings`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            default_accent: patch?.accent ?? accent,
            default_mode: patch?.mode ?? execMode,
            api_provider: patch?.provider ?? apiProvider,
            ollama_base_url: ollamaUrl,
            api_key: apiKeyInput || undefined,
          }),
        });
        if (resp.ok) {
          setApiKeyInput("");
          setSettingsMsg("Saved to local .env");
          await refreshHealth();
        }
      } catch (err) {
        setSettingsMsg(String(err));
      }
    },
    [accent, apiKeyInput, apiProvider, backendOnline, execMode, ollamaUrl, refreshHealth]
  );

  const toggleDrawer = (tab: DrawerTab) => setDrawer((cur) => (cur === tab ? "NONE" : tab));

  const isAttentive = speaking || mood === "focused" || mood === "playful" || mood === "surprised";
  const accentShort = ACCENTS.find((a) => a.id === accent)?.short ?? "UK";
  const activeMoodObj = MOODS.find((m) => m.id === mood) ?? MOODS[0];
  const sampleLine = ACCENTS.find((a) => a.id === accent)?.sample ?? ACCENTS[0].sample;

  return (
    <div className="hud-shell">
      <QuantumNebula />
      <div className="hud-vignette" />

      {/* Minimal Top Bar */}
      <header className="top-bar">
        <div className="status-inline">
          <span className={`status-dot ${speaking ? "hot" : micEnabled ? "live" : ""}`} />
          <span className="brand-title">MAY</span>
          <span className="brand-sub">
            {speaking
              ? "SPEAKING"
              : isAttentive
                ? "ATTENTIVE"
                : micEnabled
                  ? "LISTENING"
                  : activeMoodObj.label.toUpperCase()}
          </span>
        </div>

        {/* 21st.dev Minimal Obsidian Dock + SlideTabs */}
        <div className="glass-dock">
          <span className="bracket tl" />
          <span className="bracket tr" />
          <span className="bracket bl" />
          <span className="bracket br" />

          <button
            className={`dock-btn ${micEnabled ? "active" : ""}`}
            onMouseEnter={() => playSfx("hover", muted)}
            onClick={() => {
              primeSfx();
              playSfx("click", muted);
              void toggleMic();
            }}
            title='Toggle "Hey May" Wake Mic'
          >
            {micEnabled ? <Mic size={14} /> : <MicOff size={14} />}
            <span>{micEnabled ? "Live" : "Mic"}</span>
          </button>

          <div className="dock-divider" />

          <SlideTabs
            tabs={NAV_TABS}
            activeId={drawer === "NONE" ? null : drawer}
            onSelect={(id) => toggleDrawer(id)}
            muted={muted}
          />

          <div className="dock-divider" />

          <button
            className={`dock-btn icon-only ${docked ? "active" : ""}`}
            onMouseEnter={() => playSfx("hover", muted)}
            onClick={() => {
              primeSfx();
              playSfx("click", muted);
              setDocked((v) => !v);
            }}
            title={docked ? "Center Stage" : "Dock Corner"}
          >
            {docked ? <Maximize2 size={14} /> : <Minimize2 size={14} />}
          </button>
        </div>
      </header>

      {/* Full Stage Avatar + Reticle */}
      <div className={`stage-container ${docked ? "docked" : ""}`}>
        <HudReticle energy={energy} speaking={speaking} listening={micEnabled} />
        <MayAvatarStage
          mood={mood}
          speaking={speaking}
          energy={energy}
          impulseTick={impulseTick}
          onPoke={() => setImpulseTick((t) => t + 1)}
          modelUrl={vrmVersion ? `/models/may.vrm?v=${vrmVersion}` : "/models/may.vrm"}
        />
      </div>

      {/* Collapsible Minimal Glass Drawer (only visible when requested) */}
      {drawer !== "NONE" && (
        <aside className="glass-sheet">
          <span className="bracket tl" />
          <span className="bracket tr" />
          <span className="bracket bl" />
          <span className="bracket br" />

          <div className="sheet-head">
            <span>{drawer}</span>
            <button className="ghost-icon" onClick={() => setDrawer("NONE")} title="Close (Esc)">
              <X size={15} />
            </button>
          </div>

          {drawer === "CHAT" && (
            <div className="sheet-body chat-body">
              <div className="chat-log">
                {messages.map((m, i) => (
                  <div key={i} className={`msg-row ${m.role}`}>
                    <span className="msg-tag">
                      {m.role === "may" ? "MAY" : "YOU"} · {m.ts}
                    </span>
                    <div className="msg-bubble">{m.text}</div>
                  </div>
                ))}
              </div>
              <div className="quick-chips">
                {["What time is it?", "Open Notepad", "How are you?"].map((q) => (
                  <button key={q} className="chip-btn" onClick={() => void sendChat(q)}>
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {drawer === "VOICE" && (
            <div className="sheet-body">
              <div className="field-label">VOICE STARTER PACK</div>
              <div className="accent-list">
                {ACCENTS.map((a) => (
                  <button
                    key={a.id}
                    className={`list-row ${accent === a.id ? "active" : ""}`}
                    onClick={() => {
                      setAccent(a.id);
                      void saveSettings({ accent: a.id });
                      void speakLine(a.sample, a.id, "playful");
                    }}
                  >
                    <span>{a.label}</span>
                    <span className="badge">{a.short}</span>
                  </button>
                ))}
              </div>

              <div className="field-label">WAKE WORD &amp; MIC</div>
              <button
                className={`list-row ${micEnabled ? "active" : ""}`}
                onClick={() => void toggleMic()}
              >
                <span>{micEnabled ? 'Listening for "Hey May"' : 'Arm "Hey May" Wake Mic'}</span>
                {micEnabled ? <Mic size={14} /> : <MicOff size={14} />}
              </button>

              <div className="meta-card">
                <div>TTS · {health?.tts_ready ? "Chatterbox ONNX Ready" : "Not Downloaded"}</div>
                <div>STT · {health?.stt_loaded ? "Whisper tiny.en Active" : "Loads on Mic Arm"}</div>
                <div>Heard · {lastHeard || "—"}</div>
              </div>
            </div>
          )}

          {drawer === "MOOD" && (
            <div className="sheet-body">
              <div className="field-label">EXPRESSION &amp; VOCAL TONE</div>
              <div className="chip-grid">
                {MOODS.map((m) => (
                  <button
                    key={m.id}
                    className={`chip-btn ${mood === m.id ? "active" : ""}`}
                    onClick={() => {
                      primeSfx();
                      playSfx("click", muted);
                      setMood(m.id);
                      setImpulseTick((t) => t + 1);
                      if (!muted) void speakLine(m.sample, accent, m.id);
                    }}
                  >
                    {m.label}
                  </button>
                ))}
              </div>

              <div className="field-label">LIVE MOTION &amp; AUDIO</div>
              <button
                className="list-row active"
                onClick={() => {
                  playSfx("click", muted);
                  setImpulseTick((t) => t + 1);
                }}
              >
                <span>Trigger Bust &amp; Hair Bounce</span>
                <Sparkles size={14} />
              </button>
              <button
                className="list-row"
                onClick={() =>
                  speaking ? stopAudio() : void speakLine(activeMoodObj.sample, accent, mood)
                }
              >
                <span>{speaking ? "Stop Speaking" : `Speak (${activeMoodObj.label} Tone)`}</span>
                {speaking ? <Square size={13} /> : <Play size={13} />}
              </button>
            </div>
          )}

          {drawer === "SETTINGS" && (
            <div className="sheet-body">
              <div className="field-label">EXECUTION SAFETY</div>
              <div className="chip-grid">
                {(["dry-run", "background", "drive", "guide"] as ExecMode[]).map((mode) => (
                  <button
                    key={mode}
                    className={`chip-btn ${execMode === mode ? "active" : ""}`}
                    onClick={() => {
                      setExecMode(mode);
                      void saveSettings({ mode });
                    }}
                  >
                    {mode}
                  </button>
                ))}
              </div>

              <div className="field-label">MODEL PROVIDER</div>
              <div className="quick-chips">
                {PROVIDERS.map((p) => (
                  <button
                    key={p.id}
                    className={`chip-btn ${apiProvider === p.id ? "active" : ""}`}
                    onClick={() => {
                      setApiProvider(p.id);
                      void saveSettings({ provider: p.id });
                    }}
                  >
                    {p.label}
                  </button>
                ))}
              </div>

              <div className="field-label">API KEY (LOCAL .ENV ONLY)</div>
              <input
                className="glass-input"
                type="password"
                value={apiKeyInput}
                onChange={(e) => setApiKeyInput(e.target.value)}
                placeholder={
                  health?.has_api_key
                    ? "Configured in .env (enter to replace...)"
                    : "Paste any API key (Gemini, OpenRouter, OpenAI, Anthropic)..."
                }
              />

              <div className="field-label">OLLAMA ENDPOINT</div>
              <input
                className="glass-input"
                value={ollamaUrl}
                onChange={(e) => setOllamaUrl(e.target.value)}
              />

              <button className="list-row active" onClick={() => void saveSettings()}>
                <span>Save Configuration</span>
                <CornerDownLeft size={14} />
              </button>

              <div className="meta-card">
                <div>Core · {backendOnline ? "Online (127.0.0.1:8765)" : "Offline"}</div>
                <div>
                  API · {health?.has_api_key ? `Configured (${apiProvider})` : "Local Fallback"}
                </div>
                {settingsMsg && <div className="msg-accent">{settingsMsg}</div>}
              </div>
            </div>
          )}
        </aside>
      )}

      {/* Minimal Centered Floating Command Capsule (21st.dev + Rose/Crimson Star Bar) */}
      <footer className="bottom-wrap">
        {whisper && <div className="whisper-line">{whisper}</div>}

        <form
          className="command-capsule"
          onSubmit={(e) => {
            e.preventDefault();
            void sendChat(commandInput);
          }}
        >
          <span className="star-pin top" />
          <span className="star-pin bottom" />

          <button
            type="button"
            className={`capsule-orb ${speaking || micEnabled ? "active" : ""}`}
            style={{ transform: `scale(${(1 + energy * 0.28).toFixed(3)})` }}
            onClick={() => void toggleMic()}
            title='Toggle "Hey May" Mic'
          >
            <Command size={14} />
          </button>

          <input
            className="capsule-input"
            value={commandInput}
            onChange={(e) => setCommandInput(e.target.value)}
            placeholder={
              micEnabled
                ? 'Listening for "Hey May"... or type a command'
                : 'Type to May or say "Hey May" after enabling Mic...'
            }
          />

          <button
            type="button"
            className="capsule-badge"
            onClick={() => toggleDrawer("VOICE")}
            title="Switch Voice Accent"
          >
            {accentShort}
          </button>

          <button
            type="button"
            className="ghost-icon"
            onClick={() =>
              speaking ? stopAudio() : void speakLine(activeMoodObj.sample, accent, mood)
            }
            disabled={busyVoice}
            title={speaking ? "Stop voice" : `Speak (${activeMoodObj.label} tone)`}
          >
            {speaking ? <Square size={14} /> : <Play size={14} />}
          </button>

          <button
            type="button"
            className={`ghost-icon ${muted ? "muted" : ""}`}
            onClick={() => {
              if (!muted) stopAudio();
              setMuted((v) => !v);
            }}
            title={muted ? "Unmute audio" : "Mute audio"}
          >
            {muted ? <VolumeX size={15} /> : <Volume2 size={15} />}
          </button>

          <button type="submit" className="capsule-send" disabled={busyVoice || !commandInput.trim()}>
            <CornerDownLeft size={14} />
          </button>
        </form>
      </footer>
    </div>
  );
};

export default App;
