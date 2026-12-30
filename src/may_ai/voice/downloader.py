"""Modular runtime model downloader for May AI's offline voice engine."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx

from .engine import RUNTIME_MODEL_FILES

MODEL_REPO_BASE = "https://huggingface.co/ResembleAI/chatterbox-turbo-ONNX/resolve/main"


def ensure_voice_models(
    model_dir: Path | None = None,
    *,
    on_progress: Callable[[str], None] | None = None,
) -> Path:
    """Download missing Chatterbox-Turbo runtime ONNX files (~366 MB total)."""
    root = Path(__file__).resolve().parents[3]
    target_dir = model_dir or (root / "models" / "tts" / "chatterbox-turbo")
    (target_dir / "onnx").mkdir(parents=True, exist_ok=True)

    missing = [rel for rel in RUNTIME_MODEL_FILES if not (target_dir / rel).is_file()]
    if not missing:
        return target_dir

    with httpx.Client(follow_redirects=True, timeout=300.0) as client:
        for rel in missing:
            dest = target_dir / rel
            tmp = dest.with_suffix(dest.suffix + ".part")
            if on_progress:
                on_progress(f"Downloading {rel}...")
            with client.stream("GET", f"{MODEL_REPO_BASE}/{rel}") as resp:
                resp.raise_for_status()
                with open(tmp, "wb") as fh:
                    for chunk in resp.iter_bytes(1024 * 1024):
                        fh.write(chunk)
            tmp.replace(dest)

    return target_dir
