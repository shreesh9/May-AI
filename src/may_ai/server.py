"""Local HTTP & audio runtime server for May AI (TTS voice, mic wake listener, STT & brain)."""

from __future__ import annotations

import base64
import io
import os
import queue
import re
import threading
import time
from collections import OrderedDict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import certifi
import numpy as np
import soundfile as sf
from dotenv import set_key
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("HF_HOME", str(ROOT / "models" / "stt" / "hf_cache"))
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())

from .brain import generate_reply  # noqa: E402
from .config import ExecutionMode, MayConfig, VoiceAccent, configured_key_status, load_config  # noqa: E402
from .voice.engine import ChatterboxVoiceEngine  # noqa: E402

_WAKE_RE = re.compile(r"\b(?:hey|hay|hi|okay|ok|a)?\s*(?:may|mae|mai|mei)\b", re.IGNORECASE)

_voice_engine = ChatterboxVoiceEngine()
_voice_lock = threading.Lock()
_stt_model = None
_stt_lock = threading.Lock()
_event_queue: deque[dict[str, Any]] = deque(maxlen=40)
_events_lock = threading.Lock()


def _ensure_tiny_en_files() -> Path:
    import httpx

    stt_dir = ROOT / "models" / "stt" / "tiny.en"
    stt_dir.mkdir(parents=True, exist_ok=True)
    files = (
        "config.json",
        "model.bin",
        "tokenizer.json",
        "vocabulary.txt",
    )
    missing = [f for f in files if not (stt_dir / f).is_file() or (stt_dir / f).stat().st_size < 10]
    if missing:
        base = "https://huggingface.co/Systran/faster-whisper-tiny.en/resolve/main"
        with httpx.Client(follow_redirects=True, timeout=60.0) as client:
            for name in missing:
                resp = client.get(f"{base}/{name}")
                resp.raise_for_status()
                (stt_dir / name).write_bytes(resp.content)
    return stt_dir


def _get_stt():
    global _stt_model
    if _stt_model is not None:
        return _stt_model
    with _stt_lock:
        if _stt_model is None:
            from faster_whisper import WhisperModel

            stt_dir = _ensure_tiny_en_files()
            _stt_model = WhisperModel(
                str(stt_dir),
                device="cpu",
                compute_type="int8",
                local_files_only=True,
            )
    return _stt_model


_MOOD_VOICE_PROFILES: dict[str, dict[str, Any]] = {
    "sarcastic": {
        "pitch_shift": 0.962,
        "temperature": 0.78,
        "top_p": 0.92,
        "low_boost_db": 2.4,
        "high_cut_db": 1.2,
        "seed": 42,
    },
    "playful": {
        "pitch_shift": 1.042,
        "temperature": 0.91,
        "top_p": 0.95,
        "low_boost_db": 0.4,
        "high_cut_db": 0.0,
        "seed": 77,
    },
    "focused": {
        "pitch_shift": 0.985,
        "temperature": 0.62,
        "top_p": 0.84,
        "low_boost_db": 1.1,
        "high_cut_db": 0.5,
        "seed": 19,
    },
    "surprised": {
        "pitch_shift": 1.055,
        "temperature": 0.92,
        "top_p": 0.95,
        "low_boost_db": 0.0,
        "high_cut_db": 0.0,
        "seed": 91,
    },
    "neutral": {
        "pitch_shift": 0.992,
        "temperature": 0.72,
        "top_p": 0.90,
        "low_boost_db": 1.4,
        "high_cut_db": 0.8,
        "seed": 11,
    },
}
_audio_cache: OrderedDict[tuple[str, str, str], bytes] = OrderedDict()
_AUDIO_CACHE_MAX = 32


def _synth_wav_bytes(text: str, accent: VoiceAccent, mood: str = "sarcastic") -> bytes:
    mood_key = mood if mood in _MOOD_VOICE_PROFILES else "sarcastic"
    cache_key = (text.strip(), accent.value, mood_key)
    with _voice_lock:
        if cache_key in _audio_cache:
            _audio_cache.move_to_end(cache_key)
            return _audio_cache[cache_key]

        profile = _MOOD_VOICE_PROFILES[mood_key]
        res = _voice_engine.synthesize(
            text,
            accent=accent,
            pitch_shift=profile["pitch_shift"],
            temperature_override=profile["temperature"],
            top_p_override=profile["top_p"],
            low_boost_override=profile["low_boost_db"],
            high_cut_override=profile["high_cut_db"],
            max_tokens=240,
            seed=profile["seed"],
        )
        buf = io.BytesIO()
        sf.write(buf, res.samples, res.sample_rate, format="WAV", subtype="PCM_16")
        wav_bytes = buf.getvalue()
        _audio_cache[cache_key] = wav_bytes
        if len(_audio_cache) > _AUDIO_CACHE_MAX:
            _audio_cache.popitem(last=False)
        return wav_bytes


def _push_event(payload: dict[str, Any]) -> None:
    with _events_lock:
        _event_queue.append(payload)


class MicWakeListener:
    """Continuous 16 kHz microphone VAD + offline Whisper 'Hey May' wake listener."""

    def __init__(self) -> None:
        self.enabled = False
        self.listening_active = False
        self.last_db = -60.0
        self.last_level = 0.0
        self.last_transcript = ""
        self.last_error = ""
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            self.enabled = True
            return
        self._stop.clear()
        self.enabled = True
        self.last_error = ""
        self._thread = threading.Thread(target=self._run, name="may-mic-wake", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.enabled = False
        self.listening_active = False
        self._stop.set()

    def _run(self) -> None:
        try:
            import sounddevice as sd
        except Exception as exc:  # pragma: no cover
            self.last_error = str(exc)
            self.enabled = False
            return

        sr = 16000
        block = 1600  # 100 ms blocks
        audio_q: queue.Queue[np.ndarray] = queue.Queue(maxsize=40)

        def callback(indata: np.ndarray, frames: int, time_info: Any, status: Any) -> None:
            del frames, time_info, status
            if self.enabled and not audio_q.full():
                audio_q.put_nowait(indata[:, 0].copy())

        try:
            with sd.InputStream(
                samplerate=sr, channels=1, blocksize=block, dtype="float32", callback=callback
            ):
                self.listening_active = True
                ring: list[np.ndarray] = []
                in_speech = False
                silent_blocks = 0
                followup_until = 0.0

                while not self._stop.is_set():
                    try:
                        chunk = audio_q.get(timeout=0.25)
                    except queue.Empty:
                        continue

                    rms = float(np.sqrt(np.mean(chunk * chunk)) + 1e-9)
                    db = max(-60.0, min(0.0, 20.0 * float(np.log10(rms))))
                    self.last_db = round(db, 1)
                    self.last_level = round(max(0.0, min(1.0, (db + 55.0) / 48.0)), 3)

                    if rms > 0.016:
                        if not in_speech:
                            in_speech = True
                            ring = []
                        ring.append(chunk)
                        silent_blocks = 0
                        if len(ring) >= 55:  # cap single utterance at ~5.5s
                            self._handle_utterance(np.concatenate(ring), sr, followup_until)
                            in_speech = False
                            ring = []
                    elif in_speech:
                        ring.append(chunk)
                        silent_blocks += 1
                        if silent_blocks >= 7:  # 0.7s trailing pause -> transcribe
                            utt = np.concatenate(ring)
                            in_speech = False
                            ring = []
                            if len(utt) >= int(sr * 0.35):
                                triggered = self._handle_utterance(utt, sr, followup_until)
                                if triggered:
                                    followup_until = time.monotonic() + 18.0
        except Exception as exc:
            self.last_error = f"Microphone unavailable: {exc}"
        finally:
            self.listening_active = False
            self.enabled = False

    def _handle_utterance(self, pcm: np.ndarray, sr: int, followup_until: float) -> bool:
        del sr
        try:
            stt = _get_stt()
            segments, _ = stt.transcribe(pcm, language="en", beam_size=1, vad_filter=True)
            text = " ".join(s.text.strip() for s in segments).strip()
            if not text:
                return False
            self.last_transcript = text
            now = time.monotonic()
            has_wake = bool(_WAKE_RE.search(text))
            if not has_wake and now > followup_until:
                return False

            cfg = load_config(ROOT)
            clean_prompt = _WAKE_RE.sub("", text, count=1).strip(" ,.!?") or "Hey May"
            reply = generate_reply(clean_prompt, cfg, mood="sarcastic")
            wav_bytes = _synth_wav_bytes(reply.text, cfg.default_accent, mood=reply.mood)
            _push_event(
                {
                    "type": "voice_turn",
                    "heard": text,
                    "prompt": clean_prompt,
                    "reply": reply.text,
                    "mood": reply.mood,
                    "action": reply.action_taken,
                    "audio_base64": base64.b64encode(wav_bytes).decode("ascii"),
                }
            )
            return True
        except Exception as exc:
            self.last_error = str(exc)
            return False


_mic = MicWakeListener()


def _warmup_models() -> None:
    try:
        if not _voice_engine.missing_runtime_files():
            _voice_engine.load()
            cfg = load_config(ROOT)
            _synth_wav_bytes(
                "Mmm? Careful — say the word and I might actually listen.",
                cfg.default_accent,
                mood="sarcastic",
            )
    except Exception:
        pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    threading.Thread(target=_warmup_models, name="may-voice-warmup", daemon=True).start()
    yield
    _mic.stop()


app = FastAPI(title="May AI Core", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:1420",
        "http://localhost:1420",
        "http://tauri.localhost",
        "tauri://localhost",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SpeakRequest(BaseModel):
    text: str
    accent: VoiceAccent | None = None
    mood: str = "sarcastic"


class ChatRequest(BaseModel):
    prompt: str
    accent: VoiceAccent | None = None
    mood: str = "sarcastic"
    speak: bool = True


class SettingsUpdate(BaseModel):
    default_accent: VoiceAccent | None = None
    default_mode: ExecutionMode | None = None
    ollama_base_url: str | None = None
    api_key: str | None = None
    api_provider: str | None = None
    gemini_api_key: str | None = None


class MicToggleRequest(BaseModel):
    enabled: bool


@app.get("/api/health")
def health() -> dict[str, Any]:
    cfg: MayConfig = load_config(ROOT)
    missing_tts = _voice_engine.missing_runtime_files()
    keys = configured_key_status()
    return {
        "status": "ok",
        "tts_ready": len(missing_tts) == 0,
        "tts_loaded": _voice_engine._loaded,
        "missing_tts_files": missing_tts,
        "stt_loaded": _stt_model is not None,
        "mic_enabled": _mic.enabled,
        "mic_active": _mic.listening_active,
        "mic_error": _mic.last_error,
        "keys": keys,
        "has_api_key": any(keys.values()),
        "api_provider": os.getenv("MAY_API_PROVIDER", "auto"),
        "default_accent": cfg.default_accent.value,
        "default_mode": cfg.default_mode.value,
        "ollama_base_url": cfg.ollama_base_url,
    }


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    cfg = load_config(ROOT)
    keys = configured_key_status()
    return {
        "default_accent": cfg.default_accent.value,
        "default_mode": cfg.default_mode.value,
        "ollama_base_url": cfg.ollama_base_url,
        "keys": keys,
        "has_api_key": any(keys.values()),
        "api_provider": os.getenv("MAY_API_PROVIDER", "auto"),
    }


@app.post("/api/settings")
def update_settings(req: SettingsUpdate) -> dict[str, Any]:
    env_path = ROOT / ".env"
    if not env_path.exists():
        env_path.write_text("", encoding="utf-8")

    if req.default_accent is not None:
        os.environ["MAY_DEFAULT_ACCENT"] = req.default_accent.value
        set_key(str(env_path), "MAY_DEFAULT_ACCENT", req.default_accent.value)
    if req.default_mode is not None:
        os.environ["MAY_DEFAULT_MODE"] = req.default_mode.value
        set_key(str(env_path), "MAY_DEFAULT_MODE", req.default_mode.value)
    if req.ollama_base_url is not None and req.ollama_base_url.strip():
        clean_url = req.ollama_base_url.strip()
        os.environ["OLLAMA_BASE_URL"] = clean_url
        set_key(str(env_path), "OLLAMA_BASE_URL", clean_url)
    if req.api_provider is not None and req.api_provider.strip():
        clean_provider = req.api_provider.strip().lower()
        os.environ["MAY_API_PROVIDER"] = clean_provider
        set_key(str(env_path), "MAY_API_PROVIDER", clean_provider)

    raw_key = req.api_key if (req.api_key and req.api_key.strip()) else req.gemini_api_key
    if raw_key is not None and raw_key.strip():
        clean_key = raw_key.strip()
        os.environ["MAY_API_KEY"] = clean_key
        set_key(str(env_path), "MAY_API_KEY", clean_key)

    return get_settings()


@app.post("/api/speak")
def speak(req: SpeakRequest) -> dict[str, Any]:
    cfg = load_config(ROOT)
    accent = req.accent or cfg.default_accent
    if _voice_engine.missing_runtime_files():
        raise HTTPException(status_code=503, detail="Offline voice model files not downloaded.")
    wav = _synth_wav_bytes(req.text, accent, mood=req.mood)
    return {
        "accent": accent.value,
        "mood": req.mood,
        "audio_base64": base64.b64encode(wav).decode("ascii"),
    }


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict[str, Any]:
    cfg = load_config(ROOT)
    accent = req.accent or cfg.default_accent
    reply = generate_reply(req.prompt, cfg, mood=req.mood)
    audio_b64 = ""
    if req.speak and not _voice_engine.missing_runtime_files():
        wav = _synth_wav_bytes(reply.text, accent, mood=reply.mood)
        audio_b64 = base64.b64encode(wav).decode("ascii")
    return {
        "reply": reply.text,
        "mood": reply.mood,
        "provider": reply.provider,
        "action": reply.action_taken,
        "accent": accent.value,
        "audio_base64": audio_b64,
    }


@app.post("/api/mic")
def toggle_mic(req: MicToggleRequest) -> dict[str, Any]:
    if req.enabled:
        _mic.start()
        # Preload Whisper STT in background when mic turns on
        threading.Thread(target=_get_stt, name="may-stt-warmup", daemon=True).start()
    else:
        _mic.stop()
    return {
        "mic_enabled": _mic.enabled,
        "mic_active": _mic.listening_active,
        "mic_error": _mic.last_error,
    }


@app.get("/api/poll")
def poll_events() -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    with _events_lock:
        while _event_queue:
            events.append(_event_queue.popleft())
    return {
        "mic_enabled": _mic.enabled,
        "mic_active": _mic.listening_active,
        "mic_db": _mic.last_db,
        "mic_level": _mic.last_level,
        "last_transcript": _mic.last_transcript,
        "mic_error": _mic.last_error,
        "events": events,
    }


def main() -> None:
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="warning")


if __name__ == "__main__":
    main()
