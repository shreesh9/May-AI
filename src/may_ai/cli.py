"""CLI entry point for May AI."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .config import VoiceAccent
from .doctor import format_doctor_report, run_doctor


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(prog="may-ai", description="May AI command-line tools.")
    parser.add_argument("--version", action="version", version=f"may-ai {__version__}")

    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("doctor", help="Check local environment and key configuration safely.")
    subparsers.add_parser(
        "voice-setup",
        help="Download offline Chatterbox-Turbo ONNX voice runtime models (~366 MB).",
    )
    speak_p = subparsers.add_parser("speak", help="Synthesize a line using May's offline voice.")
    speak_p.add_argument("text", help="Text to speak (supports [sigh], [chuckle], [sarcastic]).")
    speak_p.add_argument(
        "--accent",
        choices=[a.value for a in VoiceAccent],
        default=VoiceAccent.UK.value,
        help="Starter accent preset (uk, us, indian).",
    )
    speak_p.add_argument("--out", default="may_output.wav", help="Output WAV path.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute the May AI CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "doctor":
        print(format_doctor_report(run_doctor()))
        return 0

    if args.command == "voice-setup":
        from .voice.downloader import ensure_voice_models

        target = ensure_voice_models(on_progress=print)
        print(f"Voice runtime ready at {target}")
        return 0

    if args.command == "speak":
        import soundfile as sf

        from .voice import ChatterboxVoiceEngine

        engine = ChatterboxVoiceEngine()
        res = engine.synthesize(args.text, accent=args.accent)
        out_path = Path(args.out)
        sf.write(out_path, res.samples, res.sample_rate)
        print(f"Wrote {out_path} ({res.duration_seconds:.2f}s, accent={res.accent.value})")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
