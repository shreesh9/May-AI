"""Offline ONNX expressive speech synthesis engine for May AI."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..config import VoiceAccent
from .presets import AccentProfile, default_presets_dir, get_accent_profile, load_speaker_preset

SAMPLE_RATE = 24000
START_SPEECH_TOKEN = 6561
STOP_SPEECH_TOKEN = 6562
SILENCE_TOKEN = 4299
NUM_KV_HEADS = 16
HEAD_DIM = 64

RUNTIME_MODEL_FILES: tuple[str, ...] = (
    "tokenizer.json",
    "onnx/embed_tokens_q4f16.onnx",
    "onnx/embed_tokens_q4f16.onnx_data",
    "onnx/language_model_q4f16.onnx",
    "onnx/language_model_q4f16.onnx_data",
    "onnx/conditional_decoder_q4f16.onnx",
    "onnx/conditional_decoder_q4f16.onnx_data",
)


@dataclass(frozen=True)
class SynthesisResult:
    """Generated waveform and audio metadata."""

    samples: np.ndarray
    sample_rate: int
    accent: VoiceAccent

    @property
    def duration_seconds(self) -> float:
        return float(len(self.samples)) / float(self.sample_rate)


def apply_studio_warmth(
    samples: np.ndarray,
    sr: int,
    low_boost_db: float = 2.2,
    high_cut_db: float = -2.2,
    pitch_factor: float = 1.0,
) -> np.ndarray:
    """Apply subtle warm studio EQ, gentle pitch shift, and peak normalization."""
    x = np.asarray(samples, dtype=np.float64)
    if x.size == 0:
        return np.zeros(0, dtype=np.float32)

    if abs(pitch_factor - 1.0) > 1e-4:
        n_out = max(1, int(len(x) / pitch_factor))
        x = np.interp(
            np.linspace(0.0, 1.0, n_out, endpoint=False),
            np.linspace(0.0, 1.0, len(x), endpoint=False),
            x,
        )

    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    low_gain = 10.0 ** ((low_boost_db / 20.0) * (1.0 / (1.0 + (freqs / 240.0) ** 2)))
    high_gain = 10.0 ** (
        (high_cut_db / 20.0) * (1.0 / (1.0 + (2600.0 / np.maximum(freqs, 1.0)) ** 2))
    )
    y = np.fft.irfft(spec * low_gain * high_gain, n=len(x))
    y = np.tanh(y * 1.10) / np.tanh(1.10)
    peak = float(np.max(np.abs(y))) or 1.0
    return ((y / peak) * 0.90).astype(np.float32)


def apply_repetition_penalty(
    generated_ids: np.ndarray,
    scores: np.ndarray,
    penalty: float = 1.2,
) -> np.ndarray:
    """Penalize already-emitted speech tokens to prevent loops."""
    out = scores.copy()
    for tok in np.unique(generated_ids):
        if out[0, tok] < 0:
            out[0, tok] *= penalty
        else:
            out[0, tok] /= penalty
    return out


def sample_top_p(
    logits: np.ndarray,
    temperature: float = 0.70,
    top_p: float = 0.90,
    rng: np.random.Generator | None = None,
) -> int:
    """Sample next token using nucleus (top-p) filtering."""
    if temperature <= 0.0:
        return int(np.argmax(logits[0]))

    scaled = logits[0] / temperature
    scaled = scaled - np.max(scaled)
    probs = np.exp(scaled)
    probs /= np.sum(probs)

    order = np.argsort(probs)[::-1]
    cumulative = np.cumsum(probs[order])
    cutoff = int(np.searchsorted(cumulative, top_p)) + 1
    top_idx = order[:cutoff]
    top_probs = probs[top_idx]
    top_probs /= np.sum(top_probs)

    generator = rng or np.random.default_rng()
    return int(generator.choice(top_idx, p=top_probs))


class ChatterboxVoiceEngine:
    """Offline expressive TTS engine supporting May AI's 3 starter accents."""

    def __init__(
        self,
        model_dir: Path | None = None,
        presets_dir: Path | None = None,
    ) -> None:
        root = Path(__file__).resolve().parents[3]
        self.model_dir = model_dir or (root / "models" / "tts" / "chatterbox-turbo")
        self.presets_dir = presets_dir or default_presets_dir(root)
        self._loaded = False
        self._embed_tok = None
        self._lm = None
        self._cond_dec = None
        self._tokenizer = None
        self._presets: dict[VoiceAccent, dict[str, np.ndarray]] = {}

    def missing_runtime_files(self) -> list[str]:
        """Return any missing runtime ONNX/tokenizer files."""
        return [rel for rel in RUNTIME_MODEL_FILES if not (self.model_dir / rel).is_file()]

    def load(self) -> None:
        """Lazily initialize ONNX Runtime sessions and tokenizer."""
        if self._loaded:
            return

        missing = self.missing_runtime_files()
        if missing:
            raise FileNotFoundError(
                f"Missing voice model files in {self.model_dir}: {', '.join(missing)}"
            )

        import os

        import onnxruntime as ort
        from tokenizers import Tokenizer

        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.intra_op_num_threads = min(6, os.cpu_count() or 4)
        opts.inter_op_num_threads = 1

        self._embed_tok = ort.InferenceSession(
            str(self.model_dir / "onnx/embed_tokens_q4f16.onnx"),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self._lm = ort.InferenceSession(
            str(self.model_dir / "onnx/language_model_q4f16.onnx"),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self._cond_dec = ort.InferenceSession(
            str(self.model_dir / "onnx/conditional_decoder_q4f16.onnx"),
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self._tokenizer = Tokenizer.from_file(str(self.model_dir / "tokenizer.json"))
        self._loaded = True

    def _get_preset(self, profile: AccentProfile) -> dict[str, np.ndarray]:
        if profile.accent not in self._presets:
            self._presets[profile.accent] = load_speaker_preset(
                self.presets_dir / profile.preset_filename
            )
        return self._presets[profile.accent]

    def synthesize(
        self,
        text: str,
        accent: VoiceAccent | str = VoiceAccent.UK,
        *,
        pitch_shift: float = 1.0,
        temperature_override: float | None = None,
        top_p_override: float | None = None,
        low_boost_override: float | None = None,
        high_cut_override: float | None = None,
        max_tokens: int = 260,
        seed: int | None = None,
    ) -> SynthesisResult:
        """Synthesize expressive speech for the requested accent and mood modulation."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Cannot synthesize empty text.")

        self.load()
        assert self._embed_tok is not None
        assert self._lm is not None
        assert self._cond_dec is not None
        assert self._tokenizer is not None

        profile = get_accent_profile(accent)
        preset = self._get_preset(profile)
        rng = np.random.default_rng(seed)

        input_ids = np.array([self._tokenizer.encode(cleaned).ids], dtype=np.int64)
        generated = np.array([[START_SPEECH_TOKEN]], dtype=np.int64)
        past_kv = {
            inp.name: np.zeros(
                [1, NUM_KV_HEADS, 0, HEAD_DIM],
                dtype=np.float16 if inp.type == "tensor(float16)" else np.float32,
            )
            for inp in self._lm.get_inputs()
            if "past_key_values" in inp.name
        }
        attn = None
        pos = None

        for step in range(max_tokens):
            emb = self._embed_tok.run(None, {"input_ids": input_ids})[0]
            if step == 0:
                emb = np.concatenate((preset["cond_emb"], emb), axis=1)
                seq_len = emb.shape[1]
                attn = np.ones((1, seq_len), dtype=np.int64)
                pos = np.arange(seq_len, dtype=np.int64).reshape(1, -1)

            logits, *present_kv = self._lm.run(
                None,
                {
                    "inputs_embeds": emb,
                    "attention_mask": attn,
                    "position_ids": pos,
                    **past_kv,
                },
            )
            next_logits = apply_repetition_penalty(generated, logits[:, -1, :], penalty=1.2)
            tok = sample_top_p(
                next_logits,
                temperature=(
                    profile.temperature if temperature_override is None else temperature_override
                ),
                top_p=profile.top_p if top_p_override is None else top_p_override,
                rng=rng,
            )
            input_ids = np.array([[tok]], dtype=np.int64)
            generated = np.concatenate((generated, input_ids), axis=-1)
            if tok == STOP_SPEECH_TOKEN:
                break

            assert attn is not None and pos is not None
            attn = np.concatenate([attn, np.ones((1, 1), dtype=np.int64)], axis=1)
            pos = pos[:, -1:] + 1
            for idx, k_name in enumerate(past_kv):
                past_kv[k_name] = present_kv[idx]

        speech_tokens = (
            generated[:, 1:-1] if generated[0, -1] == STOP_SPEECH_TOKEN else generated[:, 1:]
        )
        silence = np.full((1, 3), SILENCE_TOKEN, dtype=np.int64)
        all_tokens = np.concatenate([preset["prompt_token"], speech_tokens, silence], axis=1)
        wav = self._cond_dec.run(
            None,
            {
                "speech_tokens": all_tokens,
                "speaker_embeddings": preset["speaker_embeddings"],
                "speaker_features": preset["speaker_features"],
            },
        )[0].squeeze(0)

        final_pitch = profile.pitch_factor * pitch_shift
        wav = apply_studio_warmth(
            wav,
            SAMPLE_RATE,
            low_boost_db=(
                profile.low_boost_db if low_boost_override is None else low_boost_override
            ),
            high_cut_db=(
                profile.high_cut_db if high_cut_override is None else high_cut_override
            ),
            pitch_factor=final_pitch,
        )

        return SynthesisResult(samples=wav, sample_rate=SAMPLE_RATE, accent=profile.accent)
