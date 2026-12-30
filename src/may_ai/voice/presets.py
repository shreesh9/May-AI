"""Starter pack accent profiles and pre-baked speaker embedding loader."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..config import VoiceAccent


@dataclass(frozen=True)
class AccentProfile:
    """Acoustic and runtime tuning parameters for a May AI voice preset."""

    accent: VoiceAccent
    label: str
    description: str
    preset_filename: str
    temperature: float
    top_p: float
    low_boost_db: float
    high_cut_db: float
    pitch_factor: float


STARTER_ACCENTS: dict[VoiceAccent, AccentProfile] = {
    VoiceAccent.UK: AccentProfile(
        accent=VoiceAccent.UK,
        label="British (Velvet)",
        description="Warm, slightly breathy UK delivery with natural dry wit and dynamic pacing.",
        preset_filename="uk.npz",
        temperature=0.70,
        top_p=0.90,
        low_boost_db=2.2,
        high_cut_db=-2.2,
        pitch_factor=0.995,
    ),
    VoiceAccent.US: AccentProfile(
        accent=VoiceAccent.US,
        label="American (Velvet)",
        description="Smooth, warm American delivery matching May's pitch and confident cadence.",
        preset_filename="us.npz",
        temperature=0.68,
        top_p=0.90,
        low_boost_db=2.4,
        high_cut_db=-2.4,
        pitch_factor=0.99,
    ),
    VoiceAccent.INDIAN: AccentProfile(
        accent=VoiceAccent.INDIAN,
        label="Indian English (Clean)",
        description="Warm, articulate, refined Indian English delivery with balanced cadence.",
        preset_filename="indian.npz",
        temperature=0.66,
        top_p=0.88,
        low_boost_db=2.4,
        high_cut_db=-2.4,
        pitch_factor=0.99,
    ),
}


def default_presets_dir(project_root: Path | None = None) -> Path:
    """Resolve the repository's voice presets directory."""
    if project_root is not None:
        return project_root / "assets" / "voice_presets"
    return Path(__file__).resolve().parents[3] / "assets" / "voice_presets"


def get_accent_profile(accent: VoiceAccent | str) -> AccentProfile:
    """Look up a starter accent profile by enum or string key."""
    key = VoiceAccent(str(accent).strip().lower())
    return STARTER_ACCENTS[key]


def load_speaker_preset(path: Path) -> dict[str, np.ndarray]:
    """Load pre-encoded speaker tensors from a compact .npz archive."""
    if not path.is_file():
        raise FileNotFoundError(f"Voice preset not found: {path}")
    required = ("cond_emb", "prompt_token", "speaker_embeddings", "speaker_features")
    with np.load(path) as data:
        missing = [k for k in required if k not in data]
        if missing:
            raise ValueError(f"Voice preset {path.name} missing keys: {missing}")
        return {k: data[k] for k in required}
