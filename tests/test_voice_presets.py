"""Offline unit tests for May AI's 3-accent voice presets and DSP utilities."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from may_ai.config import VoiceAccent
from may_ai.voice.engine import (
    ChatterboxVoiceEngine,
    apply_repetition_penalty,
    apply_studio_warmth,
    sample_top_p,
)
from may_ai.voice.presets import (
    STARTER_ACCENTS,
    default_presets_dir,
    get_accent_profile,
    load_speaker_preset,
)


def test_starter_pack_has_three_accents() -> None:
    assert set(STARTER_ACCENTS.keys()) == {
        VoiceAccent.UK,
        VoiceAccent.US,
        VoiceAccent.INDIAN,
    }
    uk = get_accent_profile("uk")
    assert uk.preset_filename == "uk.npz"
    assert get_accent_profile(VoiceAccent.INDIAN).label == "Indian English (Clean)"


def test_studio_warmth_preserves_shape_and_headroom() -> None:
    t = np.linspace(0.0, 0.2, 4800, endpoint=False, dtype=np.float32)
    tone = 0.5 * np.sin(2.0 * np.pi * 200.0 * t)
    processed = apply_studio_warmth(tone, 24000, low_boost_db=2.2, high_cut_db=-2.2)
    assert processed.dtype == np.float32
    assert len(processed) == len(tone)
    assert float(np.max(np.abs(processed))) <= 0.91


def test_sampling_and_repetition_penalty() -> None:
    scores = np.array([[1.0, 4.0, -2.0]], dtype=np.float32)
    penalized = apply_repetition_penalty(np.array([[1, 2]]), scores, penalty=2.0)
    assert penalized[0, 1] == 2.0
    assert penalized[0, 2] == -4.0

    rng = np.random.default_rng(0)
    choice = sample_top_p(np.array([[0.0, 10.0, -10.0]]), temperature=0.5, top_p=0.9, rng=rng)
    assert choice == 1


def test_load_speaker_preset_validation(tmp_path: Path) -> None:
    bad = tmp_path / "bad.npz"
    np.savez(bad, cond_emb=np.zeros((1, 1)))
    try:
        load_speaker_preset(bad)
        raise AssertionError("Expected ValueError for incomplete preset")
    except ValueError as exc:
        assert "missing keys" in str(exc)


def test_repo_presets_exist_and_engine_reports_missing_models(tmp_path: Path) -> None:
    presets_dir = default_presets_dir()
    for profile in STARTER_ACCENTS.values():
        loaded = load_speaker_preset(presets_dir / profile.preset_filename)
        assert "cond_emb" in loaded
        assert "speaker_embeddings" in loaded

    engine = ChatterboxVoiceEngine(model_dir=tmp_path / "empty", presets_dir=presets_dir)
    missing = engine.missing_runtime_files()
    assert len(missing) == 7
