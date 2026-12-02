#!/usr/bin/env python3
"""Generate README assets (SVG cards + hero.html).
Usage: python3 gen.py path/to/image.jpg
Then render hero.png:
  google-chrome --headless=new --hide-scrollbars --force-device-scale-factor=2 \
    --default-background-color=00000000 --window-size=1000,380 \
    --screenshot=../hero.png hero.html
"""
import math, os, sys, html
from PIL import Image, ImageFont

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # assets/
SRC = os.path.join(OUT, "src")
os.makedirs(SRC, exist_ok=True)

# ---------- palette ----------
BG = "#16161b"
BG_A = "0.88"
LINE = "rgba(255,255,255,0.09)"
FG = "#ececf0"
FG2 = "#c9c9d1"
MUTED = "#8a8a94"
PINK = "#f2a7bc"
CYAN = "#8fd3e0"

SERIF = "'Source Serif 4','Source Serif Pro','Noto Serif','Noto Serif CJK JP',Georgia,'Times New Roman',serif"
SANS = "'Inter','Segoe UI','Noto Sans','Noto Sans CJK JP','Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','IBM Plex Mono','Cascadia Code','SF Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace"
CJK = "'Noto Sans CJK JP','Hiragino Sans','Yu Gothic','Microsoft JhengHei','Noto Sans CJK TC',sans-serif"

try:
    MEASURE = ImageFont.truetype("NotoSansCJK-Regular.ttc", 15)
except OSError:
    MEASURE = ImageFont.load_default(15)


def tw(text, size=15, k=1.12):
    """Approximate rendered width (viewer fonts vary, so pad a bit)."""
    return MEASURE.getlength(text) * size / 15 * k


def esc(s):
    return html.escape(s, quote=True)


def cookie(cx, cy, r, n=10, a=0.055, rot=0.0, steps=360):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        rr = r * (1 + a * math.cos(n * (t + rot)))
        pts.append(f"{cx + rr * math.cos(t):.2f},{cy + rr * math.sin(t):.2f}")
    return "M" + " L".join(pts) + " Z"


def wave(x, y, w, amp=3.2, period=14):
    d = f"M{x},{y}"
    n = int(w / period)
    for i in range(n):
        x0 = x + i * period
        d += f" Q{x0 + period / 4:.1f},{y - amp} {x0 + period / 2:.1f},{y} T{x0 + period:.1f},{y}"
    return d


# ---------- icons (24x24, stroke) ----------
ICONS = {
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>',
    "window": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 9h18"/><circle cx="6.5" cy="6.5" r=".6"/><circle cx="9" cy="6.5" r=".6"/>',
    "chip": '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    "flag": '<path d="M5 21V4"/><path d="M5 4h11l-2 4 2 4H5"/>',
    "box": '<path d="M12 3 3.5 7.5v9L12 21l8.5-4.5v-9z"/><path d="M3.5 7.5 12 12l8.5-4.5M12 12v9"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "code": '<path d="M8.5 7 3.5 12l5 5M15.5 7l5 5-5 5"/>',
    "layers": '<path d="M12 3 2.5 8 12 13l9.5-5z"/><path d="M2.5 12.5 12 17.5l9.5-5"/><path d="M2.5 16.5 12 21.5l9.5-5" opacity=".55"/>',
    "arrow": '<path d="M7 17 17 7M9 7h8v8"/>',
    "terminal": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/>',
    "plug": '<path d="M9 3v5M15 3v5"/><path d="M6 8h12v3a6 6 0 0 1-12 0z"/><path d="M12 17v4"/>',
    "grid": '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.5"/>',
    "desktop": '<rect x="2.5" y="3.5" width="19" height="13" rx="2"/><path d="M2.5 6.5h19"/><rect x="5" y="8.6" width="4" height="5.8" rx=".8"/><rect x="10" y="8.6" width="4" height="5.8" rx=".8"/><rect x="15" y="8.6" width="4" height="5.8" rx=".8"/><path d="M9 20.5h6M12 16.5v4"/>',
    "cursor": '<path d="M5 3v16l4.4-4.3 3 6.3 2.6-1.2-3-6.2H18z"/><path d="M19.5 2.5v3.5M17.75 4.25h3.5"/>',
    "branch": '<circle cx="6" cy="5.5" r="2.2"/><circle cx="6" cy="18.5" r="2.2"/><circle cx="18" cy="8" r="2.2"/><path d="M6 7.7v8.6M18 10.2c0 4.3-6.5 3.4-11.2 6.6"/>',
    "wrench": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-7.9 7.9l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 7.9-7.9z"/>',
    "server": '<rect x="3" y="4" width="18" height="7" rx="2"/><rect x="3" y="13" width="18" height="7" rx="2"/><path d="M7 7.5h.01M7 16.5h.01"/>',
    "sparkle": '<path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z"/>',
}


def icon(name, x, y, size=20, color=PINK, sw=1.8):
    s = size / 24
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.4f})" fill="none" stroke="{color}" '
            f'stroke-width="{sw / s * s:.2f}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


# ---------- motion (CSS inside the SVG; GitHub plays it in <img>) ----------
# Nest groups rather than stacking classes: one element = one animation.
ANIM_CSS = """<style>
@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:scale(.82)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes breathe{0%,100%{fill-opacity:.13}50%{fill-opacity:.32}}
@keyframes twinkle{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.25;transform:scale(.5)}}
@keyframes blink{0%,49%{fill-opacity:1}50%,100%{fill-opacity:0}}
@keyframes sweep{0%{transform:translateX(0)}55%,100%{transform:translateX(var(--d,1400px))}}
@keyframes nudge{0%,62%,100%{transform:none}72%{transform:translate(2.5px,-2.5px)}82%{transform:none}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}
@keyframes click{0%,70%,100%{transform:none}78%{transform:scale(.86)}86%{transform:none}}
@keyframes ripple{0%,68%{opacity:0;transform:scale(.2)}74%{opacity:.9}100%{opacity:0;transform:scale(1.6)}}
@keyframes flow{from{transform:translateX(0)}to{transform:translateX(var(--p))}}
@keyframes fall{from{transform:translateY(0)}to{transform:translateY(var(--p))}}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes travel{0%{transform:translateX(0);opacity:0}10%,90%{opacity:1}100%{transform:translateX(var(--d));opacity:0}}
.up{animation:up .8s cubic-bezier(.2,.7,.2,1) both}
.pop{transform-box:fill-box;transform-origin:center;animation:pop .6s cubic-bezier(.2,.8,.3,1.25) both}
.fade{animation:fade 1s ease both}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 26s linear infinite}
.breathe{animation:breathe 3.6s ease-in-out infinite}
.tw{transform-box:fill-box;transform-origin:center;animation:twinkle 2.6s ease-in-out infinite}
.blink{animation:blink 1.1s infinite}
.sweep{animation:sweep 7s cubic-bezier(.45,0,.55,1) infinite}
.nudge{animation:nudge 3.2s ease-in-out infinite}
.bob{animation:bob 3s ease-in-out infinite}
.click{transform-box:fill-box;transform-origin:0 0;animation:click 2.8s ease-in-out infinite}
.ripple{transform-box:fill-box;transform-origin:center;animation:ripple 2.8s ease-out infinite}
.flow{animation:flow 1.1s linear infinite}
.fall{animation:fall 1.6s linear infinite}
.draw{animation:draw 1.4s cubic-bezier(.6,0,.2,1) .2s both}
.travel{animation:travel 4.5s ease-in-out 1.6s infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""


def d(sec):
    return f' style="animation-delay:{sec:.2f}s"'


def svg_open(w, h, title, anim=True):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>' + (ANIM_CSS if anim else ""))


def card_bg(w, h, r=24):
    return (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{r}" fill="{BG}" fill-opacity="{BG_A}" '
            f'stroke="{LINE}"/>')


def sheen(uid, x, y, w, h, r, color="#ffffff", op=0.06, band=220, delay=0.0, dur=7):
    """A soft diagonal light band that glides across a rounded rect every few seconds."""
    return (f'<defs><clipPath id="{uid}c"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
            f'<linearGradient id="{uid}g" x1="0" x2="1" y1="0" y2="0">'
            f'<stop offset="0" stop-color="{color}" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="{color}" stop-opacity="{op}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'<g clip-path="url(#{uid}c)"><g class="sweep" style="--d:{w + band * 2}px;animation-delay:{delay:.2f}s;animation-duration:{dur}s">'
            f'<rect x="{x - band * 1.5}" y="{y - h}" width="{band}" height="{h * 3}" fill="url(#{uid}g)" '
            f'transform="rotate(18 {x - band} {y + h / 2})"/></g></g>')


def card_header(w, icon_name, title, num, label, kanji):
    s = []
    s.append(f'<path class="spin" d="{cookie(52, 52, 22, n=8, a=0.07)}" fill="{PINK}" fill-opacity="0.16"/>')
    s.append(f'<g class="pop"{d(.1)}>{icon(icon_name, 41, 41, 22)}</g>')
    s.append(f'<g class="up"{d(.05)}><text x="90" y="62" font-family="{SERIF}" font-size="28" font-weight="600" fill="{FG}">{esc(title)}</text></g>')
    # right side: "01 · OVERVIEW ──┤ 横顔"
    s.append(f'<g class="fade"{d(.3)}>')
    s.append(f'<text x="{w - 32}" y="58" text-anchor="end" font-family="{CJK}" font-size="14" fill="{MUTED}">{esc(kanji)}</text>')
    lab = f"{num}  {label}"
    lab_w = len(lab) * 8.4 + 10
    lx = w - 32 - 40 - 60 - lab_w
    s.append(f'<text x="{lx:.0f}" y="57" font-family="{MONO}" font-size="12" letter-spacing="2.4" fill="{MUTED}">{esc(lab)}</text>')
    l0, l1 = lx + lab_w, w - 32 - 40
    s.append(f'<path d="M{l0:.0f} 53H{l1:.0f}M{l1:.0f} 48v10" stroke="{MUTED}" stroke-opacity=".55" stroke-width="1"/>')
    s.append('</g>')
    return "".join(s)


# ---------- logos you drop into assets/icons/<name>.svg ----------
import re
ICON_DIR = os.path.join(OUT, "icons")


def logo(name, x, y, size):
    """Nest assets/icons/<name>.svg at (x, y); returns None if the file isn't there."""
    png = os.path.join(ICON_DIR, f"{name}.png")
    path = os.path.join(ICON_DIR, f"{name}.svg")
    if not os.path.exists(path):
        if not os.path.exists(png):
            return None
        import base64
        data = base64.b64encode(open(png, "rb").read()).decode()
        return (f'<image x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" preserveAspectRatio="xMidYMid meet" '
                f'href="data:image/png;base64,{data}"/>')
    t = open(path, encoding="utf-8").read()
    t = re.sub(r"<\?xml.*?\?>|<!DOCTYPE.*?>|<!--.*?-->", "", t, flags=re.S).strip()
    t = re.sub(r"<metadata.*?</metadata>|<sodipodi:namedview[^>]*?(/>|>.*?</sodipodi:namedview>)", "", t, flags=re.S)
    # keep ids unique inside about.svg
    t = re.sub(r'id="([^"]+)"', lambda m: f'id="lg-{name}-{m.group(1)}"', t)
    t = re.sub(r'(url\(#|href="#)([^)"]+)', lambda m: f"{m.group(1)}lg-{name}-{m.group(2)}", t)
    m = re.search(r"<svg\b[^>]*>", t, flags=re.S)
    tag = m.group(0)
    if "viewBox" not in tag:
        w = re.search(r'\swidth="([\d.]+)', tag)
        h = re.search(r'\sheight="([\d.]+)', tag)
        tag = tag[:-1] + f' viewBox="0 0 {w.group(1) if w else 24} {h.group(1) if h else 24}">'
    tag = re.sub(r'\s(x|y|width|height)="[^"]*"', "", tag)
    tag = tag.replace("<svg", f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" preserveAspectRatio="xMidYMid meet"', 1)
    return t[:m.start()] + tag + t[m.end():]


# ---------- about card ----------
def about_card():
    rows = [
        ("user", "High school student · independent open-source developer", "学生"),
        ("window|wayland", "C++ on Linux — Wayland compositors & KWin plugins (KPlugin)", "合成"),
        ("chip|frc", "Embedded systems · hardware from FRC robotics", "組込"),
        ("flag", "CTF player since 2025", "旗"),
    ]
    W, top, rh, gap = 1000, 96, 52, 10
    H = top + (len(rows) + 1) * (rh + gap) + 18
    s = [svg_open(W, H, "About me"), card_bg(W, H)]
    s.append(card_header(W, "user", "About me", "01", "OVERVIEW", "横顔"))
    y = top
    for i, (ic, text, kj) in enumerate(rows):
        s.append(f'<g class="up"{d(.25 + i * .12)}>')
        s.append(f'<rect x="24" y="{y}" width="{W - 48}" height="{rh}" rx="14" fill="#ffffff" fill-opacity="0.045"/>')
        ic, _, lg = ic.partition("|")
        lg_svg = logo(lg, 46, y + rh / 2 - 10, 20) if lg else None
        s.append(f'<path class="breathe"{d(i * .6)} d="{cookie(56, y + rh / 2, 16, n=8, a=0.07)}" fill="{PINK}" fill-opacity="0.16"/>')
        s.append(lg_svg if lg_svg else icon(ic, 47, y + rh / 2 - 9, 18))
        s.append(f'<text x="86" y="{y + rh / 2 + 5.5}" font-family="{SANS}" font-size="16.5" fill="{FG}">{esc(text)}</text>')
        s.append(f'<text x="{W - 44}" y="{y + rh / 2 + 5}" text-anchor="end" font-family="{CJK}" font-size="14" fill="{MUTED}">{esc(kj)}</text>')
        s.append('</g>')
        y += rh + gap
    # highlighted "in use" row (the quote)
    s.append(f'<g class="up"{d(.25 + len(rows) * .12)}>')
    s.append(f'<rect x="24" y="{y}" width="{W - 48}" height="{rh}" rx="14" fill="{FG}"/>')
    s.append(sheen("hl", 24, y, W - 48, rh, 14, color=PINK, op=0.55, band=160, delay=1.6, dur=5))
    s.append(f'<path class="spin" d="{cookie(56, y + rh / 2, 17, n=8, a=0.07)}" fill="{BG}"/>')
    s.append(logo("cachyos", 46, y + rh / 2 - 10, 20) or icon("check", 47, y + rh / 2 - 9, 18))
    s.append(f'<text x="86" y="{y + rh / 2 + 5.5}" font-family="{MONO}" font-size="16" font-weight="700" fill="{BG}">'
             f'<tspan fill="#9a8f95" font-weight="400">// </tspan>i use cachy os btw :)'
             f'<tspan class="blink" fill="{BG}" font-weight="400"> ▍</tspan></text>')
    s.append(f'<text x="{W - 44}" y="{y + rh / 2 + 5}" text-anchor="end" font-family="{MONO}" font-size="12" '
             f'letter-spacing="2" fill="#55555f">IN USE  <tspan font-family="{CJK}" font-size="14" letter-spacing="0">使用中</tspan></text>')
    s.append('</g>')
    s.append(sheen("cd", 0, 0, W, H, 24, delay=2.5, dur=9))
    s.append("</svg>")
    return "".join(s)


# ---------- tech stack card ----------
# ("label", "mono:XX") draws a monogram tile, anything else is an ICONS key
MAIN = [("C / C++", "mono:C+"), ("C#", "mono:C#"), ("QML", "mono:Q"), ("Python", "mono:Py"), ("TypeScript", "mono:TS"),
        ("JavaScript", "mono:JS"), ("Java", "mono:Jv"), ("PHP", "mono:<?"), ("Dart", "mono:D"), ("Bash", "mono:$_")]
TOOLS = [("Git", "branch"), ("Linux", "terminal"), ("Docker", "box"), ("CMake", "wrench"), ("Qt", "mono:Qt"),
         ("OpenGL", "mono:GL"), ("Nginx", "server")]


def chip_icon(kind, x, y, delay=0.0):
    if kind.startswith("mono:"):
        t = kind[5:]
        fs = 9.5 if len(t) == 1 else (8.6 if len(t) == 2 else 7.4)
        return (f'<rect class="breathe"{d(delay)} x="{x:.1f}" y="{y:.1f}" width="20" height="20" rx="5.5" fill="{PINK}" fill-opacity="0.18"/>'
                f'<text x="{x + 10:.1f}" y="{y + 13.6:.1f}" text-anchor="middle" font-family="{MONO}" font-size="{fs}" '
                f'font-weight="700" fill="{PINK}">{esc(t)}</text>')
    return icon(kind, x + 1, y + 1, 18)


def stack_card():
    W = 1000
    groups = [("MAIN", "主力", MAIN), ("TOOLS", "工具", TOOLS)]
    body, y = [], 104
    ch, cgap = 40, 10
    n = 0
    for label, kj, chips in groups:
        body.append(f'<g class="fade"{d(.2 + n * .05)}>')
        body.append(f'<text x="32" y="{y}" font-family="{MONO}" font-size="12" letter-spacing="2.4" fill="{MUTED}">{esc(label)}</text>')
        body.append(f'<text x="{W - 32}" y="{y}" text-anchor="end" font-family="{CJK}" font-size="13" fill="{MUTED}">{esc(kj)}</text>')
        body.append('</g>')
        y += 14
        x = 32
        for name, kind in chips:
            cw = tw(name) + 56
            if x + cw > W - 32:
                x = 32
                y += ch + cgap
            body.append(f'<g class="pop"{d(.3 + n * .06)}>')
            body.append(f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="11" fill="#ffffff" fill-opacity="0.035" stroke="#ffffff" stroke-opacity="0.13"/>')
            # icons breathe one after another, like a slow wave across the chips
            ic = chip_icon(kind, x + 11, y + 10, delay=n * .3)
            body.append(ic if kind.startswith("mono:") else f'<g class="bob"{d(n * .3)}>{ic}</g>')
            body.append(f'<text x="{x + 41:.1f}" y="{y + ch / 2 + 5}" font-family="{SANS}" font-size="15" fill="{FG}">{esc(name)}</text>')
            body.append('</g>')
            x += cw + cgap
            n += 1
        y += ch + 40
    H = y - 10
    s = [svg_open(W, H, "Tech stack"), card_bg(W, H), card_header(W, "code", "Tech stack", "02", "STACK", "道具")]
    s += body
    s.append(sheen("cd", 0, 0, W, H, 24, delay=3.5, dur=9))
    s.append("</svg>")
    return "".join(s)


# ---------- LunaDash logo (striped crescent, two sparkles, wave) ----------
def star4(cx, cy, r):
    k = r * 0.22
    return (f"M{cx},{cy - r} Q{cx + k},{cy - k} {cx + r},{cy} Q{cx + k},{cy + k} {cx},{cy + r} "
            f"Q{cx - k},{cy + k} {cx - r},{cy} Q{cx - k},{cy - k} {cx},{cy - r}Z")


def tile_frame(x, y, size, inner, defs=""):
    sc = size / 56
    return (f'<g transform="translate({x},{y}) scale({sc:.4f})">{defs}'
            f'<rect x="1" y="1" width="54" height="54" rx="11" fill="#111114" stroke="{FG}" stroke-width="1.6"/>'
            f'{inner}</g>')


def cursor_tile(x, y, size=60):
    return tile_frame(x, y, size,
                      f'<circle class="ripple" cx="16" cy="11.5" r="7" fill="none" stroke="{PINK}" stroke-width="1.4"/>'
                      f'<path class="click" d="M16 11.5V40l7.2-7 5 10.6 4.6-2.1-5-10.4H38z" fill="none" stroke="{FG}" stroke-width="1.7" stroke-linejoin="round"/>'
                      f'<path class="tw" d="{star4(40, 13.5, 5.6)}" fill="{FG}"/>'
                      f'<path class="tw"{d(1.3)} d="{star4(45.5, 24.5, 3.6)}" fill="{FG}"/>')


def luna_tile(x, y, size=60):
    sc = size / 56
    # one extra stripe above so the stripes can drift down by one pitch and loop seamlessly
    lines = "".join(f'<path d="M5 {yy:.1f}H42"/>' for yy in [7.5 + i * 3.0 for i in range(13)])
    return (f'<g transform="translate({x},{y}) scale({sc:.4f})">'
            f'<defs><mask id="moon" maskUnits="userSpaceOnUse" x="0" y="0" width="56" height="56">'
            f'<rect width="56" height="56" fill="#000"/>'
            f'<circle cx="23" cy="25" r="15.5" fill="#fff"/><circle cx="33" cy="17.5" r="13" fill="#000"/></mask>'
            f'<clipPath id="wv"><rect x="11" y="42" width="34" height="12"/></clipPath></defs>'
            f'<rect x="1" y="1" width="54" height="54" rx="11" fill="#111114" stroke="{FG}" stroke-width="1.6"/>'
            f'<g mask="url(#moon)"><g class="fall" style="--p:3px" stroke="{FG}" stroke-width="1.7">{lines}</g></g>'
            f'<path class="tw" d="{star4(38.5, 11.5, 6.2)}" fill="{FG}"/>'
            f'<path class="tw"{d(1.3)} d="{star4(45, 23, 4)}" fill="{FG}"/>'
            # the wave scrolls left by one period inside a clip, so it reads as moving water
            f'<g clip-path="url(#wv)"><g class="flow" style="--p:-8px">'
            f'<path d="{wave(12, 47.5, 40, amp=2.1, period=8)}" fill="none" stroke="{FG}" stroke-width="1.5" stroke-linecap="round"/>'
            f'</g></g>'
            f'</g>')


# ---------- project cards ----------
def project_card(title, sub, role, kanji, ic, accent=PINK, tile=None):
    W, H = 490, 220
    s = [svg_open(W, H + 12, title), card_bg(W, H)]
    if tile:
        s.append(f'<g class="pop"{d(.1)}>{tile}</g>')
    else:
        s.append(f'<path class="spin" d="{cookie(58, 58, 30, n=6, a=0.09, rot=0.3)}" fill="{accent}" fill-opacity="0.17"/>')
        s.append(f'<g class="pop"{d(.1)}>{icon(ic, 44, 44, 28, color=accent)}</g>')
    s.append(f'<g class="fade"{d(.4)}><circle class="breathe" cx="{W - 46}" cy="46" r="20" fill="#ffffff" fill-opacity="0.07"/>')
    s.append(f'<g class="nudge">{icon("arrow", W - 55, 37, 18, color=FG2)}</g></g>')
    fs = 27
    while tw(title, fs, 1.05) > W - 60 and fs > 18:
        fs -= 1
    s.append(f'<g class="up"{d(.2)}><text x="28" y="140" font-family="{SERIF}" font-size="{fs}" font-weight="600" fill="{FG}">{esc(title)}</text></g>')
    s.append(f'<g class="up"{d(.3)}><text x="28" y="168" font-family="{SANS}" font-size="15" fill="{MUTED}">{esc(sub)}</text></g>')
    s.append(f'<path class="draw" stroke-dasharray="{W - 56}" stroke-dashoffset="{W - 56}" d="M28 188H{W - 28}" stroke="#ffffff" stroke-opacity=".07"/>')
    s.append(f'<g class="up"{d(.45)}><text x="28" y="207" font-family="{MONO}" font-size="11" letter-spacing="1.8" fill="{accent}">{esc(role)}</text>')
    s.append(f'<text x="{W - 28}" y="207" text-anchor="end" font-family="{CJK}" font-size="13" fill="{MUTED}">{esc(kanji)}</text></g>')
    s.append(sheen("cd", 0, 0, W, H, 24, delay=2 + len(title) % 3, dur=8))
    s.append("</svg>")
    return "".join(s)


# ---------- section divider (transparent, LunaDash style) ----------
def divider(num, label, kanji):
    W, H = 1000, 40
    lab = f"{num}  {label}"
    lab_w = len(lab) * 8.6 + 14
    s = [svg_open(W, H, label)]
    l0, l1 = 6 + lab_w, W - 60
    s.append(f'<g class="up"><text x="6" y="25" font-family="{MONO}" font-size="12.5" letter-spacing="2.6" fill="{MUTED}">{esc(lab)}</text></g>')
    s.append(f'<path class="draw" stroke-dasharray="{l1 - l0:.0f}" stroke-dashoffset="{l1 - l0:.0f}" d="M{l0:.0f} 20.5H{l1}" stroke="{MUTED}" stroke-opacity=".6"/>')
    s.append(f'<g class="fade"{d(1.2)}><path d="M{l1} 15v11" stroke="{MUTED}" stroke-opacity=".6"/>')
    s.append(f'<text x="{W - 6}" y="25" text-anchor="end" font-family="{CJK}" font-size="14" fill="{MUTED}">{esc(kanji)}</text></g>')
    # a small pink spark that runs along the rule
    s.append(f'<g class="travel" style="--d:{l1 - l0 - 8:.0f}px"><circle cx="{l0 + 4:.0f}" cy="20.5" r="2.4" fill="{PINK}"/>'
             f'<circle cx="{l0 + 4:.0f}" cy="20.5" r="6" fill="{PINK}" fill-opacity=".18"/></g>')
    s.append("</svg>")
    return "".join(s)


# ---------- hero (HTML source -> PNG via headless Chrome) ----------
def hero_html(base=False):
    """base=True hides the avatar, wave and cursor (hero.svg draws them animated) and
    prints their boxes into the DOM so hero_svg() can line them up."""
    wv = wave(2, 8, 200)
    ck_outer = cookie(130, 130, 128, n=12, a=0.045)
    ck_inner = cookie(130, 130, 117, n=12, a=0.045)
    def chip(ic, t):
        png = os.path.join(ICON_DIR, f"{ic}.png")
        if os.path.exists(png):
            return f'<span class="chip"><img src="../icons/{ic}.png">{t}</span>'
        return (f'<span class="chip"><svg viewBox="0 0 24 24" fill="none" stroke="{PINK}" stroke-width="2" '
                f'stroke-linecap="round" stroke-linejoin="round">{ICONS[ic]}</svg>{t}</span>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>hero</title><style>
html,body{{margin:0;padding:0;background:transparent;width:1000px;height:380px;overflow:hidden}}
.card{{position:absolute;inset:0;border-radius:28px;background:{BG};border:1px solid {LINE};overflow:hidden;box-sizing:border-box}}
.bg{{position:absolute;left:124px;top:-26px;width:1159px;height:762px;background:url(bg.jpg) center/cover no-repeat;
  -webkit-mask-image:linear-gradient(90deg,transparent 0,#000 26%);mask-image:linear-gradient(90deg,transparent 0,#000 26%)}}
.shade{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(22,22,27,.96) 0%,rgba(22,22,27,.93) 54%,
  rgba(22,22,27,.78) 65%,rgba(22,22,27,.28) 78%,rgba(22,22,27,.04) 90%,rgba(22,22,27,0) 100%)}}
.av{{position:absolute;left:36px;top:60px;width:260px;height:260px}}
.shade2{{position:absolute;inset:0;background:linear-gradient(0deg,rgba(22,22,27,.55) 0%,rgba(22,22,27,0) 34%)}}
.txt{{position:absolute;left:326px;top:48px;color:{FG}}}
.lab{{font:500 12px 'DejaVu Sans Mono',monospace;letter-spacing:3px;color:{MUTED}}}
.lab b{{font:400 13px 'Noto Sans CJK JP';letter-spacing:0;color:{MUTED}}}
.hi{{margin-top:20px;font:400 21px 'Noto Sans CJK JP';color:{FG2}}}
.name{{margin-top:2px;font:600 64px/1 'Noto Serif CJK JP';letter-spacing:-.5px;color:{FG}}}
.wave{{display:block;margin:10px 0 0 2px}}
.sub{{margin-top:14px;font:400 17px 'Noto Sans CJK JP';color:#b4b4bd}}
.chips{{margin-top:14px;display:flex;gap:9px}}
.chip{{display:inline-flex;align-items:center;gap:8px;padding:7px 13px 7px 10px;border-radius:9px;
  background:rgba(22,22,27,.6);border:1px solid rgba(255,255,255,.12);font:400 14.5px 'Noto Sans CJK JP';color:{FG}}}
.chip svg,.chip img{{width:16px;height:16px;object-fit:contain}}
.quote{{position:absolute;left:326px;bottom:30px;font:400 15px 'DejaVu Sans Mono',monospace;color:{FG2}}}
.quote i{{font-style:normal;color:{PINK}}}
.cur{{display:inline-block;width:9px;height:17px;background:{PINK};vertical-align:-3px;margin-left:4px;opacity:.85}}{"body{position:relative}.av,.wave,.cur{visibility:hidden}" if base else ""}
</style></head><body><div class="card">
<div class="bg"></div><div class="shade"></div><div class="shade2"></div>
<svg class="av" viewBox="0 0 260 260">
  <defs><clipPath id="c"><path d="{ck_inner}"/></clipPath></defs>
  <path d="{ck_outer}" fill="{PINK}" fill-opacity=".42"/>
  <image href="avatar.jpg" x="10" y="10" width="240" height="240" clip-path="url(#c)" preserveAspectRatio="xMidYMid slice"/>
</svg>
<div class="txt">
  <div class="lab"><b>横顔</b> &nbsp;·&nbsp; PROFILE &nbsp;/&nbsp; README.md</div>
  <div class="hi">Hi, I'm</div>
  <div class="name">LuYishan-4</div>
  <svg class="wave" width="204" height="14" viewBox="0 0 204 14"><path d="{wv}" fill="none" stroke="{PINK}" stroke-width="1.6" stroke-linecap="round"/></svg>
  <div class="sub">high school student · Linux C++ / Wayland / KWin</div>
  <div class="chips">{chip("cachyos", "CachyOS")}{chip("wayland", "Wayland · KWin")}{chip("flag", "CTF player")}</div>
</div>
<div class="quote"><i>❯</i> i use cachy os btw :)<span class="cur"></span></div>
</div>{MEASURE_JS if base else ""}</body></html>"""


MEASURE_JS = """<script>document.fonts.ready.then(()=>{const o={};for(const k of ['av','wave','cur','name']){
const r=document.querySelector('.'+k).getBoundingClientRect();o[k]=[r.left,r.top,r.width,r.height]}
const p=document.createElement('pre');p.id='boxes';p.textContent=JSON.stringify(o);document.body.appendChild(p)})</script>"""


def chrome():
    import shutil
    for c in ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(c):
            return c
    raise SystemExit("hero.svg needs Chrome/Chromium on PATH")


def hero_svg():
    """hero.svg = static render of hero.html (as WebP) + the animated bits drawn on top."""
    import base64, io, json, re, subprocess
    W, H = 1000, 380
    base = os.path.join(SRC, "hero-base.html")
    shot = os.path.join(SRC, "hero-base.png")
    with open(base, "w") as f:
        f.write(hero_html(base=True))
    try:
        flags = [chrome(), "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files",
                 f"--window-size={W},{H}", "--virtual-time-budget=4000"]
        dom = subprocess.run(flags + ["--dump-dom", "file://" + base], capture_output=True, text=True, check=True).stdout
        box = json.loads(re.search(r'<pre id="boxes">(.*?)</pre>', dom).group(1))
        subprocess.run(flags + ["--force-device-scale-factor=2", "--default-background-color=00000000",
                                f"--screenshot={shot}", "file://" + base], capture_output=True, check=True)
        buf = io.BytesIO()
        Image.open(shot).save(buf, "WEBP", quality=88, method=6)
    finally:
        for f in (base, shot):
            if os.path.exists(f):
                os.remove(f)
    b64 = lambda raw, mime: f"data:{mime};base64," + base64.b64encode(raw).decode()
    bg = b64(buf.getvalue(), "image/webp")
    av = b64(open(os.path.join(SRC, "avatar.jpg"), "rb").read(), "image/jpeg")

    ax, ay = box["av"][0], box["av"][1]
    wx, wy = box["wave"][0], box["wave"][1]
    cx, cy, cw, chh = box["cur"]
    nx, ny, nw, nh = box["name"]
    s = [svg_open(W, H, "Hi, I'm LuYishan-4 — i use cachy os btw :)")]
    s.append(f'<image width="{W}" height="{H}" href="{bg}"/>')
    # avatar: the cookie outline turns slowly while the face stays upright
    s.append(f'<g transform="translate({ax:.1f},{ay:.1f})"><g class="pop">'
             f'<defs><clipPath id="av"><path class="spin" style="animation-duration:40s" d="{cookie(130, 130, 117, n=12, a=0.045)}"/></clipPath></defs>'
             f'<path class="spin" style="animation-duration:40s" d="{cookie(130, 130, 128, n=12, a=0.045)}" fill="{PINK}" fill-opacity=".42"/>'
             f'<image href="{av}" x="10" y="10" width="240" height="240" clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/></g></g>')
    # wave under the name scrolls one period at a time
    s.append(f'<g transform="translate({wx:.1f},{wy:.1f})"><defs><clipPath id="wv"><rect x="1" y="0" width="198" height="14"/></clipPath></defs>'
             f'<g clip-path="url(#wv)"><g class="flow" style="--p:-14px;animation-duration:1.4s">'
             f'<path d="{wave(2, 8, 214)}" fill="none" stroke="{PINK}" stroke-width="1.6" stroke-linecap="round"/></g></g></g>')
    # terminal cursor
    s.append(f'<rect class="blink" x="{cx:.1f}" y="{cy:.1f}" width="{cw:.1f}" height="{chh:.1f}" fill="{PINK}" fill-opacity=".85"/>')
    # sparkles around the name
    for i, (sx, sy, r) in enumerate([(nx + nw + 16, ny + 6, 7), (nx + nw + 34, ny + 26, 4.5), (nx + nw + 6, ny + 44, 3.2)]):
        s.append(f'<path class="tw"{d(i * .8)} d="{star4(sx, sy, r)}" fill="{FG}" fill-opacity=".9"/>')
    s.append(sheen("hs", 0, 0, W, H, 28, op=0.07, band=260, delay=1.5, dur=8))
    s.append("</svg>")
    return "".join(s)


def main():
    # avatar crop (face + hair clips + brush lettering behind)
    im = Image.open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SRC, "original.jpg")).convert("RGB")
    im.resize((2318, round(2318 * im.height / im.width)), Image.LANCZOS).save(os.path.join(SRC, "bg.jpg"), quality=88)
    with open(os.path.join(SRC, "hero.html"), "w") as f:
        f.write(hero_html())

    files = {
        "about.svg": about_card(),
        "stack.svg": stack_card(),
        "project-lunadash.svg": project_card("LunaDash", "A Wayland desktop environment for Linux", "WLROOTS · WAYLAND COMPOSITOR", "机上", "desktop", tile=luna_tile(28, 28, 60)),
        "project-cursor.svg": project_card("Animated Cursor", "Build your OS cursor with HTML, CSS & JS", "C++20 · QT QUICK · ULTRALIGHT", "矢印", "cursor", tile=cursor_tile(28, 28, 60)),
        "divider-projects.svg": divider("04", "PROJECTS", "作品"),
        "hero.svg": hero_svg(),
    }
    for name, content in files.items():
        with open(os.path.join(OUT, name), "w") as f:
            f.write(content)
    print("ok", sorted(files))


if __name__ == "__main__":
    main()
