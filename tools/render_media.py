"""Render the benchmark and optionally turn four real demo captures into shareable media."""

from __future__ import annotations

import argparse
import base64
import binascii
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from yournextpurchase import benchmark


INK = "#162a25"
GREEN = "#227859"
PAPER = "#f4f6ed"
LINE = "#d1dfd5"
TONE = "#546860"
OUT = ROOT / "docs" / "media"
CAPTURE_COUNT = 4
PNG_DATA_PREFIX = "data:image/png;base64,"
SCENE_SECONDS = 3
VIDEO_SIZE = (1280, 720)
VIDEO_FPS = 24
TRANSITION_FRAMES = 5
SOCIAL_SIZE = (1200, 630)
BACKDROP = "#13362b"
GIF_MAX_BYTES = 1_000_000
GIF_VARIANTS = ((1120, 192), (1120, 128), (1072, 128), (1008, 112))

def chart(report, output):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.1), facecolor=PAPER)
    fig.subplots_adjust(left=.18, right=.95, top=.75, bottom=.24, wspace=.55)
    fig.text(.055, .92, "Purchase-history ranking beats popularity",
             weight="bold", fontsize=16, color=INK)
    fig.text(.055, .09, "Synthetic holdout · 3 seeds × 120 shoppers · identical in-stock candidates",
             color=TONE, fontsize=11)
    labels = ["Purchase history", "Popularity"]
    models = ["personalized", "popularity"]
    for ax, metric, title in zip(axes, ("hit_rate", "mrr"), ("Hit rate @ 5", "MRR @ 5")):
        scores = [report["mean"][model][metric] for model in models]
        ax.set_facecolor(PAPER)
        ax.set_title(title, loc="left", fontsize=12, weight="bold", color=INK)
        bars = ax.barh([1, 0], scores, color=[GREEN, "#8ca499"], height=.38)
        ax.set(
            xlim=(0, 1),
            xticks=[0, .25, .5, .75, 1],
            yticks=[1, 0],
            yticklabels=labels if metric == "hit_rate" else ["", ""],
        )
        ax.tick_params(length=0, colors=TONE, labelsize=10)
        if metric == "hit_rate":
            ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        else:
            ax.set_xticklabels(["0", ".25", ".50", ".75", "1.00"])
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=LINE, linewidth=.75)
        for bar, value in zip(bars, scores):
            display = f"{value:.1%}" if metric == "hit_rate" else f"{value:.3f}"
            ax.text(value + .025, bar.get_y() + bar.get_height() / 2, display,
                    va="center", color=INK, fontsize=11, weight="bold")
        ax.spines[:].set_visible(False)
    path = output / "benchmark.svg"
    fig.savefig(path, metadata={"Date": None}, facecolor=PAPER)
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(chr(10).join(line.rstrip() for line in lines) + chr(10), encoding="utf-8")
    plt.close(fig)


def write_benchmark(output):
    report = benchmark()
    (output.parent / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    matplotlib.rcParams.update({"svg.hashsalt": "yournextpurchase", "svg.fonttype": "none"})
    chart(report, output)


def read_captures(path):
    captures = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(captures, list) or len(captures) != CAPTURE_COUNT:
        raise ValueError(f"Expected a JSON array with exactly {CAPTURE_COUNT} captures.")
    images = []
    seen = set()
    for index, capture in enumerate(captures, 1):
        if not isinstance(capture, str) or not capture.startswith(PNG_DATA_PREFIX):
            raise ValueError(f"Capture {index} must be a PNG data URL.")
        try:
            payload = base64.b64decode(capture[len(PNG_DATA_PREFIX):], validate=True)
            with Image.open(BytesIO(payload), formats=["PNG"]) as image:
                if image.n_frames != 1:
                    raise ValueError("capture is animated")
                frame = image.convert("RGBA")
        except (binascii.Error, ValueError, OSError, Image.DecompressionBombError) as error:
            raise ValueError(f"Capture {index} is not a readable, static PNG: {error}") from error
        signature = (frame.size, sha256(frame.tobytes()).digest())
        if signature in seen:
            raise ValueError(f"Capture {index} duplicates an earlier frame.")
        seen.add(signature)
        images.append(frame)
    return images


def frame_canvas(image, size, padding=0):
    inner_size = (size[0] - 2 * padding, size[1] - 2 * padding)
    fitted = ImageOps.contain(image, inner_size, method=Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, BACKDROP)
    offset = ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2)
    canvas.paste(fitted, offset, fitted.getchannel("A"))
    return canvas


def build_timeline(scenes):
    timeline = [(scenes[0], SCENE_SECONDS * VIDEO_FPS)]
    for previous, current in zip(scenes, scenes[1:]):
        for index in range(1, TRANSITION_FRAMES + 1):
            time = index / (TRANSITION_FRAMES + 1)
            blend = time * time * (3 - 2 * time)
            timeline.append((Image.blend(previous, current, blend), 1))
        timeline.append((current, SCENE_SECONDS * VIDEO_FPS))
    return timeline


def write_gif(scenes, timeline, path):
    delays = [round(frames * 100 / VIDEO_FPS) * 10 for _, frames in timeline]
    source_width, source_height = scenes[0].size
    for width, colors in GIF_VARIANTS:
        size = (width, round(width * source_height / source_width))
        samples = Image.new("RGB", (size[0], size[1] * len(scenes)))
        for index, scene in enumerate(scenes):
            samples.paste(scene.resize(size, Image.Resampling.LANCZOS), (0, index * size[1]))
        palette = samples.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
        frames = [frame.resize(size, Image.Resampling.LANCZOS)
                  .quantize(palette=palette, dither=Image.Dither.NONE) for frame, _ in timeline]
        frames[0].save(path, save_all=True, append_images=frames[1:], loop=0,
                       duration=delays, optimize=True)
        if path.stat().st_size <= GIF_MAX_BYTES:
            return
    print(f"GIF size after optimization: {path.stat().st_size:,} bytes", file=sys.stderr)


def write_media(captures, output, encoder):
    # Keep the widget origin fixed even when a stage adds a row or button.
    viewport = (max(image.width for image in captures), max(image.height for image in captures))
    video_scenes = []
    gif_scenes = []
    for image in captures:
        aligned = Image.new("RGBA", viewport)
        aligned.paste(image, (0, 0))
        video_scenes.append(frame_canvas(aligned, VIDEO_SIZE))
        paper = Image.new("RGBA", viewport, PAPER)
        paper.alpha_composite(aligned)
        gif_scenes.append(paper.convert("RGB"))
    timeline = build_timeline(video_scenes)
    with TemporaryDirectory(prefix="ynp-media-", dir=output) as temp_dir:
        temporary = Path(temp_dir)
        entries = ["ffconcat version 1.0"]
        for index, (frame, duration) in enumerate(timeline):
            filename = f"capture-{index}.png"
            frame.save(temporary / filename, compress_level=1)
            entries.extend([f"file {filename}", f"option framerate {VIDEO_FPS}",
                            f"duration {duration / VIDEO_FPS:.9f}"])
        # The concat demuxer derives the preceding image's duration from the next timestamp.
        entries.extend([f"file {filename}", f"option framerate {VIDEO_FPS}"])
        playlist = temporary / "timeline.ffconcat"
        playlist.write_text("\n".join(entries) + "\n", encoding="ascii")

        movie = temporary / "recommendation-replay.mp4"
        frame_count = sum(duration for _, duration in timeline)
        subprocess.run([
            encoder, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
            "-i", str(playlist), "-vf", f"fps={VIDEO_FPS}", "-frames:v", str(frame_count), "-an",
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(movie),
        ], check=True)

        replay = temporary / "recommendation-replay.gif"
        write_gif(gif_scenes, build_timeline(gif_scenes), replay)
        sharing = temporary / "social-preview.png"
        frame_canvas(captures[2], SOCIAL_SIZE, padding=16).save(sharing, optimize=True)
        for path in (movie, replay, sharing):
            path.replace(output / path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, help="JSON array of four PNG data URLs in replay order")
    parser.add_argument("--output-dir", type=Path, default=OUT, help="Media directory (defaults to docs/media)")
    args = parser.parse_args()
    if args.frames is not None:
        try:
            captures = read_captures(args.frames)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        encoder = shutil.which("ffmpeg")
        if encoder is None:
            parser.error("FFmpeg must be on PATH to render captures.")

    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if args.frames is not None:
        write_media(captures, output, encoder)
    write_benchmark(output)


if __name__ == "__main__":
    main()
