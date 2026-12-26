"""Pure-code 1080x1920 scene renderer (PIL). Dark premium theme, bold
captions above the bottom safe zone, money towers + day counters."""
from __future__ import annotations

import math
import os
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import ProjectConfig
from .timing import caption_at, ease, format_number, pop

W, H = 1080, 1920
GOLD, GOLD2 = (245, 197, 66), (255, 222, 120)
WHITE, MUTED = (245, 247, 250), (170, 178, 195)
GREEN, RED, DARK, CARD = (46, 204, 140), (255, 92, 92), (8, 10, 18), (18, 22, 38)

_FONT_DIRS = [os.environ.get("SHORTS_FORGE_FONT_DIR", ""),
              "/usr/share/fonts/truetype/noto",
              "/usr/share/fonts/truetype/dejavu",
              "/usr/share/fonts"]


def _font_file(*names: str) -> str | None:
    for directory in _FONT_DIRS:
        if not directory:
            continue
        for name in names:
            path = Path(directory) / name
            if path.exists():
                return str(path)
    return None


BLACK = _font_file("NotoSans-Black.ttf", "DejaVuSans-Bold.ttf")
XBOLD = _font_file("NotoSans-ExtraBold.ttf", "NotoSans-Bold.ttf",
                   "DejaVuSans-Bold.ttf")
BOLD = _font_file("NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf")


def font(path: str | None, size: float) -> ImageFont.FreeTypeFont:
    if path:
        return ImageFont.truetype(path, int(size))
    return ImageFont.load_default(size=int(size))


def _background() -> Image.Image:
    bg = Image.new("RGB", (W, H), DARK)
    px = bg.load()
    for y in range(H):
        f = y / H
        colour = (int(8 + 14 * (1 - f)), int(10 + 10 * (1 - f)),
                  int(24 + 22 * (1 - f)))
        for x in range(0, W, 4):
            for dx in range(4):
                if x + dx < W:
                    px[x + dx, y] = colour
    d = ImageDraw.Draw(bg, "RGBA")
    for gx in range(60, W, 90):
        for gy in range(120, H - 80, 90):
            d.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=GOLD + (26,))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([-300, -500, W + 300, 500], fill=GOLD + (55,))
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    return Image.alpha_composite(bg.convert("RGBA"), glow).convert("RGB")


BG = _background()


def text_c(d: ImageDraw.ImageDraw, cx: float, y: float, s: str,
           fnt: ImageFont.FreeTypeFont, fill=WHITE, stroke: int = 0) -> None:
    bb = d.textbbox((0, 0), s, font=fnt, stroke_width=stroke)
    d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], y - bb[1]), s, font=fnt,
           fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def fit_font(s: str, max_w: float, size: float,
             path: str | None = BLACK) -> ImageFont.FreeTypeFont:
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    while size > 20:
        fnt = font(path, size)
        bb = probe.textbbox((0, 0), s, font=fnt)
        if bb[2] - bb[0] <= max_w:
            return fnt
        size -= 6
    return font(path, size)


def _particles(d, t: float) -> None:
    rnd = random.Random(7)
    for _ in range(40):
        x, speed, phase = rnd.uniform(40, W - 40), rnd.uniform(28, 80), rnd.uniform(0, 6.28)
        y = (rnd.uniform(0, H) - t * speed) % H
        r = rnd.uniform(2, 6)
        alpha = max(20, int(90 + 80 * math.sin(t * 2 + phase)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=GOLD + (alpha,))


def _tower(d, cx, base_y, height, width, progress, sub, colour=GOLD) -> None:
    h = height * ease(progress)
    if h < 8:
        return
    x0, x1, y0 = cx - width / 2, cx + width / 2, base_y - h
    d.rounded_rectangle([x0, y0, x1, base_y], radius=18,
                        fill=(16, 26, 34, 255), outline=colour, width=5)
    layer = 54
    for i in range(int(h // layer)):
        ly = base_y - (i + 1) * layer + 8
        fill = (24, 84, 58) if i % 2 == 0 else (32, 104, 70)
        d.rounded_rectangle([x0 + 14, ly, x1 - 14, ly + 38], radius=10,
                            fill=fill + (255,))
        d.rectangle([cx - 16, ly, cx + 16, ly + 38], fill=GOLD + (235,))
    rnd = random.Random(int(cx))
    for _ in range(int(h / 26)):
        wx, wy = rnd.uniform(x0 + 24, x1 - 24), rnd.uniform(y0 + 24, base_y - 24)
        d.ellipse([wx - 4, wy - 4, wx + 4, wy + 4], fill=GOLD2 + (200,))
    if sub and progress > 0.8:
        text_c(d, cx, base_y + 22, sub, font(XBOLD, 44), MUTED)


def _caption(d, cfg_line, progress: float) -> None:
    cap = caption_at(cfg_line.captions, progress)
    if cap is None:
        return
    lines = cap.text.split("\n")
    y0, y1 = 1408, 1408 + 64 + len(lines) * 72
    d.rounded_rectangle([56, y0, W - 56, y1], radius=36,
                        fill=(10, 12, 22, 225), outline=GOLD + (160,), width=3)
    y = y0 + 30
    for ln in lines:
        text_c(d, W / 2, y, ln, fit_font(ln, W - 170, 58, XBOLD),
               GOLD if cap.accent else WHITE)
        y += 72


class Renderer:
    def __init__(self, cfg: ProjectConfig, durations: list[float],
                 starts: list[float], total: float):
        self.cfg, self.durations = cfg, durations
        self.starts, self.total = starts, total

    def _scene_at(self, t: float) -> tuple[int, float]:
        for i, start in enumerate(self.starts):
            end = self.starts[i + 1] if i + 1 < len(self.starts) else self.total
            if start <= t < end:
                return i, max(0.0, min(1.0, (t - start) / self.durations[i]))
        return 0, 0.0

    def frame(self, t: float) -> Image.Image:
        cfg = self.cfg
        im = BG.copy()
        d = ImageDraw.Draw(im, "RGBA")
        _particles(d, t)
        text_c(d, W / 2, 86, " ".join(cfg.brand.upper()), font(XBOLD, 42), GOLD2)
        d.line([W / 2 - 170, 150, W / 2 + 170, 150], fill=GOLD + (170,), width=3)
        d.rounded_rectangle([56, 178, W - 56, 190], radius=6,
                            fill=(255, 255, 255, 45))
        d.rounded_rectangle([56, 178, 56 + max(14, (W - 112) * min(1, t / self.total)), 190],
                            radius=6, fill=GOLD + (255,))
        if t < self.starts[0]:
            text_c(d, W / 2, 760, cfg.symbol,
                   font(BLACK, 300 * pop(t / self.starts[0])), GOLD, stroke=4)
            return im

        i, lp = self._scene_at(t)
        line = cfg.lines[i]
        if line.scene == "hook":
            self._hook(d, lp)
        elif line.scene == "tier":
            self._tier(d, line.tier, lp)
        elif line.scene == "timeline":
            self._timeline(d, line.stages, lp)
        elif line.scene == "punchline":
            self._punchline(d, line, lp)
        else:
            self._endcard(d, lp)
        _caption(d, line, lp)
        return im

    def _hook(self, d, lp: float) -> None:
        cfg = self.cfg
        text_c(d, W / 2, 300, "ROZ", font(XBOLD, 72), MUTED)
        text_c(d, W / 2, 392, cfg.daily_label,
               font(BLACK, 178 * pop(lp / 0.22)), GOLD, stroke=4)
        text_c(d, W / 2, 612, "HAR DIN KHARCH", font(XBOLD, 64), WHITE)
        for k, cx in enumerate([300, 540, 780]):
            height = [150, 230, 180][k] * ease((lp - 0.12 - k * 0.07) / 0.35)
            for j in range(int(height // 34)):
                y = 1130 - j * 34
                d.ellipse([cx - 105, y - 24, cx + 105, y + 24],
                          fill=GOLD + (255,), outline=(160, 110, 10, 255), width=4)
                text_c(d, cx, y - 27, cfg.symbol, font(BLACK, 42), (120, 80, 0))
        if lp > 0.45 and self.cfg.tiers:
            text_c(d, W / 2, 1180, f"{self.cfg.tiers[-1].label} kab khatam?",
                   font(BLACK, 76 * pop((lp - 0.45) / 0.2)), WHITE, stroke=3)

    def _tier(self, d, tier_idx: int, lp: float) -> None:
        cfg, tier, base = self.cfg, self.cfg.tiers[tier_idx], 1220
        colour = GREEN if tier_idx == 0 else GOLD
        text_c(d, W / 2, 250, tier.label, fit_font(tier.label, W - 160, 110),
               colour, stroke=3)
        value = tier.days * ease((lp - 0.25) / 0.55)
        counter = f"{format_number(value)} DIN"
        text_c(d, W / 2 if tier_idx == 0 else 335, 400, counter,
               fit_font(counter, 620, 150 if tier_idx == 0 else 112), WHITE, stroke=3)
        if tier.days >= 365 and lp > 0.78:
            text_c(d, 335, 560, f"= {tier.years_label} SAAL",
                   font(BLACK, 72), GOLD, stroke=3)
        # towers for every tier up to the current one, heights by log scale
        shown = cfg.tiers[:tier_idx + 1]
        max_h = 850
        heights = [max_h * (math.log10(t.days) / math.log10(cfg.tiers[-1].days))
                   if cfg.tiers[-1].days > 1 else max_h for t in shown]
        slot = (W - 140) / max(1, len(shown))
        for k, (t, h) in enumerate(zip(shown, heights)):
            cx = 70 + slot * (k + 0.5)
            progress = lp / 0.45 if k == tier_idx else 1.0
            _tower(d, cx, base, max(240, h), min(380, slot - 50), progress,
                   t.short, GOLD if k == tier_idx else MUTED)
        d.line([70, base + 6, W - 70, base + 6], fill=GOLD + (200,), width=5)

    def _timeline(self, d, stages: list[str], lp: float) -> None:
        text_c(d, W / 2, 300, "SAMAY BEET JAYEGA...",
               fit_font("SAMAY BEET JAYEGA...", W - 160, 92), WHITE, stroke=3)
        for k, label in enumerate(stages):
            p = ease((lp - k * 0.16) / 0.18)
            if p <= 0:
                continue
            y, x = 500 + k * 168, 140 - (1 - p) * 160
            d.rounded_rectangle([x, y, W - 140, y + 118], radius=28,
                                fill=CARD + (240,), outline=GOLD + (200,), width=3)
            d.ellipse([x + 34, y + 24, x + 104, y + 94], fill=GOLD + (255,))
            text_c(d, x + 69, y + 34, str(k + 1), font(BLACK, 46), (20, 16, 0))
            text_c(d, x + 430, y + 26, label, fit_font(label, 520, 64), WHITE)
            if k < len(stages) - 1:
                d.polygon([(W / 2 - 22, y + 122), (W / 2 + 22, y + 122),
                           (W / 2, y + 156)], fill=GOLD + (255,))

    def _punchline(self, d, line, lp: float) -> None:
        text_c(d, W / 2, 300, line.left or "AMEER",
               fit_font(line.left or "AMEER", W - 160, 104), MUTED, stroke=2)
        text_c(d, W / 2, 430, "vs", font(XBOLD, 64), RED)
        text_c(d, W / 2, 520, line.right or "SUPER-AMEER",
               fit_font(line.right or "SUPER-AMEER", W - 160, 104), GOLD, stroke=3)
        cx, cy, r = 540, 950, 230
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CARD + (245,),
                  outline=GOLD, width=10)
        for k in range(12):
            a = k * math.pi / 6
            d.line([cx + math.cos(a) * (r - 34), cy + math.sin(a) * (r - 34),
                    cx + math.cos(a) * (r - 12), cy + math.sin(a) * (r - 12)],
                   fill=GOLD2, width=7)
        for angle, length, colour, width in [
                (-math.pi / 2 + lp * math.pi * 8, 150, WHITE, 16),
                (-math.pi / 2 + lp * math.pi * 1.4, 105, GOLD, 20)]:
            d.line([cx, cy, cx + math.cos(angle) * length,
                    cy + math.sin(angle) * length], fill=colour, width=width)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=GOLD + (255,))
        if lp > 0.48 and line.word:
            text_c(d, W / 2, 1240, line.word,
                   font(BLACK, 120 * pop((lp - 0.48) / 0.18)), GOLD, stroke=4)

    def _endcard(self, d, lp: float) -> None:
        cfg = self.cfg
        text_c(d, W / 2, 430, cfg.symbol, font(BLACK, 190 * pop(lp / 0.25)),
               GOLD, stroke=4)
        text_c(d, W / 2, 660, cfg.brand.upper(),
               fit_font(cfg.brand.upper(), W - 160, 118), WHITE, stroke=3)
        d.line([W / 2 - 260, 820, W / 2 + 260, 820], fill=GOLD, width=5)
        if cfg.tagline:
            text_c(d, W / 2, 860, cfg.tagline,
                   fit_font(cfg.tagline, W - 200, 60, XBOLD), GOLD2)
        d.rounded_rectangle([W / 2 - 250, 1010, W / 2 + 250, 1130],
                            radius=60, fill=GOLD + (255,))
        text_c(d, W / 2, 1042, "FOLLOW KARO", font(BLACK, 58), (20, 16, 0))
        if lp > 0.55:
            text_c(d, W / 2, 1210, "PART 2 chahiye? Comment karo",
                   font(XBOLD, 56), WHITE)

    def render_video(self, out_mp4: Path, fps: int = 30) -> Path:
        frames = int(self.total * fps)
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt",
             "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
             "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
             "-preset", "medium", str(out_mp4)], stdin=subprocess.PIPE)
        assert proc.stdin is not None
        for n in range(frames):
            proc.stdin.write(self.frame(n / fps).tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg video render failed")
        return out_mp4

    def cover(self, out_jpg: Path) -> Path:
        """Vertical cover: hook headline over the tier towers."""
        cfg = self.cfg
        im = BG.copy()
        d = ImageDraw.Draw(im, "RGBA")
        _particles(d, 1.0)
        text_c(d, W / 2, 110, " ".join(cfg.brand.upper()), font(XBOLD, 46), GOLD2)
        text_c(d, W / 2, 230, "ROZ", font(XBOLD, 76), MUTED)
        text_c(d, W / 2, 330, cfg.daily_label,
               fit_font(cfg.daily_label, W - 120, 190), GOLD, stroke=4)
        text_c(d, W / 2, 580, "KHARCH KARO TOH", font(XBOLD, 72), WHITE)
        if cfg.tiers:
            last = cfg.tiers[-1]
            text_c(d, W / 2, 680, last.label,
                   fit_font(last.label, W - 120, 170), WHITE, stroke=4)
            base, slot = 1500, (W - 140) / len(cfg.tiers)
            for k, tier in enumerate(cfg.tiers):
                h = 560 * (math.log10(tier.days) / math.log10(last.days)) \
                    if last.days > 1 else 560
                _tower(d, 70 + slot * (k + 0.5), base, max(240, h),
                       min(340, slot - 50), 1.0, tier.short,
                       GOLD if k == len(cfg.tiers) - 1 else MUTED)
            d.line([70, base + 6, W - 70, base + 6], fill=GOLD + (200,), width=5)
            badge = f"{last.years_label} SAAL?!"
            d.rounded_rectangle([W / 2 - 330, 1620, W / 2 + 330, 1780],
                                radius=36, fill=(200, 32, 42, 255))
            text_c(d, W / 2, 1652, badge, font(BLACK, 96), WHITE, stroke=3)
        im.save(out_jpg, quality=90)
        return out_jpg
