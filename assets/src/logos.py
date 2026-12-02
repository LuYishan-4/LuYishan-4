#!/usr/bin/env python3
"""Turn the supplied logo images into single-colour glyphs that match the other icons.
Usage: python3 logos.py <wayland.png> <frc.png> <cachyos.png>   -> ../icons/*.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

PINK = (242, 167, 188)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icons")
os.makedirs(OUT, exist_ok=True)


def save_glyph(alpha, name, size=128, pad=8):
    m = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), "L")
    m = m.crop(m.point(lambda v: 255 if v > 50 else 0).getbbox())
    k = (size - 2 * pad) / max(m.size)
    m = m.resize((max(1, round(m.width * k)), max(1, round(m.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), PINK + (0,))
    a = Image.new("L", (size, size), 0)
    a.paste(m, ((size - m.width) // 2, (size - m.height) // 2))
    out.putalpha(a)
    out.save(os.path.join(OUT, f"{name}.png"))


way, frc, cachy = sys.argv[1:4]

# Wayland: keep only the white "W" inside the badge
a = np.asarray(Image.open(way).convert("RGB")).astype(float)
yel = (a[..., 0] > 200) & (a[..., 2] < 120)
ys, xs = np.where(yel)
cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
r = (xs.max() - xs.min()) / 2 - 6
yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
inside = ((xx - cx) ** 2 + (yy - cy) ** 2) < r ** 2
save_glyph(np.clip((a.min(-1) - 150) / 80, 0, 1) * inside, "wayland")

# FIRST / FRC: everything that isn't the light background
a = np.asarray(Image.open(frc).convert("RGB").crop((7, 24, 75, 70))).astype(float)
mx, mn = a.max(-1), a.min(-1)
light = np.clip((mn - 212) / 20, 0, 1) * np.clip(1 - (mx - mn - 6) / 30, 0, 1)
save_glyph(1 - light, "frc", pad=4)

# CachyOS: the light glyph on its dark tile
a = np.asarray(Image.open(cachy).convert("RGB").crop((20, 12, 50, 37))).astype(float)
lum = a @ [0.299, 0.587, 0.114]
bg, fg = np.percentile(lum, 20), np.percentile(lum, 99)
save_glyph((lum - bg - 12) / (fg - bg - 12), "cachyos")
print("ok", sorted(os.listdir(OUT)))
