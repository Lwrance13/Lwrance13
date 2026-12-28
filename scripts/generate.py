"""Generate the 32-bit RGB / cyberpunk SVG panels used by README.md.

Usage: GITHUB_TOKEN=... python scripts/generate.py
"""
import colorsys
import hashlib
import datetime as dt
import io
import json
import math
import os
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
CONFIG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
USER = CONFIG["username"]
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

W = 840
BG = "#07060f"
PANEL = "#0c0a1c"
GRIDLINE = "#1b1640"
CYAN = "#00f0ff"
MAGENTA = "#ff2bd6"
YELLOW = "#fcee0a"
GREEN = "#39ff14"
RED = "#ff0055"
PURPLE = "#7a5cff"
TEXT = "#e8f7ff"
MUTED = "#8a85b8"
OFF = "#1a1538"
HEAT = ["#0e1f18", "#0b6b3f", "#00a85e", "#00e283", "#00ff9c"]
RAINBOW = [RED, "#ff8a00", YELLOW, GREEN, CYAN, PURPLE, MAGENTA, RED]
FONT = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "10001", "11001", "10101", "10011", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    ">": ["01000", "00100", "00010", "00001", "00010", "00100", "01000"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    " ": ["00000"] * 7,
}

SPRITE_COLORS = {
    "c": CYAN, "m": MAGENTA, "y": YELLOW, "g": GREEN, "r": RED, "p": PURPLE,
    "w": "#ffffff", "o": "#ff8a00", "b": "#3b1c6e", "d": "#0b6b75",
}
SPRITES = {
    "sword": ["......cw", ".....cwc", "....cwc.", ".y.cwc..", "..yyc...", "..myy...", ".m..y...", "m......."],
    "gem": ["..cccc..", ".cwccpc.", "cwccccpp", "cccccppp", ".ccccpp.", "..ccpp..", "...cp...", "........"],
    "potion": ["...ww...", "...bb...", "..w..w..", ".wmmmmw.", ".mmwmmm.", ".mmmmmm.", "..mmmm..", "........"],
    "star": ["...yy...", "...yy...", "yyyyyyyy", ".yywyyy.", "..yyyy..", ".yy..yy.", "yy....yy", "........"],
    "chest": [".oooooo.", "oyyyyyyo", "oooooooo", "oyywwyyo", "ooowwooo", "oyyyyyyo", "oooooooo", "........"],
    "book": [".gggggg.", "gwwwwwwg", "gwggggwg", "gwwwwwwg", "gwggwwwg", "gwwwwwwg", ".gggggg.", "........"],
    "heart": [".rr..rr.", "rrrrrrrr", "rwrrrrrr", "rrrrrrrr", ".rrrrrr.", "..rrrr..", "...rr...", "........"],
    "bolt": ["....cc..", "...cc...", "..cc....", ".cccccc.", "....cc..", "...cc...", "..cc....", "........"],
    "invader_a": ["..x.....x..", "...x...x...", "..xxxxxxx..", ".xx.xxx.xx.", "xxxxxxxxxxx", "x.xxxxxxx.x", "x.x.....x.x", "...xx.xx..."],
    "invader_b": ["..x.....x..", "x..x...x..x", "x.xxxxxxx.x", "xxx.xxx.xxx", "xxxxxxxxxxx", ".xxxxxxxxx.", "..x.....x..", ".x.......x."],
    "runner_a": ["...xx...", "...xx...", "..xxxx..", ".x.xx.x.", "...xx...", "..x..x..", ".x....x.", "........"],
    "runner_b": ["...xx...", "...xx...", "..xxxx..", "..xxx.x.", ".x.xx...", "...xx...", "..x.x...", "........"],
}


# ---------------------------------------------------------------- data

def graphql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        body = json.load(res)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_user():
    return graphql(
        """
        query($login: String!) {
          user(login: $login) {
            name avatarUrl createdAt
            pullRequests { totalCount }
            issues { totalCount }
            repositories(ownerAffiliations: OWNER, privacy: PUBLIC, first: 100, isFork: false) {
              totalCount
              nodes {
                stargazerCount
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name } }
                }
              }
            }
            contributionsCollection {
              contributionCalendar {
                totalContributions
                weeks { contributionDays { date contributionCount contributionLevel } }
              }
            }
          }
        }
        """,
        login=USER,
    )["user"]


def fetch_total_commits(created_at):
    now = dt.datetime.now(dt.timezone.utc)
    total = 0
    for year in range(int(created_at[:4]), now.year + 1):
        data = graphql(
            """
            query($login: String!, $from: DateTime!, $to: DateTime!) {
              user(login: $login) {
                contributionsCollection(from: $from, to: $to) {
                  totalCommitContributions restrictedContributionsCount
                }
              }
            }
            """,
            login=USER,
            **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"},
        )["user"]["contributionsCollection"]
        total += data["totalCommitContributions"] + data["restrictedContributionsCount"]
    return total


def fetch_repo(full_name):
    owner, name = full_name.split("/", 1)
    return graphql(
        """
        query($owner: String!, $name: String!) {
          repository(owner: $owner, name: $name) {
            name description stargazerCount forkCount
            primaryLanguage { name }
          }
        }
        """,
        owner=owner,
        name=name,
    )["repository"]


def player_stats(user, commits):
    repos = user["repositories"]["nodes"]
    s = {
        "commits": commits,
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "repos": user["repositories"]["totalCount"],
        "langs": len({e["node"]["name"] for r in repos for e in r["languages"]["edges"]}),
    }
    xp = s["commits"] * 10 + s["prs"] * 20 + s["issues"] * 10 + s["stars"] * 50 + s["repos"] * 25
    level = int(math.sqrt(xp) / 4)
    lo, hi = (level * 4) ** 2, ((level + 1) * 4) ** 2
    s.update(xp=xp, level=level, xp_next=hi, progress=(xp - lo) / (hi - lo))
    return s


# ---------------------------------------------------------------- svg helpers

def esc(value):
    return escape(str(value), {'"': "&quot;"})


def hue(h, light=0.55):
    r, g, b = colorsys.hls_to_rgb(h % 1.0, light, 1.0)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def chamfer(x, y, w, h, c):
    pts = [(x + c, y), (x + w, y), (x + w, y + h - c), (x + w - c, y + h), (x, y + h), (x, y + c)]
    return " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)


def delay(seconds):
    return f'style="animation-delay:{seconds:.2f}s"'


BASE_CSS = (
    "text{font-family:" + FONT + "}"
    ".s{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s steps(4) forwards}"
    ".f{opacity:0;animation:fade .5s steps(5) forwards}"
    ".gc{animation:gx 3.2s steps(1) infinite}"
    ".gm{animation:gy 3.2s steps(1) infinite}"
    ".blink{animation:blink 1s steps(1) infinite}"
    "@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}"
    "@keyframes fade{from{opacity:0}to{opacity:1}}"
    "@keyframes blink{0%{opacity:1}50%{opacity:0}}"
    "@keyframes gx{0%{transform:translate(0,0)}88%{transform:translate(-3px,1px)}90%{transform:translate(4px,-1px)}"
    "92%{transform:translate(-2px,0)}94%{transform:translate(0,0)}}"
    "@keyframes gy{0%{transform:translate(0,0)}88%{transform:translate(3px,-1px)}90%{transform:translate(-4px,1px)}"
    "92%{transform:translate(2px,0)}94%{transform:translate(0,0)}}"
)


def svg(width, height, body, extra_css="", title="", cut=16):
    poly = chamfer(1, 1, width - 2, height - 2, cut)
    defs = (
        "<defs>"
        f'<linearGradient id="rgb" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{width}" y2="0" spreadMethod="repeat">'
        + "".join(f'<stop offset="{i / (len(RAINBOW) - 1):.3f}" stop-color="{c}"/>' for i, c in enumerate(RAINBOW))
        + f'<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="{width} 0" dur="5s" repeatCount="indefinite"/>'
        "</linearGradient>"
        '<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<path d="M24 0H0V24" fill="none" stroke="{GRIDLINE}" stroke-width="1"/></pattern>'
        '<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000" opacity=".28"/></pattern>'
        '<linearGradient id="band" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="{CYAN}" stop-opacity=".09"/>'
        f'<stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="clip"><polygon points="{poly}"/></clipPath>'
        '<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        "</defs>"
    )
    frame = (
        f'<polygon points="{poly}" fill="{PANEL}"/>'
        f'<polygon points="{poly}" fill="url(#grid)" opacity=".55"/>'
    )
    overlay = (
        '<g clip-path="url(#clip)" pointer-events="none">'
        f'<rect width="{width}" height="{height}" fill="url(#scan)"/>'
        f'<rect x="0" y="-60" width="{width}" height="60" fill="url(#band)">'
        f'<animate attributeName="y" from="-60" to="{height}" dur="{max(2.5, height / 120):.1f}s" repeatCount="indefinite"/></rect>'
        "</g>"
        f'<polygon points="{poly}" fill="none" stroke="url(#rgb)" stroke-width="2"/>'
        f'<path d="M{width - 60} 1H{width - 2}V12" fill="none" stroke="{YELLOW}" stroke-width="3"/>'
        f'<path d="M2 {height - 12}V{height - 2}H60" fill="none" stroke="{YELLOW}" stroke-width="3"/>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">'
        f"<title>{esc(title)}</title><style>{BASE_CSS}{extra_css}</style>{defs}{frame}{body}{overlay}</svg>"
    )


def sq(x, y, w, color, d=None, h=None, extra=""):
    anim = f' class="s" {delay(d)}' if d is not None else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{(h or w):.1f}" fill="{color}"{anim}{extra}/>'


def text(x, y, content, size=14, color=TEXT, d=None, weight=400, anchor="start", extra=""):
    anim = f' class="f" {delay(d)}' if d is not None else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" '
        f'text-anchor="{anchor}"{anim}{extra}>{content}</text>'
    )


def pixel_glyphs(s, px):
    rects = []
    for ci, ch in enumerate(s.upper()):
        for r, row in enumerate(FONT_5X7.get(ch, FONT_5X7[" "])):
            for c, bit in enumerate(row):
                if bit == "1":
                    rects.append(f'<rect x="{(ci * 6 + c) * px}" y="{r * px}" width="{px - 0.6:.1f}" height="{px - 0.6:.1f}"/>')
    return "".join(rects), len(s) * 6 * px - px


def glitch(gid, s, x, y, px, fill, d=0.0, shift=2):
    """Pixel-font text with a cyan / magenta chromatic split that glitches periodically."""
    rects, width = pixel_glyphs(s, px)
    out = (
        f'<defs><g id="{gid}">{rects}</g></defs>'
        f'<g transform="translate({x},{y})" class="f" {delay(d)}>'
        f'<use xlink:href="#{gid}" x="-{shift}" fill="{CYAN}" opacity=".85" class="gc"/>'
        f'<use xlink:href="#{gid}" x="{shift}" fill="{MAGENTA}" opacity=".85" class="gm"/>'
        f'<use xlink:href="#{gid}" fill="{fill}"/></g>'
    )
    return out, width


def sprite(name, x, y, px, d=None):
    cells = []
    for r, row in enumerate(SPRITES[name]):
        for c, ch in enumerate(row):
            if ch != ".":
                cells.append(f'<rect x="{x + c * px:.1f}" y="{y + r * px:.1f}" width="{px}" height="{px}" fill="{SPRITE_COLORS[ch]}"/>')
    anim = f' class="f" {delay(d)}' if d is not None else ""
    return f"<g{anim}>{''.join(cells)}</g>"


def px_rects(rows, px):
    """Uncoloured pixel rects so a <use> can set the fill."""
    return [f'<rect x="{c * px}" y="{r * px}" width="{px}" height="{px}"/>'
            for r, row in enumerate(rows) for c, ch in enumerate(row) if ch != "."]


def seg_bar(x, y, n, filled, seg_w, h, gap, color_fn, d0, step=0.03):
    return "".join(
        sq(x + i * (seg_w + gap), y, seg_w, color_fn(i) if i < filled else OFF, d0 + i * step, h)
        for i in range(n)
    )


def header(gid, label, tag, width=W, d=0.0):
    title, tw = glitch(gid, label, 30, 24, 3, TEXT, d)
    tag_w = (len(tag) + 4) * 6.7
    dots = int((width - 30 - tag_w - 20 - (30 + tw + 14)) / 9)
    return (
        title
        + "".join(sq(30 + tw + 14 + i * 9, 35, 5, hue(i / 26), d + 0.3 + i * 0.02) for i in range(dots))
        + text(width - 30, 44, f"[ {esc(tag)} ]", 11, MUTED, d + 0.2, anchor="end")
    )


def write(name, content):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")
    print(f"wrote assets/{name} ({len(content) // 1024} KB)")


# ---------------------------------------------------------------- panels

def hero(user, st):
    H = 410
    body = []

    # top HUD
    body.append(text(30, 27, f'<tspan fill="{MAGENTA}">▶</tspan> PLAYER 1', 13, TEXT, 0.1, 700))
    body.append(text(W / 2, 27, "32-BIT // RGB // CYBER MODE", 12, MUTED, 0.2, anchor="middle", extra=' letter-spacing="2"'))
    body.append(text(W - 30, 27, f'HI-SCORE <tspan fill="{YELLOW}" font-weight="700">{st["xp"]:07d}</tspan>', 13, MUTED, 0.3, anchor="end"))
    body.append(f'<rect x="16" y="38" width="{W - 32}" height="2" fill="url(#rgb)"/>')

    # synthwave floor
    hy = 350
    floor = [f'<rect x="0" y="{hy}" width="{W}" height="{H - hy}" fill="#0a0620"/>']
    for k in range(-14, 15):
        floor.append(f'<line x1="{W / 2}" y1="{hy}" x2="{W / 2 + k * 70}" y2="{H}" stroke="{MAGENTA}" stroke-opacity=".35"/>')
    n = 7
    for k in range(n):
        y_a = hy + (H - hy) * (k / n) ** 2
        y_b = hy + (H - hy) * ((k + 1) / n) ** 2
        floor.append(
            f'<rect x="0" y="{y_a:.1f}" width="{W}" height="1.2" fill="{MAGENTA}" opacity="{0.25 + 0.6 * k / n:.2f}">'
            f'<animate attributeName="y" values="{y_a:.1f};{y_b:.1f}" dur="0.9s" repeatCount="indefinite"/></rect>'
        )
    floor.append(f'<rect x="0" y="{hy - 1}" width="{W}" height="2" fill="{CYAN}" filter="url(#glow)"/>')
    body.append(f'<g clip-path="url(#clip)">{"".join(floor)}</g>')

    # avatar, colour-mapped from cyan to magenta like an RGB-lit sprite
    with urllib.request.urlopen(user["avatarUrl"] + "&s=400", timeout=60) as res:
        img = Image.open(io.BytesIO(res.read())).convert("L")
    if CONFIG.get("avatar_crop"):
        l, t, r, b = CONFIG["avatar_crop"]
        img = img.crop((int(l * img.width), int(t * img.height), int(r * img.width), int(b * img.height)))
    grid = 40
    img = ImageOps.fit(img, (min(img.size),) * 2)
    img = ImageOps.equalize(img.resize((grid, grid), Image.LANCZOS))
    cell, x0, y0 = 6.85, 34, 60
    steps = 6
    for j in range(grid):
        row = []
        for i in range(grid):
            level = round(img.getpixel((i, j)) / 255 * steps) / steps
            t = (i + j) / (2 * (grid - 1))
            base = mix(CYAN, PURPLE, t * 2) if t < 0.5 else mix(PURPLE, MAGENTA, t * 2 - 1)
            color = mix("#120e2a", base, min(1, level * 1.25)) if level < 0.85 else mix(base, "#ffffff", (level - 0.8) * 2)
            row.append(f'<rect x="{x0 + i * cell:.1f}" y="{y0 + j * cell:.1f}" width="{cell - 1:.2f}" height="{cell - 1:.2f}" fill="{color}"/>')
        # Rows load top to bottom like a sprite being streamed in.
        body.append(f'<g class="f" {delay(j * 0.035)}>{"".join(row)}</g>')
    size = grid * cell
    body.append(
        f'<rect x="{x0}" y="{y0}" width="{size}" height="6" fill="{CYAN}" opacity=".35">'
        f'<animate attributeName="y" values="{y0};{y0 + size - 6};{y0}" dur="3s" repeatCount="indefinite"/></rect>'
    )
    b = 18
    for (cx, cy, dx, dy) in ((x0 - 6, y0 - 6, 1, 1), (x0 + size + 4, y0 - 6, -1, 1),
                             (x0 - 6, y0 + size + 4, 1, -1), (x0 + size + 4, y0 + size + 4, -1, -1)):
        body.append(f'<path d="M{cx} {cy + dy * b}V{cy}H{cx + dx * b}" fill="none" stroke="{YELLOW}" stroke-width="3"/>')
    body.append(f'<rect x="{x0 - 6}" y="{y0 - 22}" width="34" height="16" fill="{MAGENTA}"/>')
    body.append(text(x0 + 11, y0 - 10, "P1", 12, BG, None, 800, "middle"))

    # name + class
    nx = 340
    for k, line in enumerate(CONFIG["hero_lines"]):
        g, _ = glitch(f"name{k}", line, nx, 62 + k * 64, 7, TEXT if k == 0 else "url(#rgb)", 1.0 + k * 0.4, 3)
        body.append(f'<g filter="url(#glow)">{g}</g>' if k == 0 else g)
    body.append(text(nx, 200, f'CLASS <tspan fill="{CYAN}">▸</tspan> <tspan fill="{TEXT}" font-weight="700">{esc(CONFIG["class"].upper())}</tspan>', 14, MUTED, 1.8))
    body.append(text(nx, 222, f'GUILD <tspan fill="{CYAN}">▸</tspan> <tspan fill="{TEXT}">{esc(CONFIG["guild"])}</tspan>  <tspan fill="{MAGENTA}">◆</tspan>  {esc(CONFIG["location"])}', 13, MUTED, 1.9))

    # LV / HP / MP bars
    segs, sw, gap, bx = 26, 13, 3, nx + 72
    body.append(text(nx, 258, f'LV<tspan fill="{YELLOW}" font-size="22" font-weight="800">{st["level"]:02d}</tspan>', 13, MUTED, 2.0, 700))
    body.append(seg_bar(bx, 245, segs, max(1, round(st["progress"] * segs)), sw, 12, gap, lambda i: hue(0.13 - i * 0.004), 2.1))
    body.append(text(bx + segs * (sw + gap) - gap, 238, f'XP {st["xp"]:,} / {st["xp_next"]:,}', 11, MUTED, 2.1, anchor="end"))
    body.append(sprite("heart", nx, 272, 2, 2.3))
    body.append(text(nx + 22, 285, "HP", 12, MUTED, 2.3, 700))
    body.append(seg_bar(bx, 274, segs, segs, sw, 10, gap, lambda i: mix(GREEN, YELLOW, i / segs), 2.3, 0.02))
    body.append(sprite("bolt", nx, 294, 2, 2.5))
    body.append(text(nx + 22, 307, "MP", 12, MUTED, 2.5, 700))
    body.append(seg_bar(bx, 296, segs, segs - 4, sw, 10, gap, lambda i: mix(CYAN, MAGENTA, i / segs), 2.5, 0.02))
    body.append(text(nx + 220, 334, f'<tspan fill="{MAGENTA}">▶</tspan> PRESS START', 15, YELLOW, None, 800, "middle",
                     ' class="blink" letter-spacing="3" filter="url(#glow)"'))

    return svg(W, H, "".join(body), title=f"{CONFIG['name']}: player 1, 32-bit cyberpunk profile")


def about():
    quests = CONFIG["quests"]
    row_h, top = 38, 84
    colors = {"ACTIVE": CYAN, "DAILY": YELLOW, "DONE": GREEN}
    body = [header("hq", "QUEST LOG", "SYS.01 // MISSIONS")]
    for k, q in enumerate(quests):
        y, d = top + k * row_h, 0.5 + k * 0.2
        c = colors.get(q["status"], MAGENTA)
        body.append(f'<polygon points="{chamfer(30, y - 15, 86, 22, 6)}" fill="none" stroke="{c}" class="f" {delay(d)}/>')
        body.append(text(73, y + 1, esc(q["status"]), 11, c, d, 700, "middle", ' letter-spacing="1"'))
        body.append(text(132, y + 1, f'<tspan fill="{MAGENTA}">&gt;</tspan> {esc(q["text"])}', 14, TEXT, d + 0.1))
        xp = "✓ CLEAR" if q["status"] == "DONE" else f"+{(len(q['text']) * 7) // 10 * 10} XP"
        body.append(text(W - 30, y + 1, xp, 11, colors.get(q["status"], MUTED) if q["status"] == "DONE" else MUTED, d + 0.2, anchor="end"))
    y = top + len(quests) * row_h - 8
    body.append(text(132, y, f'<tspan fill="{MAGENTA}">&gt;</tspan> _', 14, CYAN, None, 700, extra=' class="blink"'))
    return svg(W, y + 26, "".join(body), title="Quest log: what I am working on")


def stack(user):
    totals = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            totals[edge["node"]["name"]] = totals.get(edge["node"]["name"], 0) + edge["size"]
    langs = sorted(totals.items(), key=lambda kv: -kv[1])[:7]
    grand = sum(totals.values()) or 1

    body = [header("hs", "SKILL TREE", "SYS.02 // LOADOUT")]
    body.append(text(30, 82, "// LANGUAGES · XP BY BYTES", 11, MUTED, 0.2, extra=' letter-spacing="1"'))
    blocks, sw, gap = 20, 11, 3
    for k, (name, val) in enumerate(langs):
        y, pct = 98 + k * 30, val / grand
        lit = max(1, round(pct * blocks))
        body.append(text(30, y + 10, esc(name.upper()), 12, TEXT, 0.3 + k * 0.08, 700))
        body.append(seg_bar(138, y, blocks, lit, sw, 12, gap, lambda i, k=k: hue(i / blocks * 0.85 + k * 0.07), 0.4 + k * 0.08, 0.025))
        body.append(text(138 + blocks * (sw + gap) + 6, y + 10, f"{pct * 100:4.1f}%", 11, MUTED, 0.9 + k * 0.08))

    tx = 506
    body.append(text(tx, 82, "// INVENTORY", 11, MUTED, 0.3, extra=' letter-spacing="1"'))
    rarity = [("LEGENDARY", YELLOW), ("EPIC", MAGENTA), ("RARE", CYAN), ("RARE", CYAN), ("COMMON", GREEN), ("COMMON", GREEN)]
    for k, tool in enumerate(CONFIG["tools"]):
        x, y, d = tx + (k % 2) * 154, 96 + (k // 2) * 56, 0.6 + k * 0.12
        label, c = rarity[k % len(rarity)]
        body.append(f'<polygon points="{chamfer(x, y, 146, 46, 8)}" fill="{mix(PANEL, c, 0.08)}" stroke="{c}" stroke-opacity=".8" class="f" {delay(d)}/>')
        body.append(f'<rect x="{x + 9}" y="{y + 9}" width="28" height="28" fill="none" stroke="{c}" class="f" {delay(d)}/>')
        body.append(text(x + 23, y + 28, esc(tool[0].upper()), 15, c, d + 0.1, 800, "middle"))
        body.append(text(x + 46, y + 21, esc(tool.upper()), 12, TEXT, d + 0.1, 700))
        body.append(text(x + 46, y + 36, label, 9, c, d + 0.15, 400, extra=' letter-spacing="1"'))
    h = max(98 + len(langs) * 30, 96 + ((len(CONFIG["tools"]) + 1) // 2) * 56) + 16
    return svg(W, h, "".join(body), title="Skill tree: languages and tools")


def stats(st):
    tiles = [
        ("sword", "ATK", "COMMITS", st["commits"], CYAN),
        ("gem", "DEX", "PULL REQUESTS", st["prs"], PURPLE),
        ("potion", "INT", "ISSUES", st["issues"], MAGENTA),
        ("star", "LUK", "STARS EARNED", st["stars"], YELLOW),
        ("chest", "LOOT", "REPOSITORIES", st["repos"], "#ff8a00"),
        ("book", "WIS", "LANGUAGES", st["langs"], GREEN),
    ]
    body = [header("hp", "PLAYER STATS", "SYS.03 // ATTRIBUTES")]
    tw, th, gap = 252, 92, 12
    for k, (icon, attr, label, value, c) in enumerate(tiles):
        x, y, d = 30 + (k % 3) * (tw + gap), 70 + (k // 3) * (th + gap), 0.2 + k * 0.12
        body.append(f'<polygon points="{chamfer(x, y, tw, th, 12)}" fill="{mix(PANEL, c, 0.07)}" stroke="{c}" stroke-opacity=".7" class="f" {delay(d)}/>')
        body.append(f'<rect x="{x + 14}" y="{y + 16}" width="44" height="44" fill="{BG}" stroke="{c}" stroke-opacity=".5" class="f" {delay(d)}/>')
        body.append(sprite(icon, x + 20, y + 22, 4, d + 0.1))
        body.append(text(x + 72, y + 30, attr, 11, c, d + 0.15, 800, extra=' letter-spacing="2"'))
        body.append(text(x + 72, y + 62, f"{value:,}", 30, TEXT, d + 0.2, 800, extra=' filter="url(#glow)"'))
        body.append(text(x + 14, y + 80, label, 10, MUTED, d + 0.25, extra=' letter-spacing="1"'))
        body.append(seg_bar(x + tw - 86, y + 74, 8, min(8, max(1, value // 5 + 1)), 7, 5, 3, lambda i, c=c: c, d + 0.3, 0.04))
    return svg(W, 70 + 2 * th + gap + 26, "".join(body), title="Player stats: commits, pull requests, issues, stars, repositories and languages")


def streak(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    levels = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

    best_len, best_end, run = 0, -1, 0
    for idx, day in enumerate(days):
        run = run + 1 if day["contributionCount"] > 0 else 0
        if run > best_len:
            best_len, best_end = run, idx
    best = [days[i]["date"] for i in range(best_end - best_len + 1, best_end + 1)]
    # Today without contributions yet does not break the current streak.
    tail = days[:-1] if days and days[-1]["contributionCount"] == 0 else days
    current = 0
    for day in reversed(tail):
        if day["contributionCount"] == 0:
            break
        current += 1

    neon = HEAT[4]
    cell, step, x0, y0 = 11, 14.6, 52, 140
    css = (
        ".fa{animation:fa .6s steps(1) infinite}.fb{animation:fb .6s steps(1) infinite}"
        ".ra{animation:fa .3s steps(1) infinite}.rb{animation:fb .3s steps(1) infinite}"
        "@keyframes fa{0%{opacity:1}50%{opacity:0}}@keyframes fb{0%{opacity:0}50%{opacity:1}}"
        ".pw{opacity:0;animation:pw 2.4s steps(3) infinite}@keyframes pw{0%{opacity:0}40%{opacity:.7}80%{opacity:0}}"
        ".hit{opacity:0;animation:hit 1.6s steps(1) infinite}"
        "@keyframes hit{0%{opacity:.95}10%{opacity:0}20%{opacity:.95}30%{opacity:0}}"
    )
    body = [
        header("hb", "BATTLE LOG", "SYS.04 // 365 DAYS"),
        "<defs>"
        + "".join(f'<g id="{fid}">{"".join(px_rects(rows, 2))}</g>' for fid, rows in (
            ("inv-a", SPRITES["invader_a"]), ("inv-b", SPRITES["invader_b"]),
            ("run-a", SPRITES["runner_a"]), ("run-b", SPRITES["runner_b"])))
        + f'<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{neon}" stop-opacity="0"/>'
        f'<stop offset=".85" stop-color="{neon}" stop-opacity=".35"/><stop offset="1" stop-color="#ffffff" stop-opacity=".9"/></linearGradient>'
        "</defs>",
        text(30, 80,
             f'MAX COMBO <tspan fill="{neon}" font-weight="800">x{best_len}</tspan>   '
             f'CURRENT COMBO <tspan fill="{neon}" font-weight="800">x{current}</tspan>   '
             f'TOTAL HITS <tspan fill="{neon}" font-weight="800">{cal["totalContributions"]:,}</tspan>',
             13, MUTED, 0.3, extra=' letter-spacing="1"'),
    ]

    # Space-invader squad marching above the grid.
    squad = []
    for k in range(7):
        squad.append(f'<g transform="translate({x0 + k * 46} 94)" fill="{HEAT[3] if k % 2 else neon}">'
                     f'<use xlink:href="#inv-a" class="fa"/><use xlink:href="#inv-b" class="fb"/></g>')
    march = list(range(0, 400, 10))
    values = ";".join(f"{v} 0" for v in march + march[::-1])
    body.append(f'<g>{"".join(squad)}<animateTransform attributeName="transform" type="translate" values="{values}" '
                f'dur="{len(march) * 0.36:.1f}s" calcMode="discrete" repeatCount="indefinite"/></g>')

    boss = max(days, key=lambda d: d["contributionCount"]) if days else None
    if boss and boss["contributionCount"] == 0:
        boss = None
    best_set = set(best)
    best_weeks = [wi for wi, w in enumerate(weeks) if any(d["date"] in best_set for d in w["contributionDays"])]
    last_month, overlays, n_top = None, [], 0
    for wi, week in enumerate(weeks):
        first = week["contributionDays"][0]["date"]
        if first[5:7] != last_month:
            crowded = any(w["contributionDays"][0]["date"][5:7] != first[5:7] for w in weeks[wi + 1:wi + 3])
            if not crowded and wi < len(weeks) - 2:
                body.append(text(x0 + wi * step, y0 - 8, dt.date.fromisoformat(first).strftime("%b").upper(), 10, MUTED, 0.3))
            last_month = first[5:7]
        for day in week["contributionDays"]:
            dow = dt.date.fromisoformat(day["date"]).isoweekday() % 7
            x, y = x0 + wi * step, y0 + dow * step
            level = levels.get(day["contributionLevel"], 0)
            body.append(sq(x, y, cell, HEAT[level], 0.4 + wi * 0.025 + dow * 0.01, None, ' filter="url(#glow)"' if level == 4 else ""))
            if boss and day["date"] == boss["date"]:
                overlays.append(f'<rect x="{x - 1.5}" y="{y - 1.5}" width="{cell + 3}" height="{cell + 3}" fill="none" stroke="#ffffff" stroke-width="1.5"/>'
                                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#ffffff" class="hit"/>')
            elif level >= 3:
                # Power-up shimmer, staggered so the grid twinkles.
                overlays.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#eafff4" class="pw" '
                                f'style="animation-delay:{(n_top * 0.37) % 2.4 + 2:.2f}s"/>')
                n_top += 1
    body.extend(overlays)
    grid_w = len(weeks) * step
    body.append(f'<rect x="{x0 - 40}" y="{y0 - 2}" width="40" height="{7 * step}" fill="url(#beam)" pointer-events="none">'
                f'<animate attributeName="x" values="{x0 - 40};{x0 + grid_w - 40}" dur="4s" begin="1.5s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;1" dur="0.1s" begin="1.5s" fill="freeze"/></rect>')
    for i, label in ((1, "MON"), (3, "WED"), (5, "FRI")):
        body.append(text(x0 - 8, y0 + i * step + 9, label, 9, MUTED, 0.3, anchor="end"))

    fmt = lambda s: dt.date.fromisoformat(s).strftime("%d %b %Y").upper()
    combo_y = y0 + 7 * step + 20
    if best_weeks:
        bx0, bx1 = x0 + best_weeks[0] * step, x0 + best_weeks[-1] * step + cell
        body.append(f'<rect x="{bx0:.1f}" y="{combo_y}" width="{bx1 - bx0:.1f}" height="5" fill="{HEAT[1]}"/>')
        body.append(f'<rect x="{bx0:.1f}" y="{combo_y}" width="0" height="5" fill="{neon}" filter="url(#glow)">'
                    f'<animate attributeName="width" values="0;{bx1 - bx0:.1f}" dur="5s" repeatCount="indefinite"/></rect>')
        # Pixel runner sprinting along the combo bar.
        body.append(f'<g><g transform="translate(0 {combo_y - 17})" fill="{neon}"><use xlink:href="#run-a" class="ra"/>'
                    f'<use xlink:href="#run-b" class="rb"/></g><animateTransform attributeName="transform" type="translate" '
                    f'values="{bx0 - 8:.1f} 0;{bx1 - 8:.1f} 0" dur="5s" repeatCount="indefinite"/></g>')
    by = combo_y + 28
    if best:
        body.append(f'<rect x="{x0}" y="{by - 8}" width="16" height="5" fill="{neon}" class="f" {delay(2.0)}/>')
        body.append(text(x0 + 22, by, f"MAX COMBO {fmt(best[0])} → {fmt(best[-1])}", 10, MUTED, 2.0))
    if boss:
        bx = x0 + 330
        body.append(sq(bx, by - 10, 11, neon, 2.1, None, ' stroke="#ffffff" stroke-width="1.5"'))
        body.append(text(bx + 18, by, f'BOSS DAY {fmt(boss["date"])} · <tspan fill="{neon}">{boss["contributionCount"]} HITS</tspan>', 10, MUTED, 2.1))
    lx = W - 30 - 5 * 15 - 70
    body.append(text(lx, by, "LOW", 10, MUTED, 2.0))
    for k, color in enumerate(HEAT):
        body.append(sq(lx + 30 + k * 15, by - 10, 11, color, 2.05 + k * 0.05))
    body.append(text(lx + 30 + 5 * 15 + 4, by, "HIGH", 10, MUTED, 2.3))
    return svg(W, by + 24, "".join(body), css, title="Battle log: a year of contributions as a 32-bit arcade stage")


def title_bar(gid, label, sub):
    g, tw = glitch(gid, label, 30, 22, 4, "url(#rgb)", 0.1, 3)
    body = [g, text(30 + tw + 24, 48, f'<tspan fill="{MAGENTA}">◀</tspan> {esc(sub)} <tspan fill="{MAGENTA}">▶</tspan>', 12, MUTED, 0.4, extra=' letter-spacing="2"')]
    return svg(W, 74, "".join(body), title=label)


def wrap(s, width, max_lines=2):
    lines, cur = [], ""
    for word in s.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: width - 1].rstrip() + "…"
    return [line if len(line) <= width else line[: width - 1] + "…" for line in lines]


def repo_card(project, repo, index):
    cw, ch, d0 = 412, 150, 0.1 + index * 0.15
    desc = project.get("description") or repo.get("description") or "No description provided."
    name = project.get("name") or repo["name"]
    if len(name) > 30:
        name = name[:29] + "…"
    c = [CYAN, MAGENTA, YELLOW, GREEN][index % 4]
    body = [
        f'<rect x="22" y="20" width="84" height="18" fill="{c}" class="f" {delay(d0)}/>',
        text(64, 33, f"STAGE {index + 1:02d}", 11, BG, d0, 800, "middle", ' letter-spacing="1"'),
        text(cw - 22, 33, "▶ ENTER", 11, c, None, 800, "end", ' class="blink" letter-spacing="1"'),
        text(22, 66, esc(name.upper()), 17, TEXT, d0 + 0.05, 800, extra=' filter="url(#glow)"'),
    ]
    for k, line in enumerate(wrap(desc, 46)):
        body.append(text(22, 92 + k * 19, esc(line), 12.5, MUTED, d0 + 0.15 + k * 0.05))
    lang = (repo.get("primaryLanguage") or {}).get("name") or "Markdown"
    fy = ch - 18
    body.append(sq(22, fy - 10, 10, c, d0 + 0.3))
    body.append(text(39, fy, esc(lang.upper()), 11, TEXT, d0 + 0.3, 700))
    body.append(text(cw - 22, fy, f'<tspan fill="{YELLOW}">★</tspan> {repo["stargazerCount"]}   <tspan fill="{CYAN}">⑂</tspan> {repo["forkCount"]}', 12, MUTED, d0 + 0.35, anchor="end"))
    return svg(cw, ch, "".join(body), title=f"{name}: {desc}", cut=12)


def link_card(title, index):
    cw, ch = 200, 54
    btn, c = [("A", GREEN), ("B", RED), ("X", CYAN), ("Y", YELLOW)][index % 4]
    body = [
        f'<circle cx="32" cy="27" r="13" fill="{c}" class="f" {delay(0.1)}/>',
        text(32, 32, btn, 14, BG, 0.1, 800, "middle"),
        text(56, 32, esc(title.upper()), 14, TEXT, 0.15, 800, extra=' letter-spacing="1"'),
        text(cw - 18, 32, "▶", 13, c, None, 800, "end", ' class="blink"'),
    ]
    return svg(cw, ch, "".join(body), title=title, cut=10)


def footer(st):
    H = 120
    g, tw = glitch("hc", "CONTINUE?", 30, 22, 4, YELLOW, 0.1, 3)
    body = [g]
    cx = 30 + tw + 30
    for i in range(10):
        values = ";".join("1" if j == i else "0" for j in range(10))
        times = ";".join(f"{j / 10:.1f}" for j in range(10))
        body.append(
            f'<text x="{cx}" y="49" font-size="30" font-weight="800" fill="{MAGENTA}" opacity="0" filter="url(#glow)">{9 - i}'
            f'<animate attributeName="opacity" values="{values}" keyTimes="{times}" dur="10s" calcMode="discrete" repeatCount="indefinite"/></text>'
        )
    body.append(text(W - 30, 46, "INSERT COIN", 15, YELLOW, None, 800, "end", ' class="blink" letter-spacing="3" filter="url(#glow)"'))

    cmd, char_w, fs, x0 = "git push origin main", 8.4, 14, 50
    steps = ";".join(f"{i * char_w:.1f}" for i in range(len(cmd) + 1))
    body += [
        f'<defs><clipPath id="type"><rect x="{x0}" y="70" height="26" width="0">'
        f'<animate attributeName="width" begin="0.6s" dur="1.4s" fill="freeze" calcMode="discrete" values="{steps}"/>'
        "</rect></clipPath></defs>",
        text(30, 88, "$", fs, MAGENTA, 0.3, 800),
        f'<text x="{x0}" y="88" font-size="{fs}" fill="{CYAN}" clip-path="url(#type)">{cmd}</text>',
        text(x0 + len(cmd) * char_w + 16, 88, f'<tspan fill="{GREEN}">✓</tspan> PROGRESS SAVED', 13, TEXT, 2.1, 700, extra=' letter-spacing="1"'),
        text(W - 30, 88, f'© {dt.date.today().year} {esc(USER.upper())} // SCORE {st["xp"]:07d}', 11, MUTED, 2.3, anchor="end"),
    ]
    return svg(W, H, "".join(body), title="Continue? git push origin main: progress saved")


# ---------------------------------------------------------------- main

def main():
    if not TOKEN:
        raise SystemExit("Set GITHUB_TOKEN (or GH_TOKEN) first.")
    user = fetch_user()
    st = player_stats(user, fetch_total_commits(user["createdAt"]))
    write("hero.svg", hero(user, st))
    write("about.svg", about())
    write("stack.svg", stack(user))
    write("stats.svg", stats(st))
    write("streak.svg", streak(user))
    write("stage-title.svg", title_bar("ht", "STAGE SELECT", "CHOOSE YOUR MISSION"))
    write("coop-title.svg", title_bar("hm", "CO-OP MODE", "PRESS A BUTTON TO CONNECT"))
    for stale in [*OUT.glob("repo-*.svg"), *OUT.glob("link-*.svg")]:
        stale.unlink()
    for i, project in enumerate(CONFIG["projects"]):
        write(f"repo-{i}.svg", repo_card(project, fetch_repo(project["repo"]), i))
    for i, link in enumerate(CONFIG["links"]):
        write(f"link-{i}.svg", link_card(link["title"], i))
    fill_readme()
    write("footer.svg", footer(st))
    bust_cache()


def fill_readme():
    """Rebuild the project and contact blocks in README.md from profile.json."""
    cards = []
    for i, p in enumerate(CONFIG["projects"]):
        url = p.get("url") or f"https://github.com/{p['repo']}"
        cards.append(f'<a href="{esc(url)}"><img src="./assets/repo-{i}.svg" width="49%" alt="{esc(p["name"])}"/></a>')
        if i % 2 == 1 and i < len(CONFIG["projects"]) - 1:
            cards.append("<br/>")
    links = [f'<a href="{esc(l["url"])}"><img src="./assets/link-{i}.svg" width="200" alt="{esc(l["title"])}"/></a>'
             for i, l in enumerate(CONFIG["links"])]
    readme = ROOT / "README.md"
    content = readme.read_text(encoding="utf-8")
    for key, lines in (("projects", cards), ("links", links)):
        content = re.sub(rf"<!-- {key}:start -->.*?<!-- {key}:end -->",
                         lambda _m, k=key, ls=lines: f"<!-- {k}:start -->\n" + "\n".join(ls) + f"\n<!-- {k}:end -->",
                         content, flags=re.S)
    readme.write_text(content, encoding="utf-8")


def bust_cache():
    """Version asset URLs by content hash so GitHub's image cache refreshes when panels change."""
    digest = hashlib.sha1(b"".join(p.read_bytes() for p in sorted(OUT.glob("*.svg")))).hexdigest()[:10]
    readme = ROOT / "README.md"
    content = re.sub(r"(\./assets/[\w-]+\.svg)(\?v=\w+)?", rf"\1?v={digest}", readme.read_text(encoding="utf-8"))
    readme.write_text(content, encoding="utf-8")
    print(f"README asset version {digest}")


if __name__ == "__main__":
    main()
