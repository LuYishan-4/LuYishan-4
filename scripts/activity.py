#!/usr/bin/env python3
"""Render GitHub activity + streak cards as SVG (stdlib only).

Usage:
  GITHUB_TOKEN=... python3 scripts/activity.py <out_dir> [--user LuYishan-4]
  python3 scripts/activity.py <out_dir> --demo     # sample data, for previewing
"""
import datetime as dt
import html
import json
import math
import os
import sys
import urllib.request

USER = "LuYishan-4"

# ---------- palette / fonts (same as the other cards) ----------
BG, BG_A = "#16161b", "0.88"
LINE = "rgba(255,255,255,0.09)"
FG, FG2, MUTED = "#ececf0", "#c9c9d1", "#8a8a94"
PINK, CYAN = "#f2a7bc", "#8fd3e0"
LANG_COLORS = [PINK, CYAN, "#c9b8f0", "#e6dc8f", "#a0a0aa", "#6e6e78"]
SERIF = "'Source Serif 4','Source Serif Pro','Noto Serif','Noto Serif CJK JP',Georgia,'Times New Roman',serif"
SANS = "'Inter','Segoe UI','Noto Sans','Noto Sans CJK JP','Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','IBM Plex Mono','Cascadia Code','SF Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace"
CJK = "'Noto Sans CJK JP','Hiragino Sans','Yu Gothic','Microsoft JhengHei','Noto Sans CJK TC',sans-serif"

ICONS = {
    "chart": '<path d="M4 20V11M10 20V5M16 20v-6M21 20H3"/>',
    "star": '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.8l-5.2 2.8 1-5.8-4.3-4.1 5.9-.8z"/>',
    "pulse": '<path d="M3 12h4l2.5-6 5 12 2.5-6h4"/>',
    "book": '<path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19v15H6.5A1.5 1.5 0 0 0 5 19.5z"/><path d="M5 19.5A1.5 1.5 0 0 0 6.5 21H19"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.3c2.1.7 3.5 2.8 3.5 5.7"/>',
    "flame": '<path d="M12 3c.8 3.6 5 5.4 5 10.2A5 5 0 0 1 7 13.2c0-2.4 1.3-3.9 2.4-4.9.2 1.8 1 2.8 2.1 3.3C11.3 9 11.4 5.8 12 3z"/>',
    "trophy": '<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H4.5a3 3 0 0 0 3.6 4M16 6h3.5a3 3 0 0 1-3.6 4M12 13v4M8.5 20.5h7M9.5 17h5v3.5h-5z"/>',
}


def esc(s):
    return html.escape(str(s), quote=True)


def icon(name, x, y, size=20, color=PINK, sw=1.8):
    s = size / 24
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.4f})" fill="none" stroke="{color}" '
            f'stroke-width="{sw:.2f}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def cookie(cx, cy, r, n=8, a=0.07, steps=240):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        rr = r * (1 + a * math.cos(n * t))
        pts.append(f"{cx + rr * math.cos(t):.2f},{cy + rr * math.sin(t):.2f}")
    return "M" + " L".join(pts) + " Z"


# motion: CSS inside the SVG (GitHub plays it in <img>); one animation per element, so nest <g>s
ANIM_CSS = """<style>
@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes breathe{0%,100%{fill-opacity:.13}50%{fill-opacity:.32}}
@keyframes ring{0%,100%{stroke-opacity:1}50%{stroke-opacity:.15}}
@keyframes grow{from{transform:scaleX(0)}to{transform:none}}
@keyframes flick{0%,100%{transform:none}25%{transform:scale(1.07,.94) rotate(-4deg)}50%{transform:scale(.95,1.06) rotate(3deg)}75%{transform:scale(1.03,.97) rotate(-1deg)}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}
@keyframes sweep{0%{transform:translateX(0)}55%,100%{transform:translateX(var(--d))}}
.up{animation:up .8s cubic-bezier(.2,.7,.2,1) both}
.pop{transform-box:fill-box;transform-origin:center;animation:pop .5s cubic-bezier(.2,.8,.3,1.3) both}
.fade{animation:fade 1s ease both}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 26s linear infinite}
.breathe{animation:breathe 3.6s ease-in-out infinite}
.ring{animation:ring 1.6s ease-in-out infinite}
.grow{transform-box:fill-box;transform-origin:left center;animation:grow 1.1s cubic-bezier(.2,.7,.2,1) both}
.flick{transform-box:fill-box;transform-origin:50% 90%;animation:flick 1.3s ease-in-out infinite}
.bob{animation:bob 3s ease-in-out infinite}
.sweep{animation:sweep 7s cubic-bezier(.45,0,.55,1) infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""


def dl(sec):
    return f' style="animation-delay:{sec:.2f}s"'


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


def svg_open(w, h, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>' + ANIM_CSS +
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="24" fill="{BG}" fill-opacity="{BG_A}" stroke="{LINE}"/>')


def header(w, icon_name, title, num, label, kanji):
    lab = f"{num}  {label}"
    lab_w = len(lab) * 8.4 + 10
    lx = w - 32 - 40 - 60 - lab_w
    l0, l1 = lx + lab_w, w - 32 - 40
    return (f'<path class="spin" d="{cookie(52, 52, 22)}" fill="{PINK}" fill-opacity="0.16"/>'
            + f'<g class="pop"{dl(.1)}>' + icon(icon_name, 41, 41, 22) + '</g>'
            + f'<g class="up"{dl(.05)}><text x="90" y="62" font-family="{SERIF}" font-size="28" font-weight="600" fill="{FG}">{esc(title)}</text></g>'
            + f'<g class="fade"{dl(.3)}>'
            + f'<text x="{w - 32}" y="58" text-anchor="end" font-family="{CJK}" font-size="14" fill="{MUTED}">{esc(kanji)}</text>'
            + f'<text x="{lx:.0f}" y="57" font-family="{MONO}" font-size="12" letter-spacing="2.4" fill="{MUTED}">{esc(lab)}</text>'
            + f'<path d="M{l0:.0f} 53H{l1:.0f}M{l1:.0f} 48v10" stroke="{MUTED}" stroke-opacity=".55" stroke-width="1"/></g>')


# ---------- data ----------
QUERY = """
query($login:String!, $from:DateTime!, $to:DateTime!, $cursor:String) {
  user(login:$login) {
    followers { totalCount }
    repositories(first:100, after:$cursor, ownerAffiliations:OWNER, privacy:PUBLIC) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        isFork
        stargazerCount
        languages(first:10, orderBy:{field:SIZE, direction:DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection(from:$from, to:$to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def gql(token, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def fetch(user, token):
    now = dt.datetime.now(dt.timezone.utc)
    frm = now - dt.timedelta(days=364)
    v = {"login": user, "from": frm.isoformat(), "to": now.isoformat(), "cursor": None}
    stars, langs, repos, days, followers, total_repos = 0, {}, [], {}, 0, 0
    first = True
    while True:
        u = gql(token, v)
        if first:
            followers = u["followers"]["totalCount"]
            total_repos = u["repositories"]["totalCount"]
            for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]:
                for d in w["contributionDays"]:
                    days[d["date"]] = d["contributionCount"]
            first = False
        for n in u["repositories"]["nodes"]:
            if n["isFork"]:
                continue
            stars += n["stargazerCount"]
            for e in n["languages"]["edges"]:
                langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
        pi = u["repositories"]["pageInfo"]
        if not pi["hasNextPage"]:
            break
        v["cursor"] = pi["endCursor"]
    return {"stars": stars, "repos": total_repos, "followers": followers, "langs": langs, "days": days,
            "today": now.date()}


def demo():
    import random
    random.seed(7)
    today = dt.date(2026, 12, 3)
    days = {}
    for i in range(365):
        d = today - dt.timedelta(days=i)
        days[d.isoformat()] = 0 if random.random() < 0.25 else random.choice([1, 2, 3, 4, 6, 9, 14])
    for i in range(12):
        days[(today - dt.timedelta(days=i)).isoformat()] = random.choice([2, 3, 5, 8, 12])
    return {"stars": 42, "repos": 18, "followers": 37, "days": days, "today": today,
            "langs": {"C++": 61000, "QML": 22000, "C": 9000, "TypeScript": 5200, "Python": 3100, "Shell": 900, "CMake": 700}}


# ---------- stats ----------
def compute(data):
    today, days = data["today"], data["days"]
    get = lambda d: days.get(d.isoformat(), 0)
    jan1 = dt.date(today.year, 1, 1)
    this_year = sum(c for k, c in days.items() if dt.date.fromisoformat(k) >= jan1)
    # current streak: a quiet "today" doesn't break it yet
    d = today if get(today) else today - dt.timedelta(days=1)
    cur = 0
    while get(d) > 0:
        cur += 1
        d -= dt.timedelta(days=1)
    longest = run = 0
    d = jan1
    while d <= today:
        run = run + 1 if get(d) else 0
        longest = max(longest, run)
        d += dt.timedelta(days=1)
    return this_year, cur, longest


def fmt(n):
    return f"{n:,}"


# ---------- render ----------
def level_fill(c):
    if c <= 0:
        return "#ffffff", 0.05
    for lim, op in ((2, 0.26), (5, 0.45), (9, 0.66)):
        if c <= lim:
            return PINK, op
    return PINK, 0.88


def activity_svg(data):
    W = 1000
    this_year, _, _ = compute(data)
    s = [header(W, "chart", "GitHub activity", "03", "ACTIVITY", "活動")]
    # stat tiles
    tiles = [("star", fmt(data["stars"]), "Stars earned"), ("pulse", fmt(this_year), "Contributions this year"),
             ("book", fmt(data["repos"]), "Public repos"), ("users", fmt(data["followers"]), "Followers")]
    for i, (ic, num, lab) in enumerate(tiles):
        x, y = 24 + (i % 2) * 244, 96 + (i // 2) * 112
        s.append(f'<g class="up"{dl(.2 + i * .1)}>')
        s.append(f'<rect x="{x}" y="{y}" width="232" height="100" rx="16" fill="#ffffff" fill-opacity="0.045"/>')
        s.append(f'<path class="breathe"{dl(i * .7)} d="{cookie(x + 36, y + 38, 17)}" fill="{PINK}" fill-opacity="0.16"/>')
        s.append(icon(ic, x + 27, y + 29, 18))
        s.append(f'<text x="{x + 64}" y="{y + 50}" font-family="{SANS}" font-size="30" font-weight="700" fill="{FG}">{esc(num)}</text>')
        s.append(f'<text x="{x + 20}" y="{y + 82}" font-family="{SANS}" font-size="14" fill="{MUTED}">{esc(lab)}</text>')
        s.append('</g>')
    # last 21 days, Sunday-first weeks
    cx0, cw, cg, ch, rg = 530, 56, 9, 44, 10
    s.append(f'<text x="{cx0}" y="108" font-family="{MONO}" font-size="12" letter-spacing="2.4" fill="{MUTED}">LAST 21 DAYS</text>')
    s.append(f'<text x="{W - 24}" y="108" text-anchor="end" font-family="{CJK}" font-size="13" fill="{MUTED}">三週</text>')
    for i, wd in enumerate("SMTWTFS"):
        s.append(f'<text x="{cx0 + i * (cw + cg) + cw / 2}" y="132" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MUTED}">{wd}</text>')
    today = data["today"]
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 14)
    for k in range(21):
        d = start + dt.timedelta(days=k)
        x, y = cx0 + (k % 7) * (cw + cg), 144 + (k // 7) * (ch + rg)
        s.append(f'<g class="pop" style="animation-delay:{.4 + k * .035:.3f}s">')
        if d > today:
            s.append(f'<rect x="{x + .5}" y="{y + .5}" width="{cw - 1}" height="{ch - 1}" rx="11" fill="none" '
                     f'stroke="#ffffff" stroke-opacity=".16" stroke-dasharray="4 4"/></g>')
            continue
        c = data["days"].get(d.isoformat(), 0)
        col, op = level_fill(c)
        s.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="11" fill="{col}" fill-opacity="{op}"/>')
        if d == today:
            s.append(f'<rect x="{x - 2.5}" y="{y - 2.5}" width="{cw + 5}" height="{ch + 5}" rx="13" fill="none" stroke="{FG}" stroke-width="1.5" class="ring"/>')
        tc = BG if op >= 0.66 else (FG if c else MUTED)
        s.append(f'<text x="{x + cw / 2}" y="{y + ch / 2 + 4.5}" text-anchor="middle" font-family="{SANS}" font-size="13" '
                 f'font-weight="600" fill="{tc}"><title>{d.isoformat()}: {c} contributions</title>{d.day}</text></g>')
    # languages
    y = 348
    s.append(f'<text x="24" y="{y}" font-family="{MONO}" font-size="12" letter-spacing="2.4" fill="{MUTED}">LANGUAGES ACROSS MY REPOSITORIES</text>')
    s.append(f'<text x="{W - 24}" y="{y}" text-anchor="end" font-family="{CJK}" font-size="13" fill="{MUTED}">言語</text>')
    langs = sorted(data["langs"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = sum(v for _, v in langs[5:])
    if rest:
        top.append(("Other", rest))
    bx, bw, gap, by = 24, W - 48, 6, y + 16
    usable = bw - gap * (len(top) - 1)
    x = bx
    for i, (name, v) in enumerate(top):
        segw = max(usable * v / total, 10)
        if i == len(top) - 1:
            segw = bx + bw - x
        s.append(f'<rect class="grow" style="animation-delay:{1.0 + i * .12:.2f}s" x="{x:.1f}" y="{by}" width="{segw:.1f}" height="12" rx="6" fill="{LANG_COLORS[i % len(LANG_COLORS)]}"/>')
        x += segw + gap
    lx, ly = 24, by + 42
    for i, (name, v) in enumerate(top):
        label = f"{name} {v * 100 / total:.1f}%"
        wlab = len(label) * 8.2 + 34
        if lx + wlab > W - 24:
            lx, ly = 24, ly + 26
        s.append(f'<g class="up" style="animation-delay:{1.3 + i * .1:.2f}s"><circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{LANG_COLORS[i % len(LANG_COLORS)]}"/>')
        s.append(f'<text x="{lx + 16}" y="{ly}" font-family="{SANS}" font-size="14" fill="{FG2}">{esc(name)} '
                 f'<tspan fill="{MUTED}">{v * 100 / total:.1f}%</tspan></text></g>')
        lx += wlab
    H = ly + 28
    s.append(sheen("cd", 0, 0, W, H, 24, delay=3, dur=9))
    return svg_open(W, H, "GitHub activity") + "".join(s) + "</svg>"


def streak_svg(data):
    W, H = 1000, 222
    _, cur, longest = compute(data)
    s = [svg_open(W, H, "Streak"), header(W, "flame", "Streak", "03", "STREAK", "連続")]
    for i, (ic, n, lab) in enumerate([("flame", cur, "Current streak"), ("trophy", longest, "Longest this year")]):
        x, y, w = 24 + i * 482, 96, 470
        hi = i == 0
        s.append(f'<g class="up"{dl(.2 + i * .15)}>')
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="102" rx="18" fill="{FG if hi else "#ffffff"}" fill-opacity="{1 if hi else 0.045}"/>')
        if hi:
            s.append(sheen("hl", x, y, w, 102, 18, color=PINK, op=0.5, band=180, delay=1.2, dur=5))
        s.append(f'<path class="spin" d="{cookie(x + 58, y + 51, 28, n=9, a=0.08)}" fill="{BG if hi else PINK}" fill-opacity="{1 if hi else 0.16}"/>')
        s.append(f'<g class="{"flick" if hi else "bob"}">' + icon(ic, x + 44, y + 37, 28, color=PINK, sw=1.7) + '</g>')
        num = str(n)
        s.append(f'<text x="{x + 106}" y="{y + 56}" font-family="{SANS}" font-size="40" font-weight="700" fill="{BG if hi else FG}">{num}'
                 f'<tspan font-size="18" font-weight="500" dx="8">{"day" if n == 1 else "days"}</tspan></text>')
        s.append(f'<text x="{x + 106}" y="{y + 81}" font-family="{SANS}" font-size="14" fill="{"#55555f" if hi else MUTED}">{esc(lab)}</text>')
        s.append('</g>')
    s.append("</svg>")
    return "".join(s)


def main():
    args = sys.argv[1:]
    out = args[0] if args and not args[0].startswith("--") else "dist"
    user = args[args.index("--user") + 1] if "--user" in args else USER
    if "--demo" in args:
        data = demo()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set (or pass --demo)")
        data = fetch(user, token)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "activity.svg"), "w") as f:
        f.write(activity_svg(data))
    with open(os.path.join(out, "streak.svg"), "w") as f:
        f.write(streak_svg(data))
    print("wrote", out)


if __name__ == "__main__":
    main()
