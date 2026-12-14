#!/usr/bin/env python3
"""Builds the Web3Bull GitHub profile card.

Outputs (next to this file):
  card-dark.svg / card-light.svg   terminal-style info card with dot-art panel
  map-dark.svg  / map-light.svg    animated contribution map

Data: contribution numbers come from the GitHub GraphQL API when a token is
set (GH_TOKEN or GITHUB_TOKEN), otherwise from contributions.json.

    python3 generate.py                 # bull dot-art
    python3 generate.py --photo me.jpg  # dot-art from a portrait photo instead

Needs Pillow and numpy.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import random
import subprocess
import tempfile
import urllib.request
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = pathlib.Path(__file__).parent
USER = "web3bul"

# ── Content ──────────────────────────────────────────────────────────────────────────
HANDLE = "benjamin@web3bull"
HEADER = [
    ("Role", "AI Engineer + Web3 Creator + Media Founder"),
    ("Status", "Building Afro Play + exploring AI"),
    ("Uptime", "4+ yrs scaling projects"),
    ("Host", "Working globally"),
    ("Company", "The Bull Technologies Ltd"),
]
ABOUT = [
    "Maths grad. Made my first money on airdrops,",
    "then learned community, marketing and content.",
    "Now I build media and free tools for African Web3.",
]
SKILLS = ["Content", "Community", "Marketing", "Video", "Social"]
TOOLS = [
    ("AI", ["Claude", "Claude Code", "OpenRouter", "Rerun", "Local LLMs"]),
    ("AI Media", ["Higgsfield", "Kling", "Runway", "Veo"]),
    ("Content", ["DaVinci Resolve", "CapCut", "OBS", "Buffer", "Figma"]),
]
STACK = [
    ("Frontend", ["TypeScript", "JavaScript", "HTML/CSS"]),
    ("Backend", ["Claude API", "CoinGecko API", "Telegram Bot API"]),
    ("Deploy", ["Vercel", "Docker", "Telegram Mini Apps"]),
]
BUILDS = [
    ("Afro Play", "African Web3 media hub"),
    ("Onchain Africa", "Live builder interviews"),
    ("E-Signature", "Free PDF signer"),
    ("HD Status", "HD WhatsApp Status prep"),
    ("R & B", "Telegram word-duel game"),
]
CONTACT = [
    ("X", "@UdousoBenjamin"),
    ("TikTok", "@web3bull"),
    ("Telegram", "@web3bul"),
]

# ── Theme ────────────────────────────────────────────────────────────────────────────
THEMES = {
    "dark": dict(bg="#0d1117", card="#11161d", panel="#0b0f14", border="#232b36",
                 text="#e6edf3", muted="#7d8590", faint="#3a4350", accent="#22c55e",
                 accent2="#f5b83d", dot="#e6edf3", chip="#18202a",
                 levels=["#161b22", "#0f3d24", "#166534", "#16a34a", "#4ade80"]),
    "light": dict(bg="#ffffff", card="#fbfaf6", panel="#f3f1ea", border="#e4e0d5",
                  text="#1c1f23", muted="#6b6f76", faint="#c9c4b8", accent="#15803d",
                  accent2="#b7791f", dot="#1c1f23", chip="#f0ede4",
                  levels=["#ece9e0", "#bbf7d0", "#4ade80", "#16a34a", "#14532d"]),
}
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
FS = 12.5            # font size
CW = FS * 0.6        # monospace char width
LH = 17              # line height

W = 900
PANEL_X, PANEL_Y, PANEL_W, PANEL_H = 22, 22, 300, 470
TX = 352             # text column x
COLS = int((W - TX - 22) / CW)  # chars per text row


# ── Dot art ──────────────────────────────────────────────────────────────────────────
def bull_density(w, h):
    """Geometric front-facing bull head as a density map (0..1)."""
    s = 4
    img = Image.new("L", (w * s, h * s), 0)
    d = ImageDraw.Draw(img)
    S = lambda pts: [(x * w * s, y * h * s) for x, y in pts]
    # horns
    d.polygon(S([(0.30, 0.34), (0.14, 0.27), (0.05, 0.15), (0.06, 0.06), (0.12, 0.17),
                 (0.22, 0.24), (0.34, 0.27)]), fill=235)
    d.polygon(S([(0.70, 0.34), (0.86, 0.27), (0.95, 0.15), (0.94, 0.06), (0.88, 0.17),
                 (0.78, 0.24), (0.66, 0.27)]), fill=235)
    # ears
    d.polygon(S([(0.30, 0.36), (0.10, 0.36), (0.04, 0.42), (0.16, 0.46), (0.31, 0.44)]), fill=150)
    d.polygon(S([(0.70, 0.36), (0.90, 0.36), (0.96, 0.42), (0.84, 0.46), (0.69, 0.44)]), fill=150)
    # head
    d.polygon(S([(0.30, 0.26), (0.70, 0.26), (0.72, 0.42), (0.64, 0.66), (0.60, 0.80),
                 (0.40, 0.80), (0.36, 0.66), (0.28, 0.42)]), fill=135)
    # brow ridge + forehead tuft
    d.polygon(S([(0.30, 0.26), (0.70, 0.26), (0.66, 0.36), (0.50, 0.32), (0.34, 0.36)]), fill=200)
    d.polygon(S([(0.44, 0.26), (0.50, 0.33), (0.56, 0.26)]), fill=240)
    # nose bridge shading
    d.polygon(S([(0.45, 0.36), (0.55, 0.36), (0.57, 0.66), (0.43, 0.66)]), fill=95)
    # muzzle
    d.ellipse(S([(0.36, 0.66), (0.64, 0.90)]), fill=175)
    # eyes, nostrils, ring
    d.polygon(S([(0.33, 0.44), (0.42, 0.42), (0.40, 0.47)]), fill=0)
    d.polygon(S([(0.67, 0.44), (0.58, 0.42), (0.60, 0.47)]), fill=0)
    d.ellipse(S([(0.41, 0.75), (0.47, 0.81)]), fill=0)
    d.ellipse(S([(0.53, 0.75), (0.59, 0.81)]), fill=0)
    d.arc(S([(0.44, 0.80), (0.56, 0.93)]), 0, 180, fill=255, width=int(0.012 * w * s))
    img = img.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(img).astype(float) / 255
    # soft vertical gradient so the lower muzzle reads as lit
    yy = np.linspace(0, 1, h)[:, None]
    return np.clip(a * (1.05 - 0.25 * yy), 0, 1) ** 1.25


def photo_density(path, w, h):
    photo = ImageOps.exif_transpose(Image.open(path)).convert("L")
    photo = ImageOps.fit(photo, (w, h), Image.LANCZOS, centering=(0.5, 0.35))
    photo = ImageOps.autocontrast(photo, cutoff=2)
    lum = np.asarray(photo).astype(float) / 255
    return (1 - lum) ** 2.2


def stipple(density, n, seed=11):
    rnd = random.Random(seed)
    h, w = density.shape
    dots = []
    while len(dots) < n:
        x, y = rnd.uniform(0, w - 1), rnd.uniform(0, h - 1)
        if rnd.random() < density[int(y), int(x)]:
            dots.append((x, y))
    return dots


CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".html", ".css", ".scss", ".py",
            ".sol", ".sh", ".sql", ".vue", ".svelte", ".go", ".rs"}
SKIP_DIRS = {"node_modules", "dist", "build", ".next", ".git", "vendor", "coverage", ".vercel", "out"}


def count_loc(token):
    """Non-blank lines of code across the user's public, non-fork repos."""
    req = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner",
                                 headers={"Authorization": f"bearer {token}"} if token else {})
    repos = [r["name"] for r in json.load(urllib.request.urlopen(req, timeout=20)) if not r["fork"]]
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name in repos:
            dest = pathlib.Path(tmp) / name
            subprocess.run(["git", "clone", "-q", "--depth", "1",
                            f"https://github.com/{USER}/{name}", str(dest)], check=False)
            for root, dirs, files in os.walk(dest):
                dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
                for f in files:
                    if (os.path.splitext(f)[1].lower() not in CODE_EXT
                            or f.endswith((".min.js", ".min.css"))):
                        continue
                    lines = [l for l in open(os.path.join(root, f), errors="ignore") if l.strip()]
                    if any(len(l) > 1000 for l in lines):  # minified or generated
                        continue
                    total += len(lines)
    return total


def short(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.1f}K" if n >= 1e3 else str(n)


# ── Data ─────────────────────────────────────────────────────────────────────────────
def fetch_data():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    cache = ROOT / "contributions.json"
    if not token:
        return json.loads(cache.read_text())
    q = """query($u:String!){user(login:$u){
      repositories(privacy:PUBLIC,ownerAffiliations:OWNER){totalCount}
      contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    try:
        u = json.load(urllib.request.urlopen(req, timeout=20))["data"]["user"]
    except Exception as e:  # offline or bad token: keep the last numbers
        print(f"GitHub API unavailable ({e}); using contributions.json")
        return json.loads(cache.read_text())
    lvl = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    cal = u["contributionsCollection"]["contributionCalendar"]
    data = {
        "repos": u["repositories"]["totalCount"],
        "total": cal["totalContributions"],
        "days": [[d["date"], lvl[d["contributionLevel"]], d["contributionCount"]]
                 for wk in cal["weeks"] for d in wk["contributionDays"]],
    }
    try:
        data["loc"] = count_loc(token)
    except Exception as e:
        print(f"Line count failed ({e}); keeping last value")
        data["loc"] = json.loads(cache.read_text()).get("loc", 0)
    cache.write_text(json.dumps(data))
    return data


# ── SVG helpers ──────────────────────────────────────────────────────────────────────
def row(y, left, right, t, delay, left_color=None, right_color=None, leader=True):
    """One full-width line: label .... value, stretched to the exact column width."""
    gap = COLS - len(left) - len(right) - 2
    fill = ("." * gap) if leader else (" " * gap)
    lc = left_color or t["accent"]
    rc = right_color or t["text"]
    return (f'<text x="{TX}" y="{y}" textLength="{COLS * CW:.1f}" lengthAdjust="spacing" '
            f'class="ln" style="animation-delay:{delay:.2f}s">'
            f'<tspan fill="{lc}">{escape(left)}</tspan>'
            f'<tspan fill="{t["faint"]}"> {fill} </tspan>'
            f'<tspan fill="{rc}">{escape(right)}</tspan></text>')


def section(y, title, t, delay):
    rule = "─" * (COLS - len(title) - 3)
    return (f'<text x="{TX}" y="{y}" textLength="{COLS * CW:.1f}" lengthAdjust="spacing" '
            f'class="ln" style="animation-delay:{delay:.2f}s">'
            f'<tspan fill="{t["faint"]}">─ </tspan><tspan fill="{t["text"]}" font-weight="700">'
            f'{escape(title)}</tspan><tspan fill="{t["faint"]}"> {rule}</tspan></text>')


def chips(x, y, items, t, delay, max_x=W - 22):
    out, cx, cy = [], x, y
    for it in items:
        cw = len(it) * CW * 0.92 + 14
        if cx + cw > max_x:
            cx, cy = x, cy + 21
        out.append(f'<g class="ln" style="animation-delay:{delay:.2f}s">'
                   f'<rect x="{cx:.1f}" y="{cy - 13}" width="{cw:.1f}" height="18" rx="5" '
                   f'fill="{t["chip"]}" stroke="{t["border"]}"/>'
                   f'<text x="{cx + 7:.1f}" y="{cy}" font-size="{FS * 0.92:.1f}" fill="{t["text"]}">'
                   f'{escape(it)}</text></g>')
        cx += cw + 6
    return out, cy


# ── Card ─────────────────────────────────────────────────────────────────────────────
def build_card(t, dots, dw, dh, data):
    body, y, d = [], 44, 0.25
    step = 0.06

    body.append(f'<text x="{TX}" y="{y}" class="ln" fill="{t["text"]}" font-weight="700">'
                f'<tspan fill="{t["accent"]}">{HANDLE.split("@")[0]}</tspan>'
                f'<tspan fill="{t["muted"]}">@</tspan>{HANDLE.split("@")[1]}</text>')
    y += LH
    for k, v in HEADER:
        d += step; body.append(row(y, k, v, t, d)); y += LH

    y += 10; d += step
    body.append(section(y, "About", t, d)); y += LH + 2
    for line in ABOUT:
        d += step
        body.append(f'<text x="{TX}" y="{y}" class="ln" fill="{t["muted"]}" '
                    f'style="animation-delay:{d:.2f}s">{escape(line)}</text>')
        y += LH

    y += 10; d += step
    body.append(section(y, "What I do", t, d)); y += LH + 4
    d += step
    out, y = chips(TX, y, SKILLS, t, d); body += out; y += LH + 6

    for title, groups in (("Tools", TOOLS), ("Stack", STACK)):
      d += step
      body.append(section(y, title, t, d)); y += LH + 4
      for label, items in groups:
        d += step
        body.append(f'<text x="{TX}" y="{y}" class="ln" fill="{t["accent"]}" '
                    f'style="animation-delay:{d:.2f}s">{escape(label)}</text>')
        out, y = chips(TX + 92, y, items, t, d); body += out; y += 21
      y += 6

    d += step
    body.append(section(y, "Builds", t, d)); y += LH + 2
    for k, v in BUILDS:
        d += step; body.append(row(y, k, v, t, d)); y += LH

    y += 10; d += step
    body.append(section(y, "Contact", t, d)); y += LH + 2
    for k, v in CONTACT:
        d += step; body.append(row(y, k, v, t, d)); y += LH

    y += 10; d += step
    body.append(f'<text x="{TX}" y="{y}" class="ln" style="animation-delay:{d:.2f}s">'
                f'<tspan fill="{t["accent"]}">{HANDLE}</tspan><tspan fill="{t["muted"]}">:~$ </tspan>'
                f'<tspan class="cur" fill="{t["accent"]}">█</tspan></text>')
    text_bottom = y + 18

    # stats row under the panel
    stats = [(str(data["repos"]), "public repos"), (f'{data["total"]:,}', "contributions"),
             (short(data.get("loc", 0)), "lines of code"), ("NG", "built in Lagos")]
    panel_h = max(PANEL_H, text_bottom - PANEL_Y - 70)
    sy = PANEL_Y + panel_h + 12
    sw = (PANEL_W - 3 * 8) / 4
    st = []
    for i, (n, lab) in enumerate(stats):
        sx = PANEL_X + i * (sw + 8)
        st.append(f'<g class="ln" style="animation-delay:{0.4 + i * 0.1:.2f}s">'
                  f'<rect x="{sx:.1f}" y="{sy}" width="{sw:.1f}" height="48" rx="6" '
                  f'fill="{t["panel"]}" stroke="{t["border"]}"/>'
                  f'<text x="{sx + sw / 2:.1f}" y="{sy + 22}" text-anchor="middle" font-size="15" '
                  f'font-weight="700" fill="{t["text"]}">{n}</text>'
                  f'<text x="{sx + sw / 2:.1f}" y="{sy + 38}" text-anchor="middle" font-size="8.5" '
                  f'fill="{t["muted"]}">{lab}</text></g>')
    H = int(max(sy + 48, text_bottom) + 22)

    # dot-art panel
    ox = PANEL_X + (PANEL_W - dw) / 2
    oy = PANEL_Y + 28 + (panel_h - 28 - dh) / 2
    # dots drawn as zero-length round-capped strokes, grouped into bands that
    # fade in top to bottom (keeps the file small)
    rnd = random.Random(3)
    bands = {}
    for x, y_ in dots:
        b = min(11, int(y_ / dh * 12))
        size = 0 if rnd.random() < 0.6 else 1
        bands.setdefault((b, size), []).append(f"M{ox + x:.0f} {oy + y_:.0f}h0")
    dot_svg = [f'<path d="{"".join(p)}" stroke-width="{1.6 if size == 0 else 2.3}" '
               f'style="animation-delay:{0.2 + b * 0.12:.2f}s"/>'
               for (b, size), p in sorted(bands.items())]
    c = t["accent"]
    px2, py2 = PANEL_X + PANEL_W, PANEL_Y + panel_h
    corners = (f'<path d="M{PANEL_X + 8} {PANEL_Y + 34}v-8h8M{px2 - 16} {PANEL_Y + 26}h8v8'
               f'M{PANEL_X + 8} {py2 - 16}v8h8M{px2 - 16} {py2 - 8}h8v-8" '
               f'stroke="{c}" stroke-width="1.6" fill="none"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}" font-size="{FS}">
<style>
.ln{{opacity:0;animation:in .35s ease-out forwards}}
.dots path{{opacity:0;animation:pop .6s ease-out forwards}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes in{{from{{opacity:0;transform:translateY(3px)}}to{{opacity:1;transform:none}}}}
@keyframes pop{{from{{opacity:0}}to{{opacity:.9}}}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.ln,.dots path{{animation:none;opacity:1}}}}
</style>
<rect width="{W}" height="{H}" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>
<rect x="{PANEL_X}" y="{PANEL_Y}" width="{PANEL_W}" height="{panel_h}" rx="6" fill="{t["panel"]}" stroke="{t["border"]}"/>
<text x="{PANEL_X + 12}" y="{PANEL_Y + 17}" font-size="9" letter-spacing="2" fill="{t["muted"]}">VISUAL.BULL</text>
<text x="{px2 - 12}" y="{PANEL_Y + 17}" font-size="9" letter-spacing="2" fill="{t["accent"]}" text-anchor="end">● LIVE</text>
{corners}
<g class="dots" stroke="{t["dot"]}" stroke-linecap="round" fill="none">{"".join(dot_svg)}</g>
{"".join(st)}
{"".join(body)}
</svg>'''


# ── Contribution map ─────────────────────────────────────────────────────────────────
def build_map(t, data):
    days = sorted(data["days"])
    first = dt.date.fromisoformat(days[0][0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # back to Sunday
    x0, y0 = 22, 56
    n_weeks = ((dt.date.fromisoformat(days[-1][0]) - start).days // 7) + 1
    gap = 3
    cell = round((W - 2 * x0 + gap) / n_weeks - gap, 2)
    cells, months, seen = [], [], set()
    weeks = 0
    for date_s, lvl, cnt in days:
        dte = dt.date.fromisoformat(date_s)
        wk = (dte - start).days // 7
        dow = (dte.weekday() + 1) % 7
        weeks = max(weeks, wk + 1)
        x, y = x0 + wk * (cell + gap), y0 + dow * (cell + gap)
        if dte.day <= 7 and (dte.year, dte.month) not in seen and dow == 0:
            seen.add((dte.year, dte.month))
            months.append(f'<text x="{x}" y="{y0 - 8}" font-size="9" fill="{t["muted"]}">'
                          f'{dte.strftime("%b")}</text>')
        delay = wk * 0.045
        cls = ' class="hot"' if lvl else ""
        title = f"<title>{cnt} contribution{'s' if cnt != 1 else ''} on {date_s}</title>"
        cells.append(f'<rect{cls} x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" '
                     f'fill="{t["levels"][lvl]}" style="animation-delay:{delay:.2f}s">{title}</rect>')
    w = max(W, x0 * 2 + weeks * (cell + gap) - gap)
    h = y0 + 7 * (cell + gap) + 16
    sweep = weeks * 0.045 + 0.6
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}" font-size="{FS}">
<style>
rect.c, g.grid rect{{opacity:0;animation:in .4s ease-out forwards}}
g.grid rect.hot{{animation:in .4s ease-out forwards, glow 2.4s ease-in-out {sweep:.1f}s infinite}}
#bar{{animation:sweep {sweep:.1f}s linear forwards}}
@keyframes in{{from{{opacity:0;transform:scale(.4)}}to{{opacity:1;transform:none}}}}
@keyframes glow{{50%{{opacity:.55}}}}
@keyframes sweep{{from{{transform:translateX(0);opacity:1}}95%{{opacity:1}}to{{transform:translateX({weeks * (cell + gap)}px);opacity:0}}}}
g.grid rect{{transform-box:fill-box;transform-origin:center}}
@media (prefers-reduced-motion:reduce){{g.grid rect{{animation:none;opacity:1}}#bar{{display:none}}}}
</style>
<rect width="{w}" height="{h}" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>
<text x="22" y="24" font-size="9" letter-spacing="2" fill="{t["muted"]}">CONTRIBUTION.MAP</text>
<text x="{w - 22}" y="24" font-size="11" text-anchor="end" fill="{t["muted"]}"><tspan fill="{t["accent"]}" font-weight="700">{data["total"]:,}</tspan> contributions in the last year</text>
{"".join(months)}
<g class="grid">{"".join(cells)}</g>
<rect id="bar" x="{x0 - 4}" y="{y0 - 3}" width="3" height="{7 * (cell + gap) + 2}" rx="1.5" fill="{t["accent"]}"/>
</svg>'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo")
    a = ap.parse_args()
    dw, dh = 280, 420
    dens = photo_density(a.photo, dw, dh) if a.photo else bull_density(dw, dh)
    dots = stipple(dens, 4800)
    data = fetch_data()
    for name, t in THEMES.items():
        (ROOT / f"card-{name}.svg").write_text(build_card(t, dots, dw, dh, data))
        (ROOT / f"map-{name}.svg").write_text(build_map(t, data))
    print(f"ok: {len(dots)} dots, {data['total']} contributions, {data['repos']} repos")


if __name__ == "__main__":
    main()
