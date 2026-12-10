#!/usr/bin/env python3
"""
ASTRAL AGE — pilot video generator (make.fun bounty
u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c).

Everything here is original and procedural: nebula skies, chrome geometry,
glowing sigils, a hooded traveller and a synth-pad score are all generated
from code on this machine — no stock footage, music, images or borrowed art.

Output: video.mp4 — vertical 720x1280, 30 fps, 54 s, H.264 + AAC.
Structure: 8 shots of 6.75 s. The hooded traveller opens the film on a
chrome ridge under a ringed planet and is back in the same framing, turning
toward the viewer, in the final shot.

Run:  python3 generate_video.py
"""
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
FPS = 30
SHOT_LEN = 6.75
N_SHOTS = 8
DURATION = SHOT_LEN * N_SHOTS          # 54.0 s
N_FRAMES = int(DURATION * FPS)         # 1620
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "video.mp4")
AUDIO_WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_audio.wav")

rng = random.Random(1987)
np_rng = np.random.default_rng(1987)

# ---------------------------------------------------------------- palette
INDIGO = (16, 10, 46)
VIOLET = (88, 40, 160)
MAGENTA = (214, 74, 178)
PINK = (255, 140, 210)
TEAL = (64, 224, 208)
CYAN = (120, 220, 255)
GOLD = (255, 214, 122)
CREAM = (255, 240, 214)
CHROME_HI = (235, 245, 255)
CHROME_LO = (140, 160, 200)

FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


# ---------------------------------------------------------------- helpers
def smooth_field(seed, gw=14, gh=24, blur=9.0):
    """Low-res random field upscaled smooth — the airbrushed nebula base."""
    r = np.random.default_rng(seed)
    small = r.random((gh, gw)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), "L")
    img = img.resize((W, H), Image.BICUBIC)
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(img, dtype=np.float32) / 255.0


def make_nebula(seed, tint):
    """Return a uint8 RGB nebula backdrop. tint picks the colour story."""
    f1 = smooth_field(seed + 1)
    f2 = smooth_field(seed + 2)
    f3 = smooth_field(seed + 3)
    base = np.zeros((H, W, 3), np.float32)
    deep = np.array(INDIGO, np.float32)
    for y in range(3):
        base[:, :, y] = deep[y]
    # three coloured cloud masses, each driven by its own field
    clouds = [
        (f1, np.array(tint[0], np.float32), 0.62),
        (f2, np.array(tint[1], np.float32), 0.55),
        (f3, np.array(tint[2], np.float32), 0.48),
    ]
    for f, col, wgt in clouds:
        w = (f ** 2.0)[:, :, None] * wgt
        base += w * col[None, None, :]
    # vertical gradient: darker at the very top, glow band low in the frame
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    base *= (0.80 + 0.30 * yy)
    base += (np.exp(-((yy - 0.72) ** 2) / 0.02) * 18.0)
    return np.clip(base, 0, 255).astype(np.uint8)


def make_stars(seed, count, bright=1.0):
    """Star layer as an RGBA image (stars only, transparent elsewhere)."""
    r = random.Random(seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x = r.uniform(0, W)
        y = r.uniform(0, H)
        s = r.random()
        rad = 1.0 if s < 0.75 else (1.8 if s < 0.95 else 2.6)
        a = int(r.uniform(90, 255) * bright)
        col = r.choice([(255, 255, 255), (210, 235, 255), (255, 225, 240),
                        (200, 240, 255), (255, 240, 200)])
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col + (a,))
        if s > 0.93:  # cross sparkle on the brightest stars
            L = rad * 4.5
            d.line([x - L, y, x + L, y], fill=col + (a // 2,), width=1)
            d.line([x, y - L, x, y + L], fill=col + (a // 2,), width=1)
    return layer


def glow_sprite(size, colour, inner=255):
    """Soft radial glow disc, RGBA."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2.0
    for i in range(size // 2, 0, -1):
        t = i / (size / 2.0)
        a = int(inner * (1 - t) ** 2.2)
        d.ellipse([c - i, c - i, c + i, c + i], fill=colour + (a,))
    return img


def paste_glow(frame, sprite, cx, cy, scale=1.0, alpha=1.0):
    s = int(sprite.width * scale)
    if s <= 0:
        return
    sp = sprite.resize((s, s), Image.LANCZOS)
    if alpha < 1.0:
        a = sp.split()[3].point(lambda v: int(v * alpha))
        sp.putalpha(a)
    frame.alpha_composite(sp, (int(cx - s / 2), int(cy - s / 2)))


def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx / W - 0.5) * 2
    dy = (yy / H - 0.5) * 2
    dist = np.sqrt(dx * dx + dy * dy)
    v = np.clip(1.0 - 0.32 * np.maximum(0, dist - 0.55) ** 1.5, 0, 1)
    return (v * 255).astype(np.uint8)


VIGNETTE = vignette()
GRAIN = (np_rng.normal(0, 5.0, (H, W, 1))).astype(np.float32)


def grade(arr):
    """Vignette + faint grain, keep in uint8."""
    f = arr.astype(np.float32)
    f *= (VIGNETTE[:, :, None] / 255.0)
    f += GRAIN
    return np.clip(f, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- planet
def make_planet(size, base_col, rim_col):
    """Ringed planet sprite (RGBA), painted once, pasted per frame.
    The ring is drawn in two halves: back half behind the sphere,
    front half in front of it."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2.0
    r = size * 0.30
    ring_box = lambda rr: [c - r * rr, c - r * 0.30, c + r * rr, c + r * 0.30]
    # back half of the rings (upper arcs, behind the sphere)
    for rr, a, wdt in [(1.50, 120, 5), (1.72, 90, 4), (1.92, 60, 4), (2.08, 36, 3)]:
        d.arc(ring_box(rr), start=180, end=360, fill=rim_col + (a,), width=wdt)
    # sphere: smooth radial shading, light from the upper left
    for i in range(int(r * 2), 0, -1):
        t = i / (r * 2)
        shade = 0.42 + 0.58 * (1 - t) ** 1.4
        col = tuple(min(255, int(base_col[k] * shade * 1.15)) for k in range(3))
        d.ellipse([c - i / 2, c - i / 2, c + i / 2, c + i / 2], fill=col + (255,))
    # subtle horizontal bands
    for k in range(4):
        y0 = c - r * 0.62 + k * r * 0.42
        d.ellipse([c - r * 0.96, y0 - 2.5, c + r * 0.96, y0 + 2.5],
                  fill=tuple(min(255, int(v * 1.3)) for v in base_col[:3]) + (46,))
    # terminator: soft shadow on the lower right
    sh = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.ellipse([c - r * 0.25, c - r * 0.9, c + r * 1.35, c + r * 1.15],
               fill=(6, 4, 20, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(size * 0.03))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    # front half of the rings (lower arcs, in front of the sphere)
    for rr, a, wdt in [(1.50, 150, 5), (1.72, 115, 4), (1.92, 78, 4), (2.08, 48, 3)]:
        d.arc(ring_box(rr), start=0, end=180, fill=rim_col + (a,), width=wdt)
    # rim light on the upper-left limb
    d.arc([c - r, c - r, c + r, c + r], start=115, end=245,
          fill=rim_col + (220,), width=4)
    return img


# ---------------------------------------------------------------- chrome geometry
def icosa_edges():
    t = (1.0 + math.sqrt(5.0)) / 2.0
    verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
             (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    n = math.sqrt(1 + t * t)
    verts = [(x / n, y / n, z / n) for x, y, z in verts]
    edges = set()
    for i, a in enumerate(verts):
        dists = sorted(((sum((a[k] - b[k]) ** 2 for k in range(3)), j)
                        for j, b in enumerate(verts) if j != i))
        for _, j in dists[:5]:
            edges.add(tuple(sorted((i, j))))
    return verts, sorted(edges)


ICOSA_VERTS, ICOSA_EDGES = icosa_edges()


def draw_polyhedron(d, cx, cy, R, t, colour_a, colour_b):
    """Rotating chrome icosahedron wireframe."""
    ay, ax = t * 0.45, t * 0.30
    cy_, sy_ = math.cos(ay), math.sin(ay)
    cx_, sx_ = math.cos(ax), math.sin(ax)
    pts = []
    for x, y, z in ICOSA_VERTS:
        x1 = x * cy_ + z * sy_
        z1 = -x * sy_ + z * cy_
        y1 = y * cx_ - z1 * sx_
        z2 = y * sx_ + z1 * cx_
        pts.append((cx + x1 * R, cy + y1 * R, z2))
    for i, j in ICOSA_EDGES:
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[j]
        depth = (z1 + z2) / 2.0
        f = (depth + 1) / 2.0
        col = tuple(int(colour_a[k] + (colour_b[k] - colour_a[k]) * f)
                    for k in range(3))
        d.line([x1, y1, x2, y2], fill=col + (235,), width=3)
        d.line([x1, y1, x2, y2], fill=(255, 255, 255, 200), width=1)
    for x, y, z in pts:
        r = 4 + 3 * (z + 1) / 2
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=(255, 255, 255, 220))


# ---------------------------------------------------------------- sigils
def draw_sigil(d, cx, cy, R, rot, colour, alpha=255):
    """Concentric glowing rings, radial ticks and arc glyphs."""
    for rr, wdt in [(1.00, 4), (0.82, 2), (0.60, 3), (0.34, 2)]:
        d.ellipse([cx - R * rr, cy - R * rr, cx + R * rr, cy + R * rr],
                  outline=colour + (alpha,), width=wdt)
    for k in range(16):
        a = rot + k * math.pi / 8
        x1 = cx + math.cos(a) * R * 0.86
        y1 = cy + math.sin(a) * R * 0.86
        x2 = cx + math.cos(a) * R * 0.98
        y2 = cy + math.sin(a) * R * 0.98
        d.line([x1, y1, x2, y2], fill=colour + (alpha,), width=3)
    for k in range(6):
        a0 = rot * 1.7 + k * math.pi / 3
        d.arc([cx - R * 0.48, cy - R * 0.48, cx + R * 0.48, cy + R * 0.48],
              start=math.degrees(a0), end=math.degrees(a0) + 42,
              fill=colour + (alpha,), width=3)
    # inner star
    for k in range(5):
        a = rot * -1.3 + k * 2 * math.pi / 5 - math.pi / 2
        x1 = cx + math.cos(a) * R * 0.26
        y1 = cy + math.sin(a) * R * 0.26
        a2 = a + 4 * math.pi / 5
        x2 = cx + math.cos(a2) * R * 0.26
        y2 = cy + math.sin(a2) * R * 0.26
        d.line([x1, y1, x2, y2], fill=colour + (alpha,), width=2)


def sigil_layer(cx, cy, R, rot, colour, glow=18):
    """Sigil on its own layer, blurred once for the glow, then sharp on top."""
    pad = int(R + glow * 3)
    lay = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    draw_sigil(d, pad, pad, R, rot, colour)
    blur = lay.filter(ImageFilter.GaussianBlur(glow))
    out = Image.alpha_composite(blur, lay)
    return out, (int(cx - pad), int(cy - pad))


# ---------------------------------------------------------------- the traveller
def draw_traveller(d, cx, ground, h, t, pose="stand", rim=CYAN, sway=0.0):
    """Hooded traveller silhouette. h = total height in px. Returns head pos."""
    bob = math.sin(t * 2.2) * h * 0.008 if pose == "walk" else 0.0
    ground -= bob
    flare = 1.0 + 0.10 * math.sin(t * 1.8 + sway) if pose == "walk" else 1.0
    w_sh = h * 0.115
    w_base = h * 0.30 * flare
    y_head = ground - h
    # cloak: curved sides approximated with many points
    left, right = [], []
    for i in range(13):
        f = i / 12.0
        y = ground - h * 0.28 - f * h * 0.60
        half = w_base + (w_sh - w_base) * (f ** 1.6)
        left.append((cx - half, y))
        right.append((cx + half, y))
    cloak = ([(cx - w_base, ground)] + left + right[::-1]
             + [(cx + w_base, ground)])
    body = (12, 8, 30, 255)
    d.polygon(cloak, fill=body)
    # hood: rounded peak over a dark face
    hx, hy = cx, y_head + h * 0.10
    hr = h * 0.085
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=body)
    d.polygon([(hx - hr * 1.05, hy - hr * 0.1), (hx + hr * 1.05, hy - hr * 0.1),
               (hx, hy - hr * 1.9)], fill=body)
    # face shadow with two faint glowing eyes
    d.ellipse([hx - hr * 0.62, hy - hr * 0.45, hx + hr * 0.62, hy + hr * 0.55],
              fill=(2, 2, 8, 255))
    er = max(1.5, h * 0.006)
    for ex in (-hr * 0.26, hr * 0.26):
        d.ellipse([hx + ex - er, hy - er, hx + ex + er, hy + er],
                  fill=(170, 240, 255, 235))
    # staff with glowing orb
    sx = cx + h * 0.21
    d.line([sx, ground - h * 0.06, sx + h * 0.02, ground - h * 0.92],
           fill=(30, 22, 52, 255), width=max(3, int(h * 0.012)))
    ox, oy = sx + h * 0.02, ground - h * 0.95
    orad = max(6, h * 0.032)
    d.ellipse([ox - orad, oy - orad, ox + orad, oy + orad],
              fill=(225, 250, 255, 255))
    d.ellipse([ox - orad * 0.55, oy - orad * 0.55, ox + orad * 0.55, oy + orad * 0.55],
              fill=(255, 255, 255, 255))
    # reaching arm toward the sigil
    if pose == "reach":
        ax0, ay0 = cx + h * 0.06, ground - h * 0.62
        ax1, ay1 = cx + h * 0.42, ground - h * 0.80
        d.line([ax0, ay0, ax1, ay1], fill=body, width=max(5, int(h * 0.03)))
        d.ellipse([ax1 - 6, ay1 - 6, ax1 + 6, ay1 + 6], fill=body)
    # rim light hugging the light-facing (left) cloak edge
    rim_pts = [left[0], left[4], left[8], left[12],
               (hx - hr * 0.9, hy - hr * 0.2), (hx - hr * 0.35, hy - hr * 1.5)]
    d.line(rim_pts, fill=rim + (200,), width=3, joint="curve")
    return (hx, hy - hr * 1.2), (ox, oy)


# ---------------------------------------------------------------- titles
def gradient_text(frame, text, cx, y, font, top_col, bot_col, glow_col=None):
    """Centre-aligned gradient title, optionally glowing."""
    tmp = Image.new("L", (W, 220), 0)
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((W - tw) / 2 - bbox[0], (220 - th) / 2 - bbox[1]), text,
           font=font, fill=255)
    grad = Image.new("RGB", (W, 220))
    gd = ImageDraw.Draw(grad)
    for yy in range(220):
        f = yy / 219.0
        col = tuple(int(top_col[k] + (bot_col[k] - top_col[k]) * f)
                    for k in range(3))
        gd.line([0, yy, W, yy], fill=col)
    txt = Image.new("RGBA", (W, 220), (0, 0, 0, 0))
    txt.paste(grad, (0, 0), tmp)
    if glow_col is not None:
        gl = Image.new("RGBA", (W, 220), (0, 0, 0, 0))
        g = Image.new("RGBA", (W, 220), (0, 0, 0, 0))
        g.paste(Image.new("RGB", (W, 220), glow_col), (0, 0), tmp)
        gl = g.filter(ImageFilter.GaussianBlur(7))
        frame.alpha_composite(gl, (0, y - 8))
    frame.alpha_composite(txt, (0, y))


# ---------------------------------------------------------------- precomputed art
NEB_A = make_nebula(11, [(90, 30, 150), (190, 50, 130), (30, 120, 140)])
NEB_B = make_nebula(23, [(40, 30, 140), (200, 60, 120), (20, 140, 160)])
NEB_C = make_nebula(37, [(120, 40, 170), (60, 30, 120), (220, 90, 110)])
STARS_A = make_stars(101, 520)
STARS_B = make_stars(202, 260, bright=0.8)
PLANET = make_planet(560, (168, 92, 210), (190, 230, 255))
PLANET_SMALL = make_planet(300, (150, 90, 200), (190, 230, 255))
GLOW_CYAN = glow_sprite(256, CYAN)
GLOW_MAGENTA = glow_sprite(256, MAGENTA)
GLOW_GOLD = glow_sprite(256, GOLD)
GLOW_VIOLET = glow_sprite(256, VIOLET)
TITLE_FONT = ImageFont.truetype(FONT_SERIF, 92)
SUB_FONT = ImageFont.truetype(FONT_SANS, 26)
END_FONT = ImageFont.truetype(FONT_SERIF, 64)


def fit_font(path, size, text, max_w):
    """Largest font size at or under `size` whose text fits max_w."""
    while size > 10:
        f = ImageFont.truetype(path, size)
        d = ImageDraw.Draw(Image.new("L", (8, 8)))
        if d.textbbox((0, 0), text, font=f)[2] <= max_w:
            return f
        size -= 2
    return ImageFont.truetype(path, 10)


def fit_sub(text, max_w=680):
    return fit_font(FONT_SANS, 26, text, max_w)


def make_aurora():
    """Flowing translucent aurora bands, RGBA."""
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    bands = np.zeros((H, W, 4), np.float32)
    for k, (y0, col, amp) in enumerate([
            (0.30, np.array([64, 224, 208], np.float32), 0.035),
            (0.45, np.array([180, 90, 220], np.float32), 0.045),
            (0.60, np.array([255, 120, 190], np.float32), 0.04)]):
        wave = np.sin((xx * 1.4 + k * 2.1) * math.pi * 2) * amp
        d = np.exp(-((yy - (y0 + wave)) ** 2) / 0.006)
        bands[:, :, :3] += d[:, :, None] * col[None, None, :]
        bands[:, :, 3] += d * 120
    img = Image.fromarray(np.clip(bands, 0, 255).astype(np.uint8), "RGBA")
    return img.filter(ImageFilter.GaussianBlur(7))


AURORA = make_aurora()


def ridge_points(seed, y_base, jag=46):
    r = random.Random(seed)
    pts = [(0, H + 10)]
    x = 0
    while x < W:
        pts.append((x, y_base + r.uniform(-jag, jag)))
        x += r.uniform(70, 150)
    pts += [(W, H + 10)]
    return pts


RIDGE_1 = ridge_points(5, 1060)
RIDGE_7 = ridge_points(9, 1020)
RIDGE_8 = ridge_points(5, 1060)


def draw_ridge(d, pts, h):
    d.polygon(pts, fill=(10, 7, 26, 255))
    top = pts[1:-1]
    d.line(top, fill=(150, 190, 240, 170), width=2)


def star_streaks(d, t, cx=360, cy=560, count=70, seed=77):
    r = random.Random(seed)
    for _ in range(count):
        a = r.uniform(0, math.tau)
        rr = r.uniform(60, 620)
        spd = 0.5 + r.random()
        x = cx + math.cos(a) * rr
        y = cy + math.sin(a) * rr
        ln = 14 + 46 * spd * (0.5 + 0.5 * math.sin(t * 2 + rr))
        x2 = x + math.cos(a) * ln
        y2 = y + math.sin(a) * ln
        alpha = int(90 + 120 * (rr / 620))
        d.line([x, y, x2, y2], fill=(200, 235, 255, alpha), width=2)


# ---------------------------------------------------------------- shots
def render_frame(shot, u, tg):
    """One frame. shot 0..7, u in [0,1] inside the shot, tg global seconds."""
    neb = (NEB_A, NEB_B, NEB_C, NEB_B, NEB_A, NEB_C, NEB_B, NEB_A)[shot]
    drift_x = int(10 * math.sin(tg * 0.05 + shot))
    drift_y = int(6 * math.sin(tg * 0.04))
    bg = np.roll(np.roll(neb, drift_x, axis=1), drift_y, axis=0)
    frame = Image.fromarray(bg, "RGB").convert("RGBA")

    # stars with a slow twinkle
    tw = 0.72 + 0.28 * math.sin(tg * 1.3 + shot)
    sa = STARS_A.copy()
    sa.putalpha(sa.split()[3].point(lambda v: int(v * tw)))
    frame.alpha_composite(sa)
    sb = STARS_B.copy()
    sb.putalpha(sb.split()[3].point(lambda v: int(v * (1.15 - tw))))
    frame.alpha_composite(sb)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if shot == 0:  # ARRIVAL — the opening grab
        frame.alpha_composite(PLANET, (430, 90))
        paste_glow(frame, GLOW_MAGENTA, 700, 330, scale=2.2, alpha=0.55)
        paste_glow(frame, GLOW_VIOLET, 360, 640, scale=2.6, alpha=0.35)
        draw_ridge(d, RIDGE_1, 0)
        head, orb = draw_traveller(d, 300, 1090, 430, tg, pose="stand")
        frame.alpha_composite(ov)
        paste_glow(frame, GLOW_CYAN, orb[0], orb[1], scale=0.9 + 0.12 * math.sin(tg * 2),
                   alpha=0.8)
        if u > 0.22:
            a = min(1.0, (u - 0.22) / 0.25)
            gradient_text(frame, "ASTRAL AGE", 360, 300,
                          fit_font(FONT_SERIF, 92, "ASTRAL AGE", 660),
                          CREAM, MAGENTA, glow_col=VIOLET)
            d2 = ImageDraw.Draw(frame)
            sub = "A PILOT IN ONE MINUTE OF STAR MAGIC"
            d2.text((360, 475), sub, font=fit_sub(sub), fill=(220, 210, 255, int(230 * a)),
                    anchor="ma")

    elif shot == 1:  # STAR CORRIDOR
        star_streaks(d, tg)
        paste_glow(frame, GLOW_CYAN, 360, 560, scale=2.0, alpha=0.3)
        sig, pos = sigil_layer(150, 330, 74, tg * 0.4, GOLD)
        frame.alpha_composite(sig, pos)
        sig, pos = sigil_layer(585, 880, 58, -tg * 0.5, TEAL)
        frame.alpha_composite(sig, pos)
        draw_traveller(d, 360, 1080, 400, tg, pose="walk")
        frame.alpha_composite(ov)

    elif shot == 2:  # CHROME IDOL
        paste_glow(frame, GLOW_VIOLET, 360, 560, scale=3.0, alpha=0.55)
        paste_glow(frame, GLOW_MAGENTA, 360, 560, scale=1.6, alpha=0.4)
        draw_polyhedron(d, 360, 560, 285, tg, CHROME_LO, CHROME_HI)
        for k in range(2):
            a = tg * 0.35 + k * math.pi
            sx = 360 + math.cos(a) * 320
            sy = 560 + math.sin(a) * 185
            sig, pos = sigil_layer(sx, sy, 56, tg * 0.8, GOLD if k == 0 else CYAN)
            frame.alpha_composite(sig, pos)
        draw_ridge(d, ridge_points(21, 1120, 30), 0)
        frame.alpha_composite(ov)

    elif shot == 3:  # THE GATE
        pulse = 0.75 + 0.25 * math.sin(tg * 1.6)
        paste_glow(frame, GLOW_GOLD, 360, 540, scale=3.4, alpha=0.55 * pulse)
        paste_glow(frame, GLOW_MAGENTA, 360, 540, scale=2.2, alpha=0.4 * pulse)
        sig, pos = sigil_layer(360, 540, 330, tg * 0.22, GOLD)
        frame.alpha_composite(sig, pos)
        head, orb = draw_traveller(d, 360, 1160, 340, tg, pose="reach")
        frame.alpha_composite(ov)
        paste_glow(frame, GLOW_GOLD, orb[0], orb[1], scale=0.7,
                   alpha=0.8 * pulse)

    elif shot == 4:  # AURORA STORM
        au = AURORA.copy()
        au = au.transform((W, H), Image.AFFINE,
                          (1, 0, -int(60 * math.sin(tg * 0.11)), 0, 1, 0))
        frame.alpha_composite(au)
        draw_ridge(d, ridge_points(31, 1040, 60), 0)
        cx = 170 + 380 * u
        draw_traveller(d, cx, 1070, 270, tg, pose="walk")
        frame.alpha_composite(ov)

    elif shot == 5:  # THE ORB — close on the traveller
        sig, pos = sigil_layer(360, 430, 300, tg * 0.15, CYAN)
        frame.alpha_composite(sig, pos)
        paste_glow(frame, GLOW_CYAN, 360, 430, scale=2.4, alpha=0.35)
        head, orb = draw_traveller(d, 360, 1380, 920, tg, pose="stand")
        frame.alpha_composite(ov)
        paste_glow(frame, GLOW_CYAN, orb[0], orb[1], scale=1.7,
                   alpha=0.85 + 0.15 * math.sin(tg * 2.4))
        paste_glow(frame, GLOW_GOLD, orb[0], orb[1], scale=0.9, alpha=0.9)

    elif shot == 6:  # TWIN MOONS
        frame.alpha_composite(PLANET_SMALL, (60, 130))
        paste_glow(frame, GLOW_CYAN, 210, 260, scale=1.4, alpha=0.6)
        paste_glow(frame, GLOW_MAGENTA, 560, 200, scale=1.1, alpha=0.7)
        d.ellipse([520, 150, 600, 230], fill=(255, 225, 240, 235))
        d.ellipse([500, 130, 620, 250], outline=(255, 200, 230, 120), width=3)
        draw_ridge(d, RIDGE_7, 0)
        # chrome spires
        for bx, bh in [(120, 260), (600, 320), (520, 190)]:
            d.polygon([(bx - 46, 1040), (bx + 46, 1040), (bx, 1040 - bh)],
                      fill=(24, 18, 52, 255), outline=(150, 190, 240, 150))
        draw_traveller(d, 360, 1050, 310, tg, pose="stand")
        frame.alpha_composite(ov)

    else:  # REMEMBERED — the traveller returns, same framing as the opening
        frame.alpha_composite(PLANET, (430, 90))
        paste_glow(frame, GLOW_MAGENTA, 700, 330, scale=2.2, alpha=0.55)
        paste_glow(frame, GLOW_VIOLET, 360, 640, scale=2.6, alpha=0.4)
        draw_ridge(d, RIDGE_8, 0)
        head, orb = draw_traveller(d, 360, 1090, 450, tg, pose="stand")
        frame.alpha_composite(ov)
        paste_glow(frame, GLOW_CYAN, orb[0], orb[1], scale=1.3,
                   alpha=0.9 + 0.1 * math.sin(tg * 2))
        paste_glow(frame, GLOW_GOLD, orb[0], orb[1], scale=0.7, alpha=0.8)
        if u > 0.15:
            gradient_text(frame, "ASTRAL AGE", 360, 300,
                          fit_font(FONT_SERIF, 92, "ASTRAL AGE", 660),
                          CREAM, MAGENTA, glow_col=VIOLET)
            d2 = ImageDraw.Draw(frame)
            d2.text((360, 475), "T H E   P I L O T", font=fit_sub("T H E   P I L O T"),
                    fill=(220, 210, 255, 235), anchor="ma")
        if u > 0.85:  # gentle fade toward violet at the very end
            fade = Image.new("RGBA", (W, H), (24, 12, 60, int(200 * (u - 0.85) / 0.15)))
            frame.alpha_composite(fade)

    return frame.convert("RGB")


# ---------------------------------------------------------------- audio
SR = 44100


def note_freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12.0)


# one chord per shot: Am9, Fmaj7, Cmaj7, G6, Em7, Dm9, Fmaj7, Am9
CHORDS = [
    [57, 60, 64, 71], [53, 57, 60, 65], [48, 55, 59, 62], [55, 59, 62, 66],
    [52, 55, 59, 62], [50, 53, 57, 62], [53, 57, 60, 65], [57, 60, 64, 71],
]
PENTA = [69, 72, 74, 76, 79, 81, 84]  # A minor pentatonic


def synth_audio(path):
    n = int(DURATION * SR)
    t = np.arange(n, dtype=np.float32) / SR
    mix = np.zeros(n, np.float32)
    # pads: detuned sine pairs per chord tone, slow attack/release
    for s, chord in enumerate(CHORDS):
        a, b = s * SHOT_LEN, (s + 1) * SHOT_LEN
        i0, i1 = int(a * SR), int(b * SR)
        seg = np.zeros(i1 - i0, np.float32)
        tt = np.arange(i1 - i0, dtype=np.float32) / SR
        env = np.minimum(1.0, tt / 1.6) * np.minimum(1.0, (SHOT_LEN - tt) / 1.6)
        env = np.clip(env, 0, 1) ** 1.5
        for m in chord:
            f = note_freq(m)
            for det in (-0.996, 1.004):
                seg += np.sin(2 * np.pi * f * det * tt) * 0.055
                seg += np.sin(2 * np.pi * f * 2 * det * tt) * 0.016
            seg += np.sin(2 * np.pi * f * 0.5 * tt) * 0.05  # sub octave warmth
        mix[i0:i1] += seg * env
    # bass roots
    for s, chord in enumerate(CHORDS):
        a, b = s * SHOT_LEN, (s + 1) * SHOT_LEN
        i0, i1 = int(a * SR), int(b * SR)
        tt = np.arange(i1 - i0, dtype=np.float32) / SR
        env = np.minimum(1.0, tt / 0.4) * np.minimum(1.0, (SHOT_LEN - tt) / 1.0)
        f = note_freq(chord[0] - 12)
        mix[i0:i1] += np.sin(2 * np.pi * f * tt) * 0.11 * env
    # pentatonic plucks, one every 0.42 s, seeded pattern
    r = random.Random(4242)
    step = 0.42
    k = 0
    while k * step < DURATION:
        tt0 = k * step
        m = r.choice(PENTA) + (12 if r.random() < 0.25 else 0)
        f = note_freq(m)
        i0 = int(tt0 * SR)
        ln = min(int(0.9 * SR), n - i0)
        if ln <= 0:
            break
        tt = np.arange(ln, dtype=np.float32) / SR
        pluck = (np.sin(2 * np.pi * f * tt)
                 + 0.4 * np.sin(2 * np.pi * f * 2 * tt)) * np.exp(-tt * 4.5) * 0.16
        mix[i0:i0 + ln] += pluck
        k += 1
    # shimmer: high airy cluster with slow tremolo
    shimmer = np.zeros(n, np.float32)
    for m in (88, 91, 96):
        shimmer += np.sin(2 * np.pi * note_freq(m) * t) * 0.012
    mix += shimmer * (0.6 + 0.4 * np.sin(2 * np.pi * t / 9.0))
    # soft stereo: duplicate with a 12 ms delay on the right
    peak = np.max(np.abs(mix))
    mix = mix / peak * 0.82
    left = (mix * 32767).astype(np.int16)
    delay = int(0.012 * SR)
    right = np.concatenate([np.zeros(delay, np.float32), mix[:-delay]])
    right = (right * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        inter = np.empty(n * 2, np.int16)
        inter[0::2] = left
        inter[1::2] = right
        wf.writeframes(inter.tobytes())
    return path


# ---------------------------------------------------------------- main
def render_chunk(args):
    """Render one contiguous frame range to a chunk mp4 (worker process)."""
    start, end, path = args
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "18", "-preset", "medium",
           "-movflags", "+faststart", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(start, end):
        tg = f / FPS
        shot = min(N_SHOTS - 1, int(tg // SHOT_LEN))
        u = (tg - shot * SHOT_LEN) / SHOT_LEN
        proc.stdin.write(render_frame(shot, u, tg).tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"chunk {start}-{end} encode failed")
    return path


def main():
    import multiprocessing as mp
    d = os.path.dirname(os.path.abspath(__file__))
    print("synthesising audio ...", flush=True)
    synth_audio(AUDIO_WAV)
    print("rendering frames ...", flush=True)
    chunks = []
    n_workers = min(4, mp.cpu_count())
    bounds = [(i * N_FRAMES // n_workers, (i + 1) * N_FRAMES // n_workers)
              for i in range(n_workers)]
    jobs = [(a, b, os.path.join(d, f"_chunk{i}.mp4"))
            for i, (a, b) in enumerate(bounds)]
    with mp.Pool(n_workers) as pool:
        chunks = pool.map(render_chunk, jobs)
    print("concatenating chunks ...", flush=True)
    lst = os.path.join(d, "_chunks.txt")
    with open(lst, "w") as fh:
        for c in chunks:
            fh.write(f"file '{c}'\n")
    video_only = os.path.join(d, "_video_only.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y",
                    "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", video_only], check=True)
    print("muxing audio ...", flush=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y",
                    "-i", video_only, "-i", AUDIO_WAV,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", OUT], check=True)
    for c in chunks:
        os.remove(c)
    os.remove(lst)
    os.remove(video_only)
    os.remove(AUDIO_WAV)
    print(OUT)
    print(f"done: {DURATION:.1f}s, {W}x{H}@{FPS}fps, 8 shots")


if __name__ == "__main__":
    main()
