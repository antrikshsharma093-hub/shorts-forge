"""Command line: python -m shorts_forge build examples/wealth-scale.json"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from .audio import SR, mix_audio, synthesize_voice
from .config import ProjectConfig
from .render import Renderer
from .timing import compute_timeline


def build(cfg: ProjectConfig, output: Path, cover: Path | None = None,
          fps: int = 30, demo_voice: bool = False) -> Path:
    with tempfile.TemporaryDirectory(prefix="shorts-forge-") as tmp:
        work = Path(tmp)
        clips = synthesize_voice(cfg, work, demo=demo_voice)
        durations = [len(c) / SR for c in clips]
        starts, total = compute_timeline(durations)
        print(f"{len(clips)} lines, {total:.1f}s total", file=sys.stderr)

        renderer = Renderer(cfg, durations, starts, total)
        silent = renderer.render_video(work / "video_only.mp4", fps=fps)
        audio = mix_audio(clips, starts, total, work / "audio_mix.wav")

        output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-i", str(audio),
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
             "-shortest", str(output)], check=True)
        if cover is not None:
            cover.parent.mkdir(parents=True, exist_ok=True)
            renderer.cover(cover)
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="shorts-forge",
        description="Forge faceless explainer Shorts from a JSON script: "
                    "neural voiceover + pure-code animation + captions.")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="render a video from a config JSON")
    b.add_argument("config", help="path to the project config JSON")
    b.add_argument("-o", "--output", default="output.mp4",
                   help="output MP4 path (default: output.mp4)")
    b.add_argument("--cover", default=None,
                   help="also write a vertical cover image to this path")
    b.add_argument("--fps", type=int, default=30)
    b.add_argument("--demo-voice", action="store_true",
                   help="offline placeholder tones instead of neural TTS "
                        "(smoke tests only)")
    args = parser.parse_args(argv)

    cfg = ProjectConfig.load(args.config)
    out = build(cfg, Path(args.output),
                cover=Path(args.cover) if args.cover else None,
                fps=args.fps, demo_voice=args.demo_voice)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
