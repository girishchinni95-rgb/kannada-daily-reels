"""Animated 1080x1920 vertical Instagram Reels renderer with HarfBuzz Kannada shaping."""

from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import (
    CategoryTheme,
    FONT_BOLD_CANDIDATES,
    FONT_LATIN_BOLD_CANDIDATES,
    FONT_LATIN_REGULAR_CANDIDATES,
    FONT_REGULAR_CANDIDATES,
    FONT_SERIF_BOLD_CANDIDATES,
    THEMES,
    VIDEO_FPS,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    find_font,
)
from .story_generator import Story
from .tts_engine import TimedSegment

W, H = VIDEO_WIDTH, VIDEO_HEIGHT
GLOW_W, GLOW_H = W // 4, H // 4


def _ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _ease_in_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x ** 3


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        return ImageFont.truetype(path, size)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
    """Word-wrap text (Kannada or mixed) by measured pixel width without splitting words."""
    words = text.split()
    if not words:
        return []
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _build_base_gradient(theme: CategoryTheme) -> np.ndarray:
    """Create a rich vertical gradient with subtle radial vignette (RGB uint8 array)."""
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]

    top = np.array(theme.bg_top, dtype=np.float32)
    bot = np.array(theme.bg_bottom, dtype=np.float32)
    grad = top[None, None, :] * (1.0 - yy[:, :, None]) + bot[None, None, :] * yy[:, :, None]

    # Soft vignette around corners to keep eye focus centered
    dist2 = (xx * 0.85) ** 2 + ((yy - 0.45) * 1.15) ** 2
    vignette = np.clip(1.0 - 0.42 * dist2, 0.42, 1.0)[:, :, None]
    grad = grad * vignette
    return np.clip(grad, 0, 255).astype(np.uint8)


def _build_aurora_glow(theme: CategoryTheme, t: float) -> Image.Image:
    """Quarter-res softly drifting dual-blob aurora glow upscaled smoothly for speed."""
    yy = np.linspace(0.0, 1.0, GLOW_H, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, GLOW_W, dtype=np.float32)[None, :]

    cx1 = 0.25 + 0.25 * math.sin(t * 0.42)
    cy1 = 0.28 + 0.14 * math.cos(t * 0.31)
    r1 = ((xx - cx1) * 1.1) ** 2 + ((yy - cy1) * 1.7) ** 2
    g1 = np.exp(-r1 * 4.5) * 0.52

    cx2 = 0.72 + 0.22 * math.cos(t * 0.36 + 1.4)
    cy2 = 0.68 + 0.16 * math.sin(t * 0.27 + 0.8)
    r2 = ((xx - cx2) * 1.1) ** 2 + ((yy - cy2) * 1.7) ** 2
    g2 = np.exp(-r2 * 4.2) * 0.44

    # Subtle pulsing center aura
    cx3 = 0.5 + 0.08 * math.sin(t * 0.55)
    cy3 = 0.48 + 0.05 * math.cos(t * 0.48)
    r3 = ((xx - cx3) * 1.3) ** 2 + ((yy - cy3) * 1.8) ** 2
    g3 = np.exp(-r3 * 6.5) * (0.20 + 0.06 * math.sin(t * 1.1))

    p1 = np.array(theme.glow_primary, dtype=np.float32)
    p2 = np.array(theme.glow_secondary, dtype=np.float32)
    acc = np.array(theme.accent, dtype=np.float32)

    rgb = (
        g1[:, :, None] * p1[None, None, :]
        + g2[:, :, None] * p2[None, None, :]
        + g3[:, :, None] * acc[None, None, :]
    )
    arr = np.clip(rgb, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").resize((W, H), Image.Resampling.BILINEAR)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    alpha: float
    phase: float
    is_accent: bool


class KannadaReelRenderer:
    """Renders an animated, voice-synced Kannada Instagram Reel MP4."""

    def __init__(self, story: Story, segments: List[TimedSegment], handle: str = "") -> None:
        self.story = story
        self.theme = THEMES[story.category]
        self.segments = segments
        self.handle = handle.strip()

        kn_bold = find_font(FONT_BOLD_CANDIDATES)
        kn_reg = find_font(FONT_REGULAR_CANDIDATES)
        kn_serif = find_font(FONT_SERIF_BOLD_CANDIDATES)
        en_bold = find_font(FONT_LATIN_BOLD_CANDIDATES)
        en_reg = find_font(FONT_LATIN_REGULAR_CANDIDATES)

        self.font_badge = _load_font(kn_bold, 36)
        self.font_title = _load_font(kn_serif, 76)
        self.font_subtitle_en = _load_font(en_reg, 34)
        self.font_body = _load_font(kn_bold, 56)
        self.font_moral = _load_font(kn_serif, 54)
        self.font_cta_title = _load_font(kn_bold, 58)
        self.font_cta_sub = _load_font(en_bold, 38)
        self.font_small_kn = _load_font(kn_reg, 34)
        self.font_handle = _load_font(en_bold, 32)
        self.font_scene_num = _load_font(en_bold, 28)

        self.base_grad_arr = _build_base_gradient(self.theme)
        self.base_grad_img = Image.fromarray(self.base_grad_arr, mode="RGB")

        # Deterministic drifting particles
        rng = np.random.default_rng(abs(hash(story.id)) % (2**31))
        self.particles: List[Particle] = []
        for _ in range(42):
            self.particles.append(
                Particle(
                    x=float(rng.uniform(0, W)),
                    y=float(rng.uniform(0, H)),
                    vx=float(rng.uniform(-16, 16)),
                    vy=float(rng.uniform(-48, -14)),
                    size=float(rng.uniform(3, 10)),
                    alpha=float(rng.uniform(0.18, 0.72)),
                    phase=float(rng.uniform(0, math.tau)),
                    is_accent=bool(rng.random() > 0.35),
                )
            )

        # Constellation nodes for friendship motif
        self.nodes = [
            (
                float(rng.uniform(90, W - 90)),
                float(rng.uniform(180, H - 220)),
                float(rng.uniform(0.3, 0.9)),
                float(rng.uniform(0, math.tau)),
            )
            for _ in range(14)
        ]

        # Pre-render static chrome (category pill badge & bottom handle)
        self.badge_layer = self._render_badge_layer()
        self.card_layers = [
            self._render_scene_card(seg, i) for i, seg in enumerate(segments)
        ]
        self.body_indices = [i for i, s in enumerate(segments) if s.kind == "body"]
        self.total_body = max(1, len(self.body_indices))

    def _render_badge_layer(self) -> Image.Image:
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        label = self.theme.label_kn
        bbox = draw.textbbox((0, 0), label, font=self.font_badge)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pad_x, pad_y = 44, 20
        pw = tw + pad_x * 2 + 26
        ph = th + pad_y * 2
        x0 = (W - pw) // 2
        y0 = 148
        # Frosted pill background
        draw.rounded_rectangle(
            [x0, y0, x0 + pw, y0 + ph],
            radius=ph // 2,
            fill=(15, 18, 30, 150),
            outline=(*self.theme.accent, 210),
            width=3,
        )
        # Glowing indicator dot
        dot_r = 9
        dot_cx = x0 + 36
        dot_cy = y0 + ph // 2
        draw.ellipse(
            [dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r],
            fill=(*self.theme.accent, 255),
        )
        draw.text(
            (dot_cx + 22, y0 + pad_y - bbox[1]),
            label,
            font=self.font_badge,
            fill=(255, 255, 255, 248),
        )

        # Bottom subtle handle watermark (safe above Reels UI)
        if self.handle:
            hb = draw.textbbox((0, 0), self.handle, font=self.font_handle)
            hw = hb[2] - hb[0]
            draw.text(
                ((W - hw) // 2, 1690),
                self.handle,
                font=self.font_handle,
                fill=(*self.theme.accent_soft, 195),
            )
        return layer

    def _draw_centered_multiline(
        self,
        draw: ImageDraw.ImageDraw,
        lines: List[str],
        font: ImageFont.FreeTypeFont,
        center_x: int,
        start_y: int,
        line_gap: int,
        fill: Tuple[int, int, int, int],
        shadow: bool = True,
    ) -> int:
        y = start_y
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
            tx = center_x - tw // 2
            ty = y - bbox[1]
            if shadow:
                draw.text((tx + 3, ty + 5), line, font=font, fill=(0, 0, 0, 155))
            draw.text((tx, ty), line, font=font, fill=fill)
            y += max(th, int(font.size * 1.15)) + line_gap
        return y

    def _measure_multiline_height(
        self, draw: ImageDraw.ImageDraw, lines: List[str], font: ImageFont.FreeTypeFont, line_gap: int
    ) -> int:
        total = 0
        for i, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font)
            th = bbox[3] - bbox[1]
            total += max(th, int(font.size * 1.15))
            if i < len(lines) - 1:
                total += line_gap
        return total

    def _render_scene_card(self, seg: TimedSegment, idx: int) -> Image.Image:
        """Pre-render a crisp glassmorphic Kannada story card centered on the frame."""
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        cx = W // 2
        cy = 890  # Visually balanced center inside Instagram Reels safe zone
        card_w = 900
        inner_w = card_w - 110

        if seg.kind == "title":
            # Dramatic open hook card with generous padding & glowing accent bar
            title_lines = _wrap_text(draw, seg.text_kn, self.font_title, 800)
            block_h = self._measure_multiline_height(draw, title_lines, self.font_title, 26)
            sub_h = 62 if self.story.hook_en else 0
            top_y = cy - (block_h + sub_h + 70) // 2

            # Soft outer glow behind title area
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            gd.rounded_rectangle(
                [54, top_y - 78, W - 54, top_y + block_h + sub_h + 118],
                radius=52,
                fill=(10, 12, 24, 122),
                outline=(*self.theme.accent, 145),
                width=3,
            )
            layer = Image.alpha_composite(layer, glow)
            draw = ImageDraw.Draw(layer)

            # Ornamental glowing top bar
            draw.rounded_rectangle(
                [cx - 85, top_y - 26, cx + 85, top_y - 14],
                radius=6,
                fill=(*self.theme.accent, 255),
            )
            end_y = self._draw_centered_multiline(
                draw, title_lines, self.font_title, cx, top_y + 18, 26, (255, 255, 255, 255)
            )
            # Accent divider line
            draw.rounded_rectangle(
                [cx - 120, end_y + 18, cx + 120, end_y + 24],
                radius=3,
                fill=(*self.theme.glow_primary, 220),
            )
            if self.story.hook_en:
                eb = draw.textbbox((0, 0), self.story.hook_en.upper(), font=self.font_subtitle_en)
                ew = eb[2] - eb[0]
                draw.text(
                    (cx - ew // 2, end_y + 52),
                    self.story.hook_en.upper(),
                    font=self.font_subtitle_en,
                    fill=(*self.theme.accent_soft, 235),
                )
            return layer

        if seg.kind == "body":
            lines = _wrap_text(draw, seg.text_kn, self.font_body, inner_w)
            text_h = self._measure_multiline_height(draw, lines, self.font_body, 28)
            card_h = max(390, text_h + 210)
            x0, x1 = cx - card_w // 2, cx + card_w // 2
            y0, y1 = cy - card_h // 2, cy + card_h // 2

            # Soft drop shadow
            shadow_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shadow_img)
            sd.rounded_rectangle([x0 + 8, y0 + 18, x1 + 8, y1 + 18], radius=46, fill=(0, 0, 0, 120))
            shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(radius=18))
            layer = Image.alpha_composite(layer, shadow_img)
            draw = ImageDraw.Draw(layer)

            # Glassmorphic card
            draw.rounded_rectangle(
                [x0, y0, x1, y1],
                radius=46,
                fill=(12, 16, 28, 178),
                outline=(*self.theme.accent, 190),
                width=3,
            )
            # Subtle inner highlight line at top of card
            draw.rounded_rectangle(
                [x0 + 60, y0 + 4, x1 - 60, y0 + 9],
                radius=3,
                fill=(255, 255, 255, 110),
            )

            # Small body step badge (e.g., 01 / 05)
            body_pos = sum(1 for s in self.segments[: idx + 1] if s.kind == "body")
            num_txt = f"{body_pos:02d} / {len([s for s in self.segments if s.kind == 'body']):02d}"
            nb = draw.textbbox((0, 0), num_txt, font=self.font_scene_num)
            nw = nb[2] - nb[0]
            nh = nb[3] - nb[1]
            py0, py1 = y0 + 34, y0 + 82
            draw.rounded_rectangle(
                [cx - nw // 2 - 24, py0, cx + nw // 2 + 24, py1],
                radius=(py1 - py0) // 2,
                fill=(*self.theme.accent, 42),
                outline=(*self.theme.accent, 160),
                width=2,
            )
            draw.text(
                (cx - nw // 2, py0 + (py1 - py0 - nh) // 2 - nb[1]),
                num_txt,
                font=self.font_scene_num,
                fill=(*self.theme.accent_soft, 245),
            )

            # Story line centered inside card
            text_start_y = y0 + 110 + (card_h - 150 - text_h) // 2
            self._draw_centered_multiline(
                draw, lines, self.font_body, cx, text_start_y, 28, (255, 255, 255, 255)
            )
            return layer

        if seg.kind == "moral":
            lines = _wrap_text(draw, seg.text_kn, self.font_moral, inner_w)
            text_h = self._measure_multiline_height(draw, lines, self.font_moral, 26)
            card_h = max(420, text_h + 235)
            x0, x1 = cx - card_w // 2, cx + card_w // 2
            y0, y1 = cy - card_h // 2, cy + card_h // 2

            shadow_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(shadow_img)
            sd.rounded_rectangle([x0 + 6, y0 + 16, x1 + 6, y1 + 16], radius=48, fill=(*self.theme.accent, 80))
            shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(radius=24))
            layer = Image.alpha_composite(layer, shadow_img)
            draw = ImageDraw.Draw(layer)

            draw.rounded_rectangle(
                [x0, y0, x1, y1],
                radius=48,
                fill=(18, 16, 28, 200),
                outline=(*self.theme.accent, 245),
                width=4,
            )
            label = "ಜೀವನದ ಸಂದೇಶ"
            lb = draw.textbbox((0, 0), label, font=self.font_small_kn)
            lw = lb[2] - lb[0]
            draw.rounded_rectangle(
                [cx - lw // 2 - 30, y0 + 36, cx + lw // 2 + 30, y0 + 96],
                radius=30,
                fill=(*self.theme.accent, 240),
            )
            draw.text(
                (cx - lw // 2, y0 + 49 - lb[1]),
                label,
                font=self.font_small_kn,
                fill=(16, 16, 26, 255),
            )
            text_start_y = y0 + 130 + (card_h - 175 - text_h) // 2
            self._draw_centered_multiline(
                draw, lines, self.font_moral, cx, text_start_y, 26, (*self.theme.accent_soft, 255)
            )
            return layer

        # CTA closing card
        card_h = 460
        x0, x1 = cx - card_w // 2, cx + card_w // 2
        y0, y1 = cy - card_h // 2, cy + card_h // 2
        draw.rounded_rectangle(
            [x0, y0, x1, y1],
            radius=50,
            fill=(14, 18, 32, 195),
            outline=(*self.theme.accent, 230),
            width=4,
        )
        cta_lines = _wrap_text(draw, "ಈ ಮಾತು ಇಷ್ಟವಾದರೆ", self.font_cta_title, inner_w)
        end_y = self._draw_centered_multiline(
            draw, cta_lines, self.font_cta_title, cx, y0 + 78, 16, (255, 255, 255, 255)
        )
        sub_txt = self.theme.cta_action
        sb = draw.textbbox((0, 0), sub_txt, font=self.font_cta_sub)
        sw = sb[2] - sb[0]
        pill_y0 = end_y + 38
        pad_px = min(44, max(24, (card_w - 60 - sw) // 2))
        draw.rounded_rectangle(
            [cx - sw // 2 - pad_px, pill_y0, cx + sw // 2 + pad_px, pill_y0 + 88],
            radius=44,
            fill=(*self.theme.accent, 245),
        )
        draw.text(
            (cx - sw // 2, pill_y0 + 23),
            sub_txt,
            font=self.font_cta_sub,
            fill=(15, 16, 26, 255),
        )
        daily_txt = "ಪ್ರತಿದಿನ ಹೊಸ ಕನ್ನಡ ಕಥೆಗಳಿಗಾಗಿ"
        db = draw.textbbox((0, 0), daily_txt, font=self.font_small_kn)
        dw = db[2] - db[0]
        draw.text(
            (cx - dw // 2, pill_y0 + 128 - db[1]),
            daily_txt,
            font=self.font_small_kn,
            fill=(*self.theme.accent_soft, 235),
        )
        return layer

    def _draw_motif(self, draw: ImageDraw.ImageDraw, t: float, progress: float) -> None:
        """Draw subtle animated category-specific background vector artwork."""
        motif = self.theme.motif
        acc = self.theme.accent
        p1 = self.theme.glow_primary
        p2 = self.theme.glow_secondary

        if motif == "sunrise":
            # Gently rising glowing sun rays & subtle mountain ridge
            sun_x, sun_y = W // 2, int(1460 - 110 * math.sin(min(1.0, progress) * math.pi * 0.5))
            for i in range(14):
                ang = (i / 14.0) * math.pi - math.pi + 0.08 * math.sin(t * 0.4 + i)
                ray_len = 760 + 80 * math.sin(t * 0.9 + i * 1.2)
                x2 = sun_x + math.cos(ang) * ray_len
                y2 = sun_y + math.sin(ang) * ray_len
                draw.line([(sun_x, sun_y), (x2, y2)], fill=(*p1, 24), width=18)
            for r, a in [(280, 18), (200, 32), (130, 56)]:
                pulse = int(r + 12 * math.sin(t * 1.3))
                draw.ellipse([sun_x - pulse, sun_y - pulse, sun_x + pulse, sun_y + pulse], fill=(*acc, a))
            # Mountain silhouettes
            pts1 = [(0, H), (0, 1540), (220, 1390), (480, 1500), (760, 1340), (1080, 1480), (1080, H)]
            draw.polygon(pts1, fill=(18, 12, 34, 135))
            pts2 = [(0, H), (0, 1610), (310, 1470), (630, 1580), (920, 1450), (1080, 1550), (1080, H)]
            draw.polygon(pts2, fill=(10, 8, 22, 170))

        elif motif == "growth":
            # Subtle blueprint perspective grid + animated rising bar chart
            for gx in range(0, W + 1, 90):
                draw.line([(gx, 1180), (gx, H)], fill=(*p1, 18), width=2)
            for gy in range(1180, H, 90):
                draw.line([(0, gy), (W, gy)], fill=(*p1, 18), width=2)
            bars = 7
            bar_w = 88
            gap = 42
            total_w = bars * bar_w + (bars - 1) * gap
            start_x = (W - total_w) // 2
            trend_pts = []
            for i in range(bars):
                target_h = 110 + i * 62
                anim_h = int(target_h * _ease_out_cubic(progress * 1.35 - i * 0.08))
                anim_h += int(10 * math.sin(t * 2.0 + i * 0.7))
                anim_h = max(24, anim_h)
                bx0 = start_x + i * (bar_w + gap)
                by0 = 1620 - anim_h
                draw.rounded_rectangle(
                    [bx0, by0, bx0 + bar_w, 1620],
                    radius=14,
                    fill=(*p1, 42),
                    outline=(*acc, 105),
                    width=2,
                )
                trend_pts.append((bx0 + bar_w // 2, by0 - 24))
            if len(trend_pts) >= 2:
                draw.line(trend_pts, fill=(*acc, 155), width=5)
                for tx, ty in trend_pts:
                    draw.ellipse([tx - 9, ty - 9, tx + 9, ty + 9], fill=(*acc, 210))

        elif motif == "hearts":
            # Softly floating translucent hearts & concentric ripples
            for k in range(3):
                rad = int(((t * 65 + k * 190) % 560) + 90)
                alpha = int(max(0, 48 * (1.0 - rad / 650.0)))
                draw.ellipse([W // 2 - rad, 900 - rad, W // 2 + rad, 900 + rad], outline=(*acc, alpha), width=3)
            for i in range(11):
                hx = (i * 107 + 70 + 36 * math.sin(t * 0.8 + i * 1.3)) % W
                hy = H - ((t * (28 + (i % 4) * 11) + i * 190) % (H + 200))
                size = 24 + (i % 3) * 14
                alpha = 46 + (i % 3) * 18
                self._draw_heart(draw, hx, hy, size, (*p1, alpha))

        elif motif == "constellation":
            # Luminous floating friendship network
            pts = []
            for nx, ny, spd, ph in self.nodes:
                px = nx + 34 * math.sin(t * spd + ph)
                py = ny + 28 * math.cos(t * spd * 0.85 + ph)
                pts.append((px, py))
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
                    if d < 320:
                        alpha = int(68 * (1.0 - d / 320.0))
                        draw.line([pts[i], pts[j]], fill=(*acc, alpha), width=2)
            for i, (px, py) in enumerate(pts):
                r = 7 + 2 * math.sin(t * 1.8 + i)
                draw.ellipse([px - r * 2.2, py - r * 2.2, px + r * 2.2, py + r * 2.2], fill=(*p1, 30))
                draw.ellipse([px - r, py - r, px + r, py + r], fill=(*acc, 195))

        elif motif == "coins":
            # Ascending glowing golden rings & upward wealth curve for Money / Side Hustle
            pts = []
            for i in range(9):
                cx = 100 + i * 110
                cy = int(1560 - (i * 42) - 24 * math.sin(t * 1.4 + i * 0.6))
                pts.append((cx, cy))
            draw.line(pts, fill=(*acc, 120), width=5)
            for i in range(9):
                ox = (110 + i * 118 + 24 * math.sin(t * 0.7 + i)) % W
                oy = H - ((t * (32 + (i % 3) * 14) + i * 210) % (H + 180))
                r = 22 + (i % 3) * 10
                draw.ellipse([ox - r, oy - r, ox + r, oy + r], fill=(*p1, 34), outline=(*acc, 120), width=3)
                draw.ellipse([ox - r // 2, oy - r // 2, ox + r // 2, oy + r // 2], outline=(*p2, 90), width=2)

        elif motif == "halo":
            # Warm glowing protective concentric halo arcs for Mother / Family
            hx, hy = W // 2, 1380
            for r, a in [(310, 14), (240, 22), (175, 36), (115, 58)]:
                rr = int(r + 12 * math.sin(t * 1.2 + r * 0.01))
                draw.ellipse([hx - rr, hy - rr, hx + rr, hy + rr], fill=(*p1, a))
            for k in range(3):
                rad = int(((t * 48 + k * 140) % 420) + 120)
                alpha = int(max(0, 52 * (1.0 - rad / 540.0)))
                draw.arc([hx - rad, hy - rad, hx + rad, hy + rad], start=190, end=350, fill=(*acc, alpha), width=4)
            self._draw_heart(draw, hx, hy - 8, 44 + 4 * math.sin(t * 1.8), (*p2, 115))

        elif motif == "crown":
            # Rising luminous geometric peak / crown for Self-Respect & Attitude
            cx, by = W // 2, 1480
            # Soft radial aura FIRST so it never overwrites the crown in ImageDraw
            for r, a in [(280, 16), (190, 26)]:
                draw.ellipse([cx - r, by - 95 - r, cx + r, by - 95 + r], fill=(*p1, a))
            pulse = 10 * math.sin(t * 1.6)
            crown_pts = [
                (cx - 210, by),
                (cx - 170, by - 145 - pulse),
                (cx - 80, by - 65),
                (cx, by - 195 - pulse * 1.2),
                (cx + 80, by - 65),
                (cx + 170, by - 145 - pulse),
                (cx + 210, by),
            ]
            draw.polygon(crown_pts, fill=(*p1, 52), outline=(*acc, 190), width=5)
            for px, py in [crown_pts[1], crown_pts[3], crown_pts[5]]:
                draw.ellipse([px - 10, py - 10, px + 10, py + 10], fill=(*acc, 240))

        else:  # "lantern"
            lx = W // 2 + int(22 * math.sin(t * 0.7))
            ly = 1435 + int(10 * math.cos(t * 1.1))
            for r, a in [(240, 16), (165, 28), (105, 48), (58, 86)]:
                rr = int(r + 10 * math.sin(t * 2.6 + r * 0.02))
                draw.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], fill=(*p1, a))
            # Soft flame teardrop
            draw.polygon([(lx, ly - 54), (lx - 24, ly + 8), (lx, ly + 26), (lx + 24, ly + 8)], fill=(*acc, 190))
            draw.ellipse([lx - 10, ly - 10, lx + 10, ly + 10], fill=(255, 250, 220, 235))
            # Lamp base
            draw.pieslice([lx - 66, ly + 18, lx + 66, ly + 88], start=0, end=180, fill=(*p2, 110))

    @staticmethod
    def _draw_heart(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, color: Tuple[int, int, int, int]) -> None:
        pts = []
        for deg in range(0, 360, 12):
            a = math.radians(deg)
            x = cx + size * (16 * math.sin(a) ** 3) / 16.0
            y = cy - size * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16.0
            pts.append((x, y))
        draw.polygon(pts, fill=color)

    def _draw_particles(self, draw: ImageDraw.ImageDraw, t: float) -> None:
        for p in self.particles:
            px = (p.x + p.vx * t + 18 * math.sin(t * 0.9 + p.phase)) % W
            py = (p.y + p.vy * t) % H
            twinkle = 0.55 + 0.45 * math.sin(t * 2.4 + p.phase)
            a = int(255 * p.alpha * twinkle)
            r = p.size
            col = self.theme.accent if p.is_accent else (255, 255, 255)
            draw.ellipse([px - r, py - r, px + r, py + r], fill=(*col, a))

    def _draw_progress_bar(self, draw: ImageDraw.ImageDraw, t: float) -> None:
        """Segmented Instagram-Stories-style top progress bar."""
        n = len(self.segments)
        margin_x = 58
        gap = 10
        y0, y1 = 88, 97
        seg_w = (W - 2 * margin_x - gap * (n - 1)) / n
        for i, seg in enumerate(self.segments):
            sx0 = int(margin_x + i * (seg_w + gap))
            sx1 = int(sx0 + seg_w)
            draw.rounded_rectangle([sx0, y0, sx1, y1], radius=5, fill=(255, 255, 255, 65))
            if t >= seg.end:
                draw.rounded_rectangle([sx0, y0, sx1, y1], radius=5, fill=(*self.theme.accent, 245))
            elif t > seg.start:
                frac = (t - seg.start) / max(0.01, seg.duration)
                fx1 = int(sx0 + max(8, seg_w * frac))
                draw.rounded_rectangle([sx0, y0, fx1, y1], radius=5, fill=(*self.theme.accent, 245))

    def _draw_waveform(self, draw: ImageDraw.ImageDraw, t: float, amp: float) -> None:
        """Sleek audio-reactive equalizer bars near the bottom safe zone."""
        n_bars = 24
        bar_w = 10
        gap = 14
        total_w = n_bars * bar_w + (n_bars - 1) * gap
        start_x = (W - total_w) // 2
        center_y = 1580
        for i in range(n_bars):
            center_weight = 1.0 - abs(i - (n_bars - 1) / 2.0) / (n_bars / 2.0)
            wave_mod = 0.55 + 0.45 * math.sin(t * 7.5 + i * 0.55)
            h = 10 + int((amp * 76 + 16) * (0.35 + 0.65 * center_weight) * wave_mod)
            x0 = start_x + i * (bar_w + gap)
            alpha = int(130 + 115 * center_weight)
            draw.rounded_rectangle(
                [x0, center_y - h // 2, x0 + bar_w, center_y + h // 2],
                radius=bar_w // 2,
                fill=(*self.theme.accent, alpha),
            )

    def _active_segment_index(self, t: float) -> int:
        for i, seg in enumerate(self.segments):
            if seg.start <= t < seg.end:
                return i
        return len(self.segments) - 1

    def render_frame(self, t: float, total_duration: float, amp: float) -> Image.Image:
        progress = t / max(0.01, total_duration)

        # 1. Animated aurora gradient base (add glow cleanly via numpy/Pillow screen-like blend)
        glow = _build_aurora_glow(self.theme, t)
        base_np = self.base_grad_arr.astype(np.uint16)
        glow_np = np.asarray(glow, dtype=np.uint16)
        frame_np = np.clip(base_np + glow_np, 0, 255).astype(np.uint8)
        frame = Image.fromarray(frame_np, mode="RGB").convert("RGBA")

        # 2. Vector motif + drifting bokeh particles + top progress bar + waveform
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        self._draw_motif(odraw, t, progress)
        self._draw_particles(odraw, t)
        self._draw_progress_bar(odraw, t)
        self._draw_waveform(odraw, t, amp)
        frame = Image.alpha_composite(frame, overlay)

        # 3. Category pill badge & watermark
        frame = Image.alpha_composite(frame, self.badge_layer)

        # 4. Active Kannada story card with smooth cubic fade + slide-up animation
        idx = self._active_segment_index(t)
        seg = self.segments[idx]
        local_t = t - seg.start
        rem_t = seg.end - t
        in_dur = 0.30
        out_dur = 0.22

        if local_t < in_dur:
            e = _ease_out_cubic(local_t / in_dur)
            alpha = e
            dy = int((1.0 - e) * 68)
        elif rem_t < out_dur:
            e = _ease_in_cubic(1.0 - rem_t / out_dur)
            alpha = 1.0 - e
            dy = int(-e * 34)
        else:
            alpha = 1.0
            dy = int(6 * math.sin(local_t * 1.4))  # gentle alive float

        card = self.card_layers[idx]
        if alpha < 0.995:
            r, g, b, a = card.split()
            a = a.point(lambda px: int(px * alpha))
            card = Image.merge("RGBA", (r, g, b, a))

        if dy != 0:
            shifted = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            shifted.paste(card, (0, dy))
            card = shifted

        frame = Image.alpha_composite(frame, card)

        # Fade-in from black (first 0.35s) & fade-out to black (last 0.45s)
        rgb = frame.convert("RGB")
        if t < 0.35:
            arr = (np.asarray(rgb, dtype=np.float32) * (t / 0.35)).astype(np.uint8)
            rgb = Image.fromarray(arr, mode="RGB")
        elif total_duration - t < 0.45:
            fac = max(0.0, (total_duration - t) / 0.45)
            arr = (np.asarray(rgb, dtype=np.float32) * fac).astype(np.uint8)
            rgb = Image.fromarray(arr, mode="RGB")
        return rgb

    def render_video(
        self,
        mixed_audio_m4a: Path,
        amp_env: np.ndarray,
        total_duration: float,
        out_mp4: Path,
        cover_jpg: Path | None = None,
        fps: int = VIDEO_FPS,
    ) -> Path:
        """Stream frames directly to ffmpeg stdin and mux with mixed Kannada audio."""
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        n_frames = max(1, int(math.ceil(total_duration * fps)))
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-i",
            str(mixed_audio_m4a),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-c:a",
            "copy",
            "-shortest",
            str(out_mp4),
        ]
        print(f"[video] Rendering {n_frames} frames ({total_duration:.2f}s @ {fps}fps) -> {out_mp4.name}")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        cover_frame_idx = min(n_frames - 1, int(min(1.5, self.segments[0].duration * 0.55) * fps))

        try:
            for f_idx in range(n_frames):
                t = f_idx / fps
                amp = float(amp_env[f_idx]) if f_idx < len(amp_env) else 0.25
                img = self.render_frame(t, total_duration, amp)
                proc.stdin.write(img.tobytes())
                if cover_jpg is not None and f_idx == cover_frame_idx:
                    cover_jpg.parent.mkdir(parents=True, exist_ok=True)
                    img.save(cover_jpg, quality=92)
                if (f_idx + 1) % (fps * 5) == 0 or f_idx + 1 == n_frames:
                    pct = (f_idx + 1) * 100.0 / n_frames
                    print(f"[video] Progress: {f_idx + 1}/{n_frames} frames ({pct:.0f}%)")
        finally:
            proc.stdin.close()
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"ffmpeg encoding failed with exit code {ret}")

        size_mb = out_mp4.stat().st_size / (1024 * 1024)
        print(f"[video] Done! Saved {out_mp4} ({size_mb:.2f} MB)")
        return out_mp4
