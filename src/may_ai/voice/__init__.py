"""Voice synthesis and 3-accent starter pack for May AI."""

from .engine import ChatterboxVoiceEngine, SynthesisResult
from .presets import STARTER_ACCENTS, AccentProfile, get_accent_profile

__all__ = [
    "AccentProfile",
    "ChatterboxVoiceEngine",
    "STARTER_ACCENTS",
    "SynthesisResult",
    "get_accent_profile",
]
