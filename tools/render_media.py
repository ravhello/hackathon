"""Render the ranking replay, share card, and benchmark chart from the demo."""

from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from datetime import timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from yournextpurchase import Recommender, benchmark, synthetic_world


WIDTH, HEIGHT = 1280, 720
FPS = 24
INK = "#162a25"
GREEN = "#227859"
DARK = "#0e2520"
MINT = "#abe8b4"
PAPER = "#f4f6ed"
LINE = "#d1dfd5"
TONE = "#546860"
AMBER = "#ffda8b"
FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
OUT = ROOT / "docs" / "media"

STAGES = (
    (0.0, "Start with what sells", "New shopper", "Popularity ranks the products currently in stock."),
    (2.5, "Make it personal", "Running 01", "Purchase history reranks the same inventory."),
    (5.5, "Complete the basket", "Running 01", "Co-purchases put a useful add-on first."),
    (8.5, "Respect availability", "Running 01", "Out-of-stock products leave the ranking."),
)
END = 11.5


def font(size, bold=False):
    key = (size, bold)
    if key not in font.cached:
        filename = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        font.cached[key] = ImageFont.truetype(str(FONT_DIR / filename), size)
    return font.cached[key]


font.cached = {}


def text(draw, x, y, value, size, color, bold=False):
    draw.text((x, y), value, fill=color, font=font(size, bold), anchor="lt")


def chip(draw, x, y, value, fg, bg, size=17):
    width = math.ceil(draw.textlength(value, font=font(size, True))) + 24
    draw.rounded_rectangle((x, y, x + width, y + size + 19), radius=13, fill=bg)
    text(draw, x + 12, y + 9, value, size, fg, True)


def card(draw, box, fill=PAPER, outline=None):
    draw.rounded_rectangle(box, radius=23, fill=fill, outline=outline, width=2)


def backdrop():
    image = Image.new("RGB", (WIDTH, HEIGHT), DARK)
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        draw.line((0, y, WIDTH, y), fill=(14 + y // 135, 37 + y // 48, 32 + y // 62))
    for x in range(34, WIDTH, 28):
        for y in range(30, HEIGHT, 28):
            draw.point((x, y), fill="#386157")
    return image


def wrap(draw, x, y, content, width, size, color, line_height):
    line = ""
    for word in content.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=font(size)) > width:
            text(draw, x, y, line, size, color)
            y += line_height
            line = word
        else:
            line = trial
    text(draw, x, y, line, size, color)


def replay_card(background, model, base_day, stage_idx):
    _, title, shopper_name, detail = STAGES[stage_idx]
    before_stock = stage_idx < 3
    day = base_day if before_stock else base_day + timedelta(days=6)
    cart = () if stage_idx < 2 else ("P01",)
    shopper = shopper_name if stage_idx else None
    picks = model.recommend(shopper, day, basket=cart, k=3)

    image = background.copy()
    draw = ImageDraw.Draw(image)
    chip(draw, 52, 48, "YOURNEXTPURCHASE", DARK, MINT, 17)
    text(draw, 52, 112, "From browsing to", 40, PAPER, True)
    text(draw, 52, 164, "the next purchase.", 40, PAPER, True)
    text(draw, 54, 247, "0" + str(stage_idx + 1), 22, MINT, True)
    text(draw, 102, 244, title, 26, PAPER, True)
    wrap(draw, 54, 302, detail, 403, 22, "#d0e7dc", 32)
    card(draw, (52, 413, 472, 575), "#1b3e34", "#42775d")
    text(draw, 75, 437, "Basket", 18, MINT, True)
    text(draw, 75, 474, model.catalog["P01"].name if cart else "Basket is empty", 23, PAPER, True)
    subtext = "One selected product" if cart else "Add a product to get matching gear"
    text(draw, 75, 519, subtext, 18, "#d0e7dc")

    card(draw, (516, 45, 1227, 575))
    text(draw, 548, 78, "Sports gear recommendations", 31, INK, True)
    chip(draw, 548, 131, shopper_name, DARK, "#d4e6d9", 17)
    chip(draw, 796, 131, day.strftime("%d %b") + " inventory", DARK, "#d4e6d9", 17)
    if not before_stock:
        chip(draw, 549, 181, "Tempo Socks out of stock", "#594104", AMBER, 16)

    row_y = 229
    for rank, pick in enumerate(picks, start=1):
        product = pick.product
        color = MINT if rank == 1 else "#e5eee7"
        card(draw, (548, row_y, 1195, row_y + 96), color)
        draw.ellipse((569, row_y + 24, 616, row_y + 71), fill=DARK)
        text(draw, 584, row_y + 39, str(rank), 21, PAPER, True)
        text(draw, 637, row_y + 19, product.name, 23, INK, True)
        text(draw, 639, row_y + 56, pick.reason, 17, TONE)
        text(draw, 1112, row_y + 38, f"€{product.price}", 22, INK, True)
        row_y += 105
    text(draw, 53, 609, "Synthetic sports retail replay", 18, "#d0e7dc")
    return image


def sharing_card(background, model, day):
    image = replay_card(background, model, day, 2)
    draw = ImageDraw.Draw(image)
    chip(draw, 52, 645, "2025 DSBA HACKATHON WINNER", DARK, MINT, 15)
    return image


def chart(report):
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
    path = OUT / "benchmark.svg"
    fig.savefig(path, metadata={"Date": None}, facecolor=PAPER)
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(chr(10).join(line.rstrip() for line in lines) + chr(10), encoding="utf-8")
    plt.close(fig)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def render():
    OUT.mkdir(parents=True, exist_ok=True)
    catalog, baskets, cutoff = synthetic_world()
    model = Recommender(catalog, [basket for basket in baskets if basket.day < cutoff])
    report = benchmark()
    (OUT.parent / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    matplotlib.rcParams.update({"svg.hashsalt": "yournextpurchase", "svg.fonttype": "none"})
    chart(report)
    background = backdrop()
    scenes = [replay_card(background, model, cutoff, stage) for stage in range(len(STAGES))]
    sharing_card(background, model, cutoff).save(OUT / "social-preview.png", optimize=True)
    ffmpeg("-i", OUT / "social-preview.png", "-c:v", "libwebp", "-quality", 86, OUT / "site-poster.webp")
    with TemporaryDirectory() as tmp:
        frames = Path(tmp)
        for frame in range(int(FPS * END)):
            now = frame / FPS
            current = max(index for index, (start, *_) in enumerate(STAGES) if start <= now)
            seconds_since_cut = now - STAGES[current][0]
            blend = min(1.0, seconds_since_cut / .26)
            if current > 0 and blend < 1:
                eased = blend * blend * (3 - 2 * blend)
                canvas = Image.blend(scenes[current - 1], scenes[current], eased)
            else:
                canvas = scenes[current].copy()
            draw = ImageDraw.Draw(canvas)
            draw.rounded_rectangle((53, 667, 1226, 675), radius=4, fill="#345849")
            draw.rounded_rectangle((53, 667, 57 + 1169 * now / END, 675), radius=4, fill=MINT)
            text(draw, 1101, 607, f"{current + 1} / {len(STAGES)}", 21, PAPER, True)
            canvas.save(frames / ("%04d.png" % frame), compress_level=1)
        movie = OUT / "recommendation-replay.mp4"
        ffmpeg("-framerate", FPS, "-i", frames / "%04d.png", "-vcodec", "libx264",
               "-crf", 18, "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", movie)
        ffmpeg("-i", movie, "-vf",
               "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=80:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
               "-loop", 0, OUT / "recommendation-replay.gif")


if __name__ == "__main__":
    render()