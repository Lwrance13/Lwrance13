"""Generate the "red squares" SVG sections used by README.md.

Usage: GITHUB_TOKEN=... python scripts/generate.py
"""
import datetime as dt
import hashlib
import io
import json
import os
import random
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
BG = "#0d1117"
CARD = "#161b22"
BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#8b949e"
REDS = ["#21161a", "#4d1119", "#8e1b28", "#d12d3d", "#ff4d5e"]
ACCENT = REDS[4]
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
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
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


# ---------------------------------------------------------------- svg helpers

def esc(value):
    return escape(str(value), {'"': "&quot;"})


def svg(width, height, body, extra_css="", title=""):
    css = (
        f"text{{font-family:{FONT}}}"
        ".s{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.2,.9,.3,1.4) forwards}"
        ".f{opacity:0;animation:fade .6s ease-out forwards}"
        "@keyframes pop{from{opacity:0;transform:scale(.1)}to{opacity:1;transform:scale(1)}}"
        "@keyframes fade{from{opacity:0}to{opacity:1}}"
        f"{extra_css}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">'
        f"<title>{esc(title)}</title><style>{css}</style>"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{BG}" stroke="{BORDER}"/>'
        f"{body}</svg>"
    )


def delay(seconds):
    return f'style="animation-delay:{seconds:.2f}s"'


def sq(x, y, size, color, d=None, rx=2, extra=""):
    anim = f' class="s" {delay(d)}' if d is not None else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" rx="{rx}" fill="{color}"{anim}{extra}/>'


def text(x, y, content, size=14, color=TEXT, d=None, weight=400, anchor="start"):
    anim = f' class="f" {delay(d)}' if d is not None else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" '
        f'text-anchor="{anchor}"{anim}>{content}</text>'
    )


def section_header(x, y, label, d=0.0):
    return sq(x, y - 11, 12, ACCENT, d) + text(x + 22, y, esc(label), 15, TEXT, d + 0.1, 700)


def write(name, content):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content, encoding="utf-8")
    print(f"wrote assets/{name} ({len(content) // 1024} KB)")


# ---------------------------------------------------------------- sections

def hero(user):
    rnd = random.Random(USER)
    with urllib.request.urlopen(user["avatarUrl"] + "&s=200", timeout=60) as res:
        img = Image.open(io.BytesIO(res.read())).convert("L")
    side = min(img.size)
    img = ImageOps.fit(img, (side, side))
    grid = 28
    img = ImageOps.autocontrast(img.resize((grid, grid), Image.LANCZOS), cutoff=2)

    cell, gap, x0, y0 = 9.6, 1.6, 34, 31
    body = []
    for j in range(grid):
        for i in range(grid):
            level = min(4, int(img.getpixel((i, j)) / 256 * 5))
            d = (i + j) * 0.03 + rnd.random() * 0.25
            body.append(sq(x0 + i * cell, y0 + j * cell, cell - gap, REDS[level], d, 1.5))

    px, nx, ny, start = 7, 336, 46, 1.6
    for line_no, line in enumerate(CONFIG["hero_lines"]):
        for c_idx, ch in enumerate(line.upper()):
            glyph = FONT_5X7.get(ch, FONT_5X7[" "])
            for r, row in enumerate(glyph):
                for c, bit in enumerate(row):
                    if bit == "1":
                        x = nx + (c_idx * 6 + c) * px
                        y = ny + line_no * 64 + r * px
                        d = start + line_no * 0.5 + c_idx * 0.05 + rnd.random() * 0.12
                        body.append(sq(x, y, px - 1.2, ACCENT if line_no == 0 else REDS[3], d, 1))

    t = start + 1.4
    body.append(text(nx, 196, esc(CONFIG["tagline"]), 18, TEXT, t, 600))
    body.append(text(
        nx, 226,
        f'<tspan fill="{ACCENT}">@</tspan>{esc(USER)}  <tspan fill="{BORDER}">|</tspan>  {esc(CONFIG["location"])}',
        14, MUTED, t + 0.2,
    ))
    ly = 262
    body.append(text(nx, ly + 10, "less", 12, MUTED, t + 0.4))
    for k, color in enumerate(REDS):
        body.append(sq(nx + 40 + k * 16, ly, 12, color, t + 0.45 + k * 0.08))
    body.append(text(nx + 128, ly + 10, "more", 12, MUTED, t + 0.9))
    return svg(W, 330, "".join(body), title=f"{CONFIG['name']}, drawn in red squares")


def about():
    items = CONFIG["about"]
    row_h, top = 40, 80
    body = [
        section_header(30, 42, "About"),
        text(W - 30, 42, f'<tspan fill="{ACCENT}">$</tspan> git log --graph --oneline', 13, MUTED, 0.2, anchor="end"),
        f'<line x1="41" y1="{top}" x2="41" y2="{top + (len(items) - 1) * row_h}" stroke="{REDS[1]}" '
        f'stroke-width="3" class="f" {delay(0.3)}/>',
    ]
    for k, item in enumerate(items):
        y, d = top + k * row_h, 0.4 + k * 0.18
        sha = hashlib.sha1(item["msg"].encode()).hexdigest()[:7]
        body.append(sq(34, y - 7, 14, REDS[4] if k == 0 else REDS[3], d, 3))
        tag = f' <tspan fill="#ffa198" font-weight="700">({esc(item["tag"])})</tspan>' if item.get("tag") else ""
        body.append(text(64, y + 5, f'<tspan fill="{ACCENT}">{sha}</tspan>{tag} {esc(item["msg"])}', 14, TEXT, d + 0.05))
    return svg(W, top + len(items) * row_h, "".join(body), title="About, as a git log")


def stack(user):
    totals = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            totals[edge["node"]["name"]] = totals.get(edge["node"]["name"], 0) + edge["size"]
    langs = sorted(totals.items(), key=lambda kv: -kv[1])[:7]
    grand = sum(totals.values()) or 1
    tools = CONFIG["tools"]

    body = [section_header(30, 42, "Languages & tools"), text(30, 74, "// top languages by bytes", 12, MUTED, 0.2)]
    blocks, size = 18, 10
    for k, (name, val) in enumerate(langs):
        y, pct = 92 + k * 30, val / grand
        lit = max(1, round(pct * blocks))
        body.append(text(30, y + 10, esc(name), 13, TEXT, 0.3 + k * 0.08))
        for b in range(blocks):
            color = REDS[4 - min(3, k // 2)] if b < lit else REDS[0]
            body.append(sq(140 + b * (size + 3), y, size, color, 0.4 + k * 0.08 + b * 0.025))
        body.append(text(140 + blocks * (size + 3) + 8, y + 10, f"{pct * 100:.1f}%", 12, MUTED, 0.9 + k * 0.08))

    tx = 500
    body.append(text(tx, 74, "// tools &amp; frameworks", 12, MUTED, 0.3))
    for k, tool in enumerate(tools):
        x, y, d = tx + (k % 2) * 160, 86 + (k // 2) * 34, 0.6 + k * 0.1
        body.append(f'<rect x="{x}" y="{y}" width="148" height="26" rx="6" fill="{CARD}" stroke="{REDS[2]}" class="f" {delay(d)}/>')
        body.append(sq(x + 10, y + 8, 10, ACCENT, d + 0.1))
        body.append(text(x + 28, y + 17.5, esc(tool), 12, TEXT, d + 0.1))
    h = max(92 + len(langs) * 30, 86 + ((len(tools) + 1) // 2) * 34) + 16
    return svg(W, h, "".join(body), title="Languages and tools")


def stats(user, total_commits):
    langs = {e["node"]["name"] for r in user["repositories"]["nodes"] for e in r["languages"]["edges"]}
    tiles = [
        ("commits", total_commits),
        ("pull requests", user["pullRequests"]["totalCount"]),
        ("issues", user["issues"]["totalCount"]),
        ("stars earned", sum(r["stargazerCount"] for r in user["repositories"]["nodes"])),
        ("repositories", user["repositories"]["totalCount"]),
        ("languages", len(langs)),
    ]
    body = [section_header(30, 42, "Stats")]
    tw, th, gap = 252, 92, 12
    rnd = random.Random(USER + "stats")
    for k, (label, value) in enumerate(tiles):
        x, y, d = 30 + (k % 3) * (tw + gap), 64 + (k // 3) * (th + gap), 0.2 + k * 0.12
        body.append(f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="8" fill="{CARD}" stroke="{BORDER}" class="f" {delay(d)}/>')
        body.append(text(x + 18, y + 50, f"{value:,}", 32, TEXT, d + 0.15, 700))
        body.append(text(x + 18, y + 74, esc(label), 12, MUTED, d + 0.2))
        for i in range(3):
            for j in range(3):
                level = rnd.choice([1, 2, 3, 4]) if (i + j) % 2 == 0 or rnd.random() > 0.5 else 0
                body.append(sq(x + tw - 52 + i * 12, y + 18 + j * 12, 9, REDS[level], d + 0.2 + (i + j) * 0.06, 1.5))
    return svg(W, 64 + 2 * th + gap + 28, "".join(body), title="Commits, pull requests, issues, stars, repositories and languages")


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

    def plural(n):
        return f"{n} day{'s' if n != 1 else ''}"

    cell, step, x0, y0 = 11, 14.6, 52, 104
    body = [
        section_header(30, 42, "Contribution activity"),
        text(W - 30, 42, f'<tspan fill="{TEXT}" font-weight="700">{cal["totalContributions"]:,}</tspan> contributions in the last year', 13, MUTED, 0.2, anchor="end"),
        text(30, 72, f'longest streak <tspan fill="{ACCENT}" font-weight="700">{plural(best_len)}</tspan>   '
                     f'current streak <tspan fill="{ACCENT}" font-weight="700">{plural(current)}</tspan>', 13, MUTED, 0.3),
    ]
    best_set, last_month = set(best), None
    for wi, week in enumerate(weeks):
        first = week["contributionDays"][0]["date"]
        if first[5:7] != last_month:
            # Skip labels that would collide with the next month's label.
            crowded = any(w["contributionDays"][0]["date"][5:7] != first[5:7] for w in weeks[wi + 1:wi + 3])
            if not crowded and wi < len(weeks) - 2:
                body.append(text(x0 + wi * step, y0 - 8, dt.date.fromisoformat(first).strftime("%b"), 11, MUTED, 0.3))
            last_month = first[5:7]
        for day in week["contributionDays"]:
            dow = dt.date.fromisoformat(day["date"]).isoweekday() % 7
            color, extra = REDS[levels.get(day["contributionLevel"], 0)], ""
            if day["date"] in best_set:
                color, extra = ACCENT, ' stroke="#ffd1d6" stroke-width="1.2"'
            body.append(sq(x0 + wi * step, y0 + dow * step, cell, color, 0.4 + wi * 0.03 + dow * 0.01, 2, extra))
    for i, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        body.append(text(x0 - 10, y0 + i * step + 9, label, 10, MUTED, 0.3, anchor="end"))

    by = y0 + 7 * step + 22
    if best:
        fmt = lambda s: dt.date.fromisoformat(s).strftime("%d %b %Y")
        body.append(sq(x0, by - 10, 11, ACCENT, 2.2, 2, ' stroke="#ffd1d6" stroke-width="1.2"'))
        body.append(text(x0 + 18, by, f"longest streak: {fmt(best[0])} → {fmt(best[-1])}", 11, MUTED, 2.2))
    lx = W - 30 - 5 * 15 - 70
    body.append(text(lx, by, "less", 11, MUTED, 2.2))
    for k, color in enumerate(REDS):
        body.append(sq(lx + 32 + k * 15, by - 10, 11, color, 2.25 + k * 0.05))
    body.append(text(lx + 32 + 5 * 15 + 4, by, "more", 11, MUTED, 2.5))
    return svg(W, by + 24, "".join(body), title="A year of contributions with the longest streak lit")


def title_bar(label):
    body = [section_header(30, 38, label)]
    for i in range(40):
        color = REDS[1 + (i * 7) % 4] if i % 3 else REDS[0]
        body.append(sq(170 + i * 16, 28, 9, color, 0.2 + i * 0.02, 1.5))
    return svg(W, 60, "".join(body), title=label)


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
    cw, ch, d0 = 412, 140, 0.1 + index * 0.15
    desc = project.get("description") or repo.get("description") or "No description provided."
    name = project.get("name") or repo["name"]
    if len(name) > 34:
        name = name[:33] + "…"
    body = [sq(22, 22, 14, ACCENT, d0, 3), text(46, 34, esc(name), 16, TEXT, d0 + 0.05, 700)]
    for k, line in enumerate(wrap(desc, 46)):
        body.append(text(22, 64 + k * 20, esc(line), 13, MUTED, d0 + 0.15 + k * 0.05))
    lang = (repo.get("primaryLanguage") or {}).get("name") or "Markdown"
    fy = ch - 18
    body.append(sq(22, fy - 10, 11, REDS[3], d0 + 0.3, 2))
    body.append(text(40, fy, esc(lang), 12, MUTED, d0 + 0.3))
    body.append(text(cw - 22, fy, f'★ {repo["stargazerCount"]}   ⑂ {repo["forkCount"]}', 12, MUTED, d0 + 0.35, anchor="end"))
    return svg(cw, ch, "".join(body), title=f"{name}: {desc}")


def link_card(title):
    cw = 200
    body = [sq(18, 18, 12, ACCENT, 0.1, 2), text(40, 29, esc(title), 14, TEXT, 0.15, 600), text(cw - 18, 29, "↗", 15, ACCENT, 0.2, 700, "end")]
    return svg(cw, 48, "".join(body), title=title)


def push_footer():
    cmd, char_w, fs, x0 = "git push origin main", 9.6, 16, 52
    steps = ";".join(f"{i * char_w:.1f}" for i in range(len(cmd) + 1))
    body = [
        f'<defs><clipPath id="type"><rect x="{x0}" y="20" height="30" width="0">'
        f'<animate attributeName="width" begin="0.4s" dur="1.4s" fill="freeze" calcMode="discrete" values="{steps}"/>'
        "</rect></clipPath></defs>",
        text(30, 40, "$", fs, ACCENT, 0.1, 700),
        f'<text x="{x0}" y="40" font-size="{fs}" fill="{TEXT}" clip-path="url(#type)">{cmd}</text>',
        text(30, 70, f'<tspan fill="{ACCENT}">■</tspan> Everything up-to-date', 14, MUTED, 2.0),
        f'<rect x="{x0 + len(cmd) * char_w + 4}" y="27" width="9" height="17" fill="{ACCENT}" class="cur"/>',
    ]
    css = ".cur{opacity:0;animation:blink 1s steps(1) 2s infinite}@keyframes blink{0%{opacity:1}50%{opacity:0}}"
    return svg(W, 92, "".join(body), css, "git push origin main: everything up-to-date")


# ---------------------------------------------------------------- main

def main():
    if not TOKEN:
        raise SystemExit("Set GITHUB_TOKEN (or GH_TOKEN) first.")
    user = fetch_user()
    write("hero.svg", hero(user))
    write("about.svg", about())
    write("stack.svg", stack(user))
    write("stats.svg", stats(user, fetch_total_commits(user["createdAt"])))
    write("streak.svg", streak(user))
    write("projects-title.svg", title_bar("Projects"))
    write("contact-title.svg", title_bar("Contact"))
    for i, project in enumerate(CONFIG["projects"]):
        write(f"repo-{i}.svg", repo_card(project, fetch_repo(project["repo"]), i))
    for i, link in enumerate(CONFIG["links"]):
        write(f"link-{i}.svg", link_card(link["title"]))
    write("push.svg", push_footer())


if __name__ == "__main__":
    main()
