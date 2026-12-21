"""Builds the RPG "save file" cards for the profile README.

Run locally:   GITHUB_TOKEN=$(gh auth token) python scripts/build_cards.py
Run offline:   python scripts/build_cards.py --offline   (uses fallback numbers)

Writes SVGs into assets/game/. A daily GitHub Action re-runs this so the
XP bar, level and stats stay real.
"""

from __future__ import annotations

import json
import math
import random
import os
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = "Haideransari444"
OUT = Path(__file__).resolve().parent.parent / "assets" / "game"

# ---------------------------------------------------------------- palette
# Soft, flat, no gradients. Think pastel notebook + old handheld console.
LIGHT = dict(
    PAPER="#F6F0E4", PAPER_2="#EDE5D5", INK="#2F2E2B", MUTED="#7D776C", FAINT="#C9BFAC",
    SAGE="#B5C4A1", SAGE_D="#8FA27A", ROSE="#E3B7AE", BUTTER="#EEDC9E", SKY="#B3C9D1", LILAC="#C9BFD8",
    SHADOW="#2F2E2B", WHITE="#FFFFFF", BUBBLE="#FFFFFF",
    SKYBG="#F3EADA", HILL_FAR="#DCE3CF", HILL_NEAR="#C8D3B8", CLOUD="#FFFFFF", NIGHT=False,
    GRASS="#B5C4A1", GRASS_D="#97AA82", DIRT="#C2A385", DIRT_D="#A88A6C", STONE="#BDB8AE", STONE_D="#A5A096",
    DEEP="#9A958C", DEEP_D="#85807A", BEDROCK="#5E5B56", BEDROCK_D="#4A4844",
    TRUNK="#9A7A5C", TRUNK_D="#7E6249", LEAF="#9DB087", LEAF_D="#7F9469",
)
# Dark mode is the same world at night: dim, warm, still no harsh colours.
DARK = dict(
    PAPER="#262723", PAPER_2="#30322C", INK="#E6DFD0", MUTED="#A09A8C", FAINT="#4E5148",
    SAGE="#66775A", SAGE_D="#8EA07C", ROSE="#8E625C", BUTTER="#8F7F4E", SKY="#55707A", LILAC="#6E6482",
    SHADOW="#121310", WHITE="#E6DFD0", BUBBLE="#33352F",
    SKYBG="#1E2228", HILL_FAR="#2B3329", HILL_NEAR="#34402F", CLOUD="#2E333A", NIGHT=True,
    GRASS="#56684A", GRASS_D="#4A5B40", DIRT="#4F4235", DIRT_D="#433729", STONE="#45453F", STONE_D="#3A3A35",
    DEEP="#383833", DEEP_D="#2F2F2B", BEDROCK="#1E1E1B", BEDROCK_D="#161614",
    TRUNK="#4E3F31", TRUNK_D="#41342A", LEAF="#4A5A40", LEAF_D="#3F4D36",
)
COWINK = "#2F2E2B"
COWWHITE = "#F4F0E8"
globals().update(LIGHT)

FONT = "ui-monospace, 'SFMono-Regular', 'JetBrains Mono', Menlo, Consolas, 'Courier New', monospace"

# ---------------------------------------------------------------- content
ACTIVE_QUESTS = [
    dict(repo="Voicee", title="CallFlow (Voicee)", desc="AI outbound calling agent: qualifies leads, hands off to humans",
         loot="Python · Asterisk · React · Docker", diff=5),
    dict(repo="ORBIT", private=True, title="ORBIT", desc="Matrix chat client for Android + desktop with voice, video, screen share",
         loot="Kotlin · Compose MP · WebRTC", diff=5),
    dict(repo="Education-", title="AI Core", desc="Open-source playground that explains AI visually, one visualizer at a time",
         loot="React · TypeScript · Vite", diff=4),
    dict(repo="JEPA-EC-", title="JEPA-EC", desc="Reading the JEPA papers until the architecture finally makes sense",
         loot="Python · PyTorch · patience", diff=5),
]

MAIN_QUESTS = [
    dict(repo="Agentic-data-analysis", title="Agentic Data Analysis", desc="Point it at a database, get dashboards and PDF reports back",
         loot="LangGraph · Gemini · FastAPI · Next.js", diff=5),
    dict(repo="Qanoon", title="Qanoon", desc="Legal chatbot over Pakistani laws and Supreme Court judgments",
         loot="LangChain · FAISS · Gemini", diff=4),
    dict(repo="PaperPal", title="PaperPal", desc="Type keywords, chat with arXiv papers like they owe you answers",
         loot="LangChain · FAISS · Streamlit", diff=3),
    dict(repo="islamabad-aqi-predictor", title="Islamabad AQI Predictor", desc="Forecasts Islamabad air quality from weather + pollution data",
         loot="XGBoost · LightGBM · Streamlit", diff=3),
    dict(repo="Easy-Terminal", title="Easy Terminal", desc="Talk to your terminal in plain English, it writes the bash",
         loot="Python · Gemini · Tkinter", diff=3),
]

SIDE_QUESTS = [
    dict(repo="OSINT-PIC", private=True, title="POICC", desc="OSINT pipeline: collect, enrich, summarize and report live updates",
         loot="FastAPI · SQLAlchemy · LLMs", diff=5),
    dict(repo="TIKTOK-DATA", private=True, title="GHOST TikTok Suite", desc="Desktop toolkit for TikTok profile, video and comment analysis",
         loot="PySide6 · Selenium", diff=4),
    dict(repo="Instagram-scraper", private=True, title="Instagram Crawler", desc="GUI crawler for profiles, posts and comments, batch mode included",
         loot="Playwright · CustomTkinter", diff=3),
    dict(repo="TIKTOK-OSINT", private=True, title="TikTok OSINT", desc="Scripts for public TikTok data collection and digging",
         loot="Python · JavaScript", diff=3),
]

INVENTORY = [
    # (item, rarity)
    ("Python", "legendary"), ("LangGraph", "legendary"), ("Rubber Duck", "legendary"),
    ("LangChain", "rare"), ("FastAPI", "rare"), ("PyTorch", "rare"),
    ("TypeScript", "rare"), ("Kotlin", "rare"), ("Docker", "rare"),
    ("Postgres + pgvector", "rare"), ("Ollama", "rare"), ("Supabase", "rare"),
    ("Pandas", "common"), ("Streamlit", "common"), ("Django", "common"),
    ("OpenCV", "common"), ("Selenium", "common"), ("Playwright", "common"),
    ("37 open tabs", "cursed"), ("regex from 3am", "cursed"), ("final_v2_REAL.py", "cursed"),
]
RARITY = {
    "legendary": (BUTTER, "LEGENDARY"),
    "rare": (SKY, "RARE"),
    "common": (SAGE, "COMMON"),
    "cursed": (ROSE, "CURSED"),
}

ACHIEVEMENTS = [
    # (title, subtitle, unlocked)
    ("Hello, World", "spawned on GitHub · Mar 2023", True),
    ("Lawyer Up", "built a legal RAG (Qanoon)", True),
    ("Speedrunner", "taught a bot to play Mario w/ PPO", True),
    ("Agent Smith", "simulated a whole society of agents", True),
    ("Starstruck", "4 stars on a single repo", True),
    ("Polyglot", "Python · TS · Kotlin · C++", True),
    ("Touch Grass", "progress: 0%", False),
    ("Centered a div", "first try. no googling.", False),
]


# ---------------------------------------------------------------- data
def gql(query: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-card-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]


def fetch_stats(token: str | None) -> dict:
    fallback = dict(xp=256, repos=31, stars=7, followers=5, joined="2023-03-18", this_year=256,
                    calendar=[[((c * 7 + r) * 37) % 5 if (c * r) % 3 else 0 for r in range(7)] for c in range(53)])
    if not token:
        return fallback
    base = gql(
        f'{{user(login:"{USER}"){{createdAt followers{{totalCount}} '
        f'repositories(ownerAffiliations:OWNER,isFork:false,first:100,privacy:PUBLIC){{totalCount nodes{{stargazerCount}}}}}}}}',
        token,
    )["user"]
    joined = base["createdAt"][:10]
    start_year = int(joined[:4])
    now = datetime.now(timezone.utc)
    parts = []
    for y in range(start_year, now.year + 1):
        parts.append(
            f'y{y}: contributionsCollection(from:"{y}-01-01T00:00:00Z", to:"{y}-12-31T23:59:59Z")'
            f"{{contributionCalendar{{totalContributions}}}}"
        )
    years = gql(f'{{user(login:"{USER}"){{ {" ".join(parts)} }}}}', token)["user"]
    weeks = gql(
        f'{{user(login:"{USER}"){{contributionsCollection{{contributionCalendar{{'
        f'weeks{{contributionDays{{contributionLevel weekday}}}}}}}}}}}}',
        token,
    )["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    lv = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    calendar = []
    for w in weeks:
        col = [None] * 7
        for d in w["contributionDays"]:
            col[d["weekday"]] = lv[d["contributionLevel"]]
        calendar.append(col)
    per_year = {int(k[1:]): v["contributionCalendar"]["totalContributions"] for k, v in years.items()}
    return dict(
        xp=sum(per_year.values()),
        this_year=per_year.get(now.year, 0),
        repos=base["repositories"]["totalCount"],
        stars=sum(n["stargazerCount"] for n in base["repositories"]["nodes"]),
        followers=base["followers"]["totalCount"],
        joined=joined,
        calendar=calendar,
    )


def level_for(xp: int) -> tuple[int, int, int]:
    """Level curve: xp needed for level L is 10 * L^2."""
    lvl = max(1, int(math.sqrt(xp / 10)))
    lo, hi = 10 * lvl * lvl, 10 * (lvl + 1) ** 2
    return lvl, lo, hi


# ---------------------------------------------------------------- svg helpers
def t(x, y, s, size=14, weight=400, fill=None, anchor="start", extra=""):
    fill = fill or INK
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>')


def card(x, y, w, h, fill=None, r=12, shadow=5, stroke=2.5, dashed=False):
    fill = fill or PAPER
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    out = ""
    if shadow:
        out += f'<rect x="{x + shadow}" y="{y + shadow}" width="{w}" height="{h}" rx="{r}" fill="{SHADOW}"/>'
    out += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{INK}" stroke-width="{stroke}"{dash}/>')
    return out


def chip(x, y, label, fill, size=11):
    w = len(label) * size * 0.62 + 16
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{size + 10}" rx="4" fill="{fill}" stroke="{INK}" stroke-width="1.8"/>'
            + t(x + 8, y + size + 3, label, size, 700)), w


def blocks(x, y, n_filled, n_total, w=14, h=14, gap=3, fill=None, empty=None):
    fill, empty = fill or SAGE_D, empty or PAPER_2
    out = ""
    for i in range(n_total):
        c = fill if i < n_filled else empty
        out += f'<rect x="{x + i * (w + gap)}" y="{y}" width="{w}" height="{h}" rx="2" fill="{c}" stroke="{INK}" stroke-width="1.5"/>'
    return out


def svg(w, h, body, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">'
            f"<style>{style}</style>{body}</svg>\n")


def wrap(s, width):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) + (1 if cur else 0) > width:
            lines.append(cur)
            cur = wd
        else:
            cur = f"{cur} {wd}" if cur else wd
    if cur:
        lines.append(cur)
    return lines


# Pixel cow. '#' ink, 'w' paper, 'p' rose (nose), 'g' sage (grass), '.' empty.
COW = [
    "..##........##....",
    "..#w#......#w#....",
    "...#########......",
    "...#ww##www##.....",
    "...#w#w#ww#w#.....",
    "...#wwwwwwwww#....",
    "....#ppppppp#.....",
    "....#p#ppp#p#.....",
    ".....#######......",
]
COW_BODY = [
    "##############....",
    "#wwww##wwwww##....",
    "#ww####www####....",
    "#wwwwwwwwwwww#....",
    "##############....",
    ".#.#......#.#.....",
    ".#.#......#.#.....",
]


def sprite(rows, x, y, px, colors):
    out = ""
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch in colors:
                out += f'<rect x="{x + c * px}" y="{y + r * px}" width="{px}" height="{px}" fill="{colors[ch]}"/>'
    return out


# ---------------------------------------------------------------- pixel icons
# '#' ink, 'y' butter, 'r' rose, 'g' sage, 'G' dark sage, 'b' sky, 'l' lilac,
# 'w' white, 'p' paper-2, 'm' muted, 'c' = colour passed in by the caller.
ICONS = {
    "scroll": [
        ".########.",
        "#yyyyyyyy#",
        ".#wwwwww#.",
        ".#w####w#.",
        ".#wwwwww#.",
        ".#w###ww#.",
        ".#wwwwww#.",
        "#yyyyyyyy#",
        ".########.",
    ],
    "pack": [
        "...####...",
        "..#....#..",
        ".########.",
        "#rrrrrrrr#",
        "#rr####rr#",
        "#rr#yy#rr#",
        "#rr####rr#",
        "#rrrrrrrr#",
        ".########.",
    ],
    "trophy": [
        ".########.",
        "##yyyyyy##",
        "#.#yyyy#.#",
        ".##yyyy##.",
        "...#yy#...",
        "....##....",
        "...####...",
        "..#mmmm#..",
        "..######..",
    ],
    "snake": [
        "..####....",
        ".#gggg#...",
        ".#g#gg#...",
        ".#gggg#.r.",
        "..##gg#r..",
        "....#gg#..",
        ".####gg#..",
        "#gggggg#..",
        ".######...",
    ],
    "door": [
        "..####..",
        ".#cccc#.",
        "#cccccc#",
        "#c#cc#c#",
        "#c#cc#c#",
        "#cccccc#",
        "#ccccy##",
        "#cccccc#",
        "#c#cc#c#",
        "#cccccc#",
        "########",
    ],
    "key": [
        ".###.......",
        "#yyy#......",
        "#y.y#######",
        "#yyy#y#.#y#",
        ".###.......",
    ],
    "lock": [
        "..####..",
        ".#....#.",
        ".#....#.",
        "########",
        "#yyyyyy#",
        "#yy##yy#",
        "#yy##yy#",
        "#yyyyyy#",
        "########",
    ],
    "star": [
        "...#...",
        "..#c#..",
        ".#ccc#.",
        "#ccccc#",
        ".#ccc#.",
        ".#c#c#.",
        ".#...#.",
    ],
    "check": [
        "......#",
        ".....##",
        "#...##.",
        "##.##..",
        ".###...",
        "..#....",
    ],
    "play": [
        "#....",
        "##...",
        "###..",
        "####.",
        "###..",
        "##...",
        "#....",
    ],
    "sword": [
        "........##",
        ".......#b#",
        "......#b#.",
        ".....#b#..",
        ".#..#b#...",
        "..##b#....",
        "..###.....",
        ".#t#.#....",
        "#t#.......",
        "##........",
    ],
    "pick": [
        ".######...",
        "#bbbbbb#..",
        ".##..##b#.",
        ".....#t#b#",
        "....#t#.#b",
        "...#t#...#",
        "..#t#.....",
        ".#t#......",
        "#t#.......",
        "##........",
    ],
    "cup": [
        "...m..m...",
        "..m..m....",
        ".#######..",
        ".#rrrrr###",
        ".#rrrrr#.#",
        ".#rrrrr###",
        ".#rrrrr#..",
        "..#####...",
        ".#######..",
    ],
    "heart": [
        ".##...##.",
        "#rr#.#rr#",
        "#rrr#rrr#",
        "#rrrrrrr#",
        ".#rrrrr#.",
        "..#rrr#..",
        "...#r#...",
        "....#....",
    ],
    "duck": [
        "...###....",
        "..#yyy#...",
        "..#y#yy##.",
        "..#yyyy#r#",
        "...#yyy##.",
        ".###yyy#..",
        "#yyyyyyy#.",
        "#yyyyyy#..",
        ".######...",
    ],
    "book": [
        ".#######..",
        "#lllllll#.",
        "#l#####l#.",
        "#lllllll#.",
        "#l####ll#.",
        "#lllllll#.",
        "#lllllll#.",
        "#wwwwwww#.",
        ".#######..",
    ],
    "laptop": [
        ".#########.",
        ".#bbbbbbb#.",
        ".#b#####b#.",
        ".#bbbbbbb#.",
        ".#########.",
        "###########",
        "#mmmmmmmmm#",
        "###########",
    ],
    "sun": [
        "..####..",
        ".######.",
        "########",
        "########",
        "########",
        "########",
        ".######.",
        "..####..",
    ],
    "cloud": [
        "....####......",
        "..########.##.",
        ".#############",
        "##############",
        ".############.",
    ],
}


def icon(name, x, y, px, c=None, ink=None, override=None):
    c, ink = c or BUTTER, ink or INK
    colors = {"#": ink, "y": BUTTER, "r": ROSE, "g": SAGE, "G": SAGE_D, "b": SKY,
              "l": LILAC, "w": WHITE, "p": PAPER_2, "m": MUTED, "c": c, "t": TRUNK}
    if override:
        colors.update(override)
    return sprite(ICONS[name], x, y, px, colors)


def icon_size(name, px):
    rows = ICONS[name]
    return len(rows[0]) * px, len(rows) * px


def pixel_stars(x, y, n, total=5, px=3):
    out, w = "", 7 * px + 3
    for i in range(total):
        out += icon("star", x + i * w, y, px, BUTTER) if i < n else icon("star", x + i * w, y, px, PAPER_2, ink=FAINT)
    return out, total * w


# ---------------------------------------------------------------- blocks
def block(x, y, kind, rng, bs=20):
    base, dark = {
        "grass": (GRASS, GRASS_D), "dirt": (DIRT, DIRT_D), "stone": (STONE, STONE_D),
        "deep": (DEEP, DEEP_D), "bedrock": (BEDROCK, BEDROCK_D), "trunk": (TRUNK, TRUNK_D),
        "leaf": (LEAF, LEAF_D),
    }[kind]
    out = f'<rect x="{x}" y="{y}" width="{bs}" height="{bs}" fill="{base}"/>'
    q = bs // 5
    for _ in range(4 if kind != "trunk" else 0):
        sx, sy = rng.randrange(5) * q, rng.randrange(5) * q
        out += f'<rect x="{x + sx}" y="{y + sy}" width="{q}" height="{q}" fill="{dark}"/>'
    if kind == "trunk":
        for sx in (q, 3 * q):
            out += f'<rect x="{x + sx}" y="{y}" width="{q}" height="{bs}" fill="{dark}"/>'
    if kind == "grass":
        out += f'<rect x="{x}" y="{y}" width="{bs}" height="{q}" fill="{GRASS_D}" opacity=".35"/>'
    if kind in ("stone", "deep") and rng.random() < (0.10 if kind == "stone" else 0.22):
        ore = rng.choice([BUTTER, SKY, ROSE, LILAC])
        for _ in range(3):
            sx, sy = rng.randrange(1, 4) * q, rng.randrange(1, 4) * q
            out += f'<rect x="{x + sx}" y="{y + sy}" width="{q}" height="{q}" fill="{ore}"/>'
    return out


def build_layer(kind: str, label: str) -> str:
    W, H, bs = 1000, 36, 20
    rng = random.Random(f"layer-{kind}")
    b = '<defs><clipPath id="strip"><rect x="2" y="8" width="996" height="20" rx="4"/></clipPath></defs>'
    b += '<g clip-path="url(#strip)">'
    for x in range(0, W, bs):
        b += block(x, 8, kind, rng)
    b += "</g>"
    b += f'<rect x="2" y="8" width="996" height="20" rx="4" fill="none" stroke="{INK}" stroke-width="2"/>'
    w = len(label) * 11 * 0.62 + 18
    b += f'<rect x="{W - 24 - w:.0f}" y="3" width="{w:.0f}" height="30" rx="5" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>'
    b += t(W - 24 - w / 2, 23, label, 11, 800, anchor="middle", extra='letter-spacing="1"')
    return svg(W, H, b)


def build_hotbar() -> str:
    items = [("pick", "pickaxe", "for digging through bugs"), ("sword", "sword", "for fighting merge conflicts"),
             ("laptop", "laptop", "the main weapon"), ("book", "docs", "rarely read, always needed"),
             ("scroll", "quest scroll", "see quest log"), ("key", "ssh key", "do not share"),
             ("cup", "chai", "restores all MANA"), ("duck", "rubber duck", "senior debugger"),
             ("heart", "extra life", "for prod incidents")]
    slot, gap = 72, 8
    W = 1000
    total = len(items) * slot + (len(items) - 1) * gap
    x0 = (W - total) / 2
    H = 150
    style = ("@keyframes sel{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
             ".sel{animation:sel 1.6s steps(2) infinite}")
    b = card(x0 - 18, 10, total + 36, slot + 28, PAPER_2, r=10, shadow=5)
    for i, (ico, name, _) in enumerate(items):
        x, y = x0 + i * (slot + gap), 24
        b += f'<rect x="{x}" y="{y}" width="{slot}" height="{slot}" rx="6" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>'
        b += f'<rect x="{x + 4}" y="{y + slot - 8}" width="{slot - 8}" height="4" rx="2" fill="{PAPER_2}"/>'
        iw, ih = icon_size(ico, 4)
        g = icon(ico, x + (slot - iw) / 2, y + (slot - ih) / 2 - 2, 4)
        b += f'<g class="sel">{g}</g>' if i == 0 else g
        b += t(x + 8, y + 16, str(i + 1), 10, 800, MUTED)
    sx = x0
    b += f'<rect x="{sx - 5}" y="19" width="{slot + 10}" height="{slot + 10}" rx="9" fill="none" stroke="{BUTTER}" stroke-width="4"/>'
    b += f'<rect x="{sx - 8}" y="16" width="{slot + 16}" height="{slot + 16}" rx="11" fill="none" stroke="{INK}" stroke-width="2"/>'
    _, name, note = items[0]
    b += t(W / 2, 136, f"slot 1  ·  {name}  ·  {note}", 13, 700, MUTED, "middle", extra='xml:space="preserve"')
    return svg(W, H, b, style)


# ---------------------------------------------------------------- banners
def build_banner(title: str, sub: str, ico: str, tile: str) -> str:
    W, H = 1000, 84
    b = f'<rect x="8" y="12" width="60" height="60" rx="10" fill="{SHADOW}"/>'
    b += f'<rect x="4" y="8" width="60" height="60" rx="10" fill="{tile}" stroke="{INK}" stroke-width="2.5"/>'
    iw, ih = icon_size(ico, 4)
    b += icon(ico, 4 + (60 - iw) / 2, 8 + (60 - ih) / 2, 4)
    b += t(88, 42, title, 26, 800, extra='letter-spacing="3"')
    b += t(88, 64, sub, 13, 500, MUTED)
    tx = 88 + len(title) * 26 * 0.6 + len(title) * 3 + 18
    b += (f'<line x1="{tx:.0f}" y1="34" x2="{W - 10}" y2="34" stroke="{FAINT}" stroke-width="3" '
          f'stroke-dasharray="3 7" stroke-linecap="round"/>')
    return svg(W, H, b)


def build_label(tag: str, text: str, color: str) -> str:
    W, H = 1000, 46
    c, w = chip(6, 10, tag, color, 12)
    b = c + t(6 + w + 14, 27, text, 14, 600, MUTED)
    x = 6 + w + 14 + len(text) * 14 * 0.6 + 16
    b += (f'<line x1="{x:.0f}" y1="22" x2="{W - 6}" y2="22" stroke="{FAINT}" stroke-width="2" '
          f'stroke-dasharray="2 6" stroke-linecap="round"/>')
    return svg(W, H, b)


def build_doors() -> str:
    W, H = 1000, 250
    doors = [("1", "recruit me", SKY), ("2", "report a bug", SAGE), ("3", "buy me a chai", BUTTER), ("4", "do not open", ROSE)]
    style = "@keyframes glow{0%,100%{opacity:.25}50%{opacity:.7}}.glow{animation:glow 2.4s steps(3) infinite}"
    b = card(8, 8, W - 24, H - 24, PAPER)
    b += f'<rect x="8" y="{H - 66}" width="{W - 24}" height="50" fill="{PAPER_2}"/>'
    b += f'<line x1="8" y1="{H - 66}" x2="{W - 16}" y2="{H - 66}" stroke="{INK}" stroke-width="2"/>'
    b += f'<rect x="8" y="8" width="{W - 24}" height="{H - 24}" rx="12" fill="none" stroke="{INK}" stroke-width="2.5"/>'
    px = 10
    dw, dh = icon_size("door", px)
    gapx = (W - 24 - 4 * dw) / 5
    for i, (n, label, col) in enumerate(doors):
        x = 8 + gapx * (i + 1) + dw * i
        y = H - 66 - dh
        if n == "4":
            b += f'<rect class="glow" x="{x - 8}" y="{y - 8}" width="{dw + 16}" height="{dh + 8}" rx="6" fill="{ROSE}"/>'
        b += icon("door", x, y, px, c=col)
        b += t(x + dw / 2, y - 14, f"DOOR {n}", 12, 800, MUTED, "middle", extra='letter-spacing="2"')
        b += t(x + dw / 2, H - 36, label, 14, 700, anchor="middle")
    return svg(W, H, b, style)


def build_dialog() -> str:
    W, H = 1000, 176
    lines = [
        "Ah, a traveler. This is Muzammil. He builds AI agents, RAG systems",
        "and the backends that keep them from falling over. He codes for the",
        "love of the game, so we gave him an XP bar. It's real. It refreshes nightly.",
    ]
    style = (
        "@keyframes type{from{transform:translateX(0)}to{transform:translateX(900px)}}"
        "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
        ".blink{animation:blink 1s steps(1) infinite}"
        ".c{transform:translateX(900px)}"
        ".c1{animation:type 2.2s steps(46) .3s backwards}"
        ".c2{animation:type 2.2s steps(46) 2.5s backwards}"
        ".c3{animation:type 2.2s steps(46) 4.7s backwards}"
    )
    b = card(8, 26, W - 24, H - 40, PAPER)
    b += f'<rect x="16" y="34" width="{W - 40}" height="{H - 56}" rx="7" fill="none" stroke="{INK}" stroke-width="1.2"/>'
    b += f'<defs><clipPath id="txt"><rect x="30" y="50" width="{W - 70}" height="{H - 80}"/></clipPath></defs>'
    for i, line in enumerate(lines):
        b += t(40, 78 + i * 26, line, 16, 500)
    b += '<g clip-path="url(#txt)">'
    for i in range(3):
        b += f'<rect class="c c{i + 1}" x="34" y="{60 + i * 26}" width="{W - 60}" height="26" fill="{PAPER}"/>'
    b += "</g>"
    # name tab
    b += f'<rect x="40" y="10" width="150" height="30" rx="6" fill="{BUTTER}" stroke="{INK}" stroke-width="2.5"/>'
    b += t(115, 31, "OLD FARMER", 13, 800, anchor="middle", extra='letter-spacing="2"')
    b += f'<polygon class="blink" points="{W - 58},{H - 40} {W - 44},{H - 40} {W - 51},{H - 31}" fill="{INK}"/>'
    return svg(W, H, b, style)


# ---------------------------------------------------------------- cards
def build_header() -> str:
    W, H = 1000, 372
    style = (
        "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
        "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
        "@keyframes chew{0%,100%{transform:translateX(0)}50%{transform:translateX(2px)}}"
        "@keyframes drift{0%{transform:translateX(0)}100%{transform:translateX(-1100px)}}"
        ".blink{animation:blink 1.1s steps(1) infinite}"
        ".bob{animation:bob 2.4s steps(4) infinite}"
        ".chew{animation:chew .6s steps(2) infinite}"
        ".d1{animation:drift 90s linear infinite}"
        ".d2{animation:drift 140s linear infinite}"
        "@keyframes tw{0%,100%{opacity:.2}50%{opacity:1}}"
        ".tw0{animation:tw 3s steps(3) infinite}.tw1{animation:tw 4s steps(3) 1s infinite}.tw2{animation:tw 5s steps(3) 2s infinite}"
    )
    X, Y, CW, CH = 8, 8, W - 24, H - 24
    b = f'<rect x="{X + 5}" y="{Y + 5}" width="{CW}" height="{CH}" rx="14" fill="{SHADOW}"/>'
    b += f'<defs><clipPath id="scene"><rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="14"/></clipPath></defs>'
    b += f'<g clip-path="url(#scene)">'
    b += f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" fill="{SKYBG}"/>'
    # sun
    if NIGHT:
        b += icon("sun", 800, 40, 7, override={"#": "#D9D2C0"})
        b += f'<rect x="814" y="54" width="14" height="14" fill="#BFB8A6"/><rect x="836" y="76" width="7" height="7" fill="#BFB8A6"/>'
        for i, (sx, sy) in enumerate([(120, 40), (300, 70), (470, 34), (610, 90), (720, 48), (950, 120), (40, 120), (800, 150), (560, 150)]):
            b += f'<rect class="tw{i % 3}" x="{sx}" y="{sy}" width="4" height="4" fill="#CFC8B6"/>'
    else:
        b += icon("sun", 800, 40, 7, override={"#": BUTTER})
    # drifting clouds (two copies each so the loop is seamless)
    cloud = {"#": CLOUD}
    for cls, y, xs, px in (("d1", 50, (250, 700), 5), ("d2", 96, (520, 960), 4)):
        b += f'<g class="{cls}">'
        for off in (0, 1100):
            for x in xs:
                b += icon("cloud", x + off, y, px, override=cloud)
        b += "</g>"
    # block terrain
    ground, bs = 250, 20
    rng = random.Random("terrain")
    raise_by = {13: 1, 14: 2, 15: 2, 16: 1, 24: 1, 25: 1}
    for col in range(0, W // bs + 1):
        top = ground - raise_by.get(col, 0) * bs
        for y in range(top, H, bs):
            kind = "grass" if y == top else "dirt" if y < ground + 3 * bs else "stone"
            b += block(col * bs, y, kind, rng)
    # tree
    for y in (ground - 20, ground - 40, ground - 60):
        b += block(920, y, "trunk", rng)
    for lx, ly in [(880, ground - 100), (900, ground - 100), (920, ground - 100), (940, ground - 100), (960, ground - 100),
                   (880, ground - 80), (900, ground - 80), (940, ground - 80), (960, ground - 80),
                   (900, ground - 120), (920, ground - 120), (940, ground - 120), (920, ground - 80)]:
        b += block(lx, ly, "leaf", rng)
    # fence on the right
    for i, x in enumerate(range(620, 860, 26)):
        b += f'<rect x="{x}" y="{ground - 30}" width="6" height="30" fill="{TRUNK_D}"/>'
    b += f'<rect x="616" y="{ground - 24}" width="240" height="5" fill="{TRUNK}"/>'
    b += f'<rect x="616" y="{ground - 12}" width="240" height="5" fill="{TRUNK}"/>'
    # cow standing on the ground
    colors = {"#": COWINK, "w": COWWHITE, "p": "#E3B7AE"}
    px = 7
    top = ground - (len(COW) + len(COW_BODY)) * px + 2
    b += '<g class="bob">'
    b += f'<g class="chew">{sprite(COW, 64, top, px, colors)}</g>'
    b += sprite(COW_BODY, 64 + 7 * px, top + 9 * px, px, colors)
    b += "</g>"
    # speech bubble
    bx, by = 44, top - 62
    b += f'<rect x="{bx}" y="{by}" width="214" height="46" rx="10" fill="{BUBBLE}" stroke="{INK}" stroke-width="2"/>'
    b += f'<path d="M{bx + 54} {by + 46} L{bx + 62} {by + 58} L{bx + 70} {by + 46}" fill="{BUBBLE}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
    b += f'<rect x="{bx + 55}" y="{by + 43}" width="14" height="4" fill="{BUBBLE}"/>'
    b += t(bx + 107, by + 20, "moo. it works on", 13, 700, anchor="middle")
    b += t(bx + 107, by + 36, "my machine.", 13, 700, anchor="middle")
    b += "</g>"
    b += f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="14" fill="none" stroke="{INK}" stroke-width="2.5"/>'

    # title block
    tx = 340
    c, w = chip(tx, 44, "PLAYER 1", BUTTER, 12)
    b += c
    c2, w2 = chip(tx + w + 10, 44, "ONLINE", SAGE, 12)
    b += c2
    b += t(tx, 118, "MUZAMMIL HAIDER", 48, 800, extra='letter-spacing="1"')
    b += t(tx + 2, 152, "class   AI engineer", 15, 600, MUTED, extra='xml:space="preserve"')
    b += t(tx + 2, 176, "sub     python goblin", 15, 600, MUTED, extra='xml:space="preserve"')
    b += t(tx + 2, 200, "region  Islamabad, PK", 15, 600, MUTED, extra='xml:space="preserve"')
    b += f'<g class="blink">{icon("play", tx + 340, 186, 3)}'
    b += t(tx + 360, 206, "PRESS START", 17, 800, extra='letter-spacing="2"') + "</g>"
    return svg(W, H, b, style)


def build_stats(s: dict) -> str:
    W, H = 1000, 360
    lvl, lo, hi = level_for(s["xp"])
    pct = (s["xp"] - lo) / max(1, hi - lo)
    days = (date.today() - date.fromisoformat(s["joined"])).days

    b = card(8, 8, W - 24, H - 24, PAPER)
    b += t(36, 50, "CHARACTER SHEET", 20, 800)
    b += t(W - 46, 50, f"last saved {date.today():%d %b %Y}", 12, 500, MUTED, "end")
    b += f'<line x1="36" y1="64" x2="{W - 46}" y2="64" stroke="{INK}" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>'

    # level box
    b += card(36, 86, 120, 120, BUTTER, r=10, shadow=4)
    b += t(96, 118, "LVL", 14, 800, anchor="middle")
    b += t(96, 178, lvl, 54, 800, anchor="middle")

    # xp bar
    b += t(180, 104, "XP", 14, 800)
    filled = round(pct * 15)
    b += blocks(180, 114, filled, 15, w=18, h=18, gap=3, fill=SAGE_D)
    b += t(180, 156, f"{s['xp']:,} xp lifetime  ·  {hi - s['xp']:,} to level {lvl + 1}", 13, 500, MUTED)
    b += t(180, 178, "(1 contribution = 1 xp. yes, typo fixes count.)", 12, 500, MUTED)

    # real stats row
    stats = [
        ("quests", s["repos"], "public repos"),
        ("stars", s["stars"], "loot collected"),
        ("party", s["followers"], "followers"),
        ("days", days, "survived"),
    ]
    for i, (k, v, sub) in enumerate(stats):
        x = 36 + i * 118
        b += f'<rect x="{x}" y="232" width="106" height="84" rx="8" fill="{PAPER_2}" stroke="{INK}" stroke-width="2"/>'
        b += t(x + 53, 254, k.upper(), 11, 800, MUTED, "middle")
        b += t(x + 53, 286, f"{v:,}", 24, 800, anchor="middle")
        b += t(x + 53, 305, sub, 10, 500, MUTED, "middle")

    # attributes
    ax = 540
    b += t(ax, 104, "ATTRIBUTES", 14, 800)
    attrs = [
        ("INT", 9, "python", SKY),
        ("DEX", 4, "git rebase (scared)", LILAC),
        ("CHA", 7, "readme design", ROSE),
        ("STA", 2, "sleep", ROSE),
        ("MANA", 10, "chai. always chai.", BUTTER),
        ("LUCK", 3, "friday deploys", SAGE),
    ]
    for i, (k, v, note, col) in enumerate(attrs):
        y = 124 + i * 32
        b += t(ax, y + 13, k, 13, 800)
        b += blocks(ax + 52, y, v, 10, w=13, h=16, gap=3, fill=col)
        b += t(ax + 52 + 10 * 16 + 10, y + 13, note, 12, 500, MUTED)
    return svg(W, H, b)


def build_quest(q: dict, status: str) -> str:
    W, H = 480, 168
    fill = {"ACTIVE": BUTTER, "DONE": SAGE, "SIDE": LILAC}[status]
    label = {"ACTIVE": "IN PROGRESS", "DONE": "COMPLETED", "SIDE": "SIDE QUEST"}[status]
    style = (
        "@keyframes load{0%{transform:scaleX(0)}100%{transform:scaleX(1)}}"
        ".load{transform-box:fill-box;transform-origin:left;animation:load 3s steps(10) infinite}"
    )
    b = card(4, 4, W - 14, H - 14, PAPER, r=10, shadow=4)
    c, cw = chip(20, 18, label, fill, 11)
    b += c
    if q.get("private"):
        pc, pw = chip(20 + cw + 8, 18, "PRIVATE", PAPER_2, 11)
        b += pc + icon("lock", 20 + cw + 8 + pw + 6, 18, 2.5, override={"y": FAINT, "#": MUTED})
    st, sw = pixel_stars(0, 0, q["diff"])
    b += f'<g transform="translate({W - 28 - sw},16)">{st}</g>'
    b += t(W - 30 - sw - 6, 33, "difficulty", 10, 700, MUTED, "end")
    b += t(20, 72, q["title"], 20, 800)
    for i, line in enumerate(wrap(q["desc"], 50)[:2]):
        b += t(20, 96 + i * 18, line, 13, 500, MUTED)
    b += t(20, 146, f"loot: {q['loot']}", 12, 700, INK)
    if status == "ACTIVE":
        b += f'<rect x="{W - 186}" y="134" width="156" height="14" rx="3" fill="{PAPER_2}" stroke="{INK}" stroke-width="1.5"/>'
        b += f'<rect class="load" x="{W - 183}" y="137" width="150" height="8" fill="{BUTTER}"/>'
    return svg(W, H, b, style)


def build_locked_quest() -> str:
    W, H = 480, 168
    b = card(4, 4, W - 14, H - 14, PAPER_2, r=10, shadow=0, dashed=True)
    lw, lh = icon_size("lock", 4)
    b += icon("lock", W / 2 - 5 - lw / 2, 34, 4, override={"y": FAINT, "#": MUTED})
    b += t(W / 2 - 5, 104, "??? NEXT QUEST", 18, 800, MUTED, "middle")
    b += t(W / 2 - 5, 128, "got an idea? open an issue, I might grind it", 12, 500, MUTED, "middle")
    return svg(W, H, b)


def build_inventory() -> str:
    cols, sw, sh, gap = 6, 142, 78, 12
    rows = math.ceil(len(INVENTORY) / cols)
    W, H = 1000, 96 + rows * (sh + gap) + 30
    b = card(8, 8, W - 24, H - 24, PAPER)
    b += t(36, 50, "INVENTORY", 20, 800)
    lx = W - 46
    for key in ["cursed", "common", "rare", "legendary"]:
        col, name = RARITY[key]
        lx -= len(name) * 7 + 34
        b += f'<rect x="{lx}" y="38" width="14" height="14" rx="3" fill="{col}" stroke="{INK}" stroke-width="1.5"/>'
        b += t(lx + 20, 50, name.lower(), 11, 600, MUTED)
    for i, (item, rar) in enumerate(INVENTORY):
        r, c = divmod(i, cols)
        x, y = 36 + c * (sw + gap), 76 + r * (sh + gap)
        col, name = RARITY[rar]
        b += f'<rect x="{x}" y="{y}" width="{sw}" height="{sh}" rx="8" fill="{PAPER_2}" stroke="{INK}" stroke-width="2"/>'
        b += f'<rect x="{x}" y="{y}" width="{sw}" height="8" rx="3" fill="{col}" stroke="{INK}" stroke-width="2"/>'
        size = 14 if len(item) <= 14 else 12
        b += t(x + sw / 2, y + 44, item, size, 800, anchor="middle")
        b += t(x + sw / 2, y + 64, f"x1 · {name.lower()}", 10, 500, MUTED, "middle")
    return svg(W, H, b)


def build_achievements() -> str:
    cols, bw, bh, gap = 4, 220, 118, 14
    rows = math.ceil(len(ACHIEVEMENTS) / cols)
    W, H = 1000, 96 + rows * (bh + gap) + 24
    unlocked = sum(1 for a in ACHIEVEMENTS if a[2])
    b = card(8, 8, W - 24, H - 24, PAPER)
    b += t(36, 50, "ACHIEVEMENTS", 20, 800)
    b += t(W - 46, 50, f"{unlocked}/{len(ACHIEVEMENTS)} unlocked", 13, 600, MUTED, "end")
    for i, (title, sub, ok) in enumerate(ACHIEVEMENTS):
        r, c = divmod(i, cols)
        x, y = 36 + c * (bw + gap), 72 + r * (bh + gap)
        if ok:
            b += f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" fill="{PAPER_2}" stroke="{INK}" stroke-width="2"/>'
            # medal
            cx, cy = x + 36, y + 44
            b += f'<path d="M{cx - 10} {cy - 30} L{cx - 4} {cy - 12} L{cx + 4} {cy - 12} L{cx + 10} {cy - 30} Z" fill="{ROSE}" stroke="{INK}" stroke-width="1.8"/>'
            b += f'<circle cx="{cx}" cy="{cy}" r="17" fill="{BUTTER}" stroke="{INK}" stroke-width="2"/>'
            b += icon("star", cx - 10.5, cy - 10.5, 3, c=WHITE)
            b += t(x + 66, y + 42, title, 14, 800)
            for j, line in enumerate(wrap(sub, 20)[:3]):
                b += t(x + 66, y + 62 + j * 16, line, 11, 500, MUTED)
        else:
            b += f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" fill="none" stroke="{FAINT}" stroke-width="2" stroke-dasharray="6 5"/>'
            cx, cy = x + 36, y + 44
            b += f'<circle cx="{cx}" cy="{cy}" r="17" fill="none" stroke="{FAINT}" stroke-width="2" stroke-dasharray="4 4"/>'
            b += t(cx, cy + 6, "?", 17, 800, FAINT, "middle")
            b += t(x + 66, y + 42, title, 14, 800, MUTED)
            for j, line in enumerate(wrap(sub, 20)[:3]):
                b += t(x + 66, y + 62 + j * 16, line, 11, 500, FAINT)
            b += t(x + bw - 14, y + bh - 12, "LOCKED", 10, 800, FAINT, "end")
    return svg(W, H, b)


def build_snake(calendar) -> str:
    cols, pitch, cell = len(calendar), 18, 14
    W = 1000
    x0 = (W - cols * pitch) / 2 + (pitch - cell) / 2
    y0 = 34
    H = y0 + 7 * pitch + 28
    D, MOVE = 42.0, 0.92
    if NIGHT:
        levels = [PAPER_2, "#3A4434", "#526446", "#788B66", "#A3B590"]
        head, body = "#D9C98F", "#BFB07C"
    else:
        levels = [PAPER_2, "#D6DEC8", SAGE, SAGE_D, "#6B7F5A"]
        head, body = INK, "#4A4844"
    order = []
    for c in range(cols):
        rows = range(7) if c % 2 == 0 else range(6, -1, -1)
        order += [(c, r) for r in rows]
    n = len(order)
    centre = lambda c, r: (x0 + c * pitch + cell / 2, y0 + r * pitch + cell / 2)
    path = "M" + " L".join(f"{centre(c, r)[0]:.1f} {centre(c, r)[1]:.1f}" for c, r in order)

    style, b = "", card(8, 8, W - 24, H - 24, PAPER, shadow=5)
    for i, (c, r) in enumerate(order):
        lvl = calendar[c][r]
        if lvl is None:
            continue
        x, y = x0 + c * pitch, y0 + r * pitch
        col = levels[lvl]
        cls = ""
        if lvl > 0:
            p = MOVE * 100 * i / (n - 1)
            style += (f"@keyframes k{i}{{0%,{p:.2f}%{{fill:{col}}}{p + 0.05:.2f}%,99.6%{{fill:{levels[0]}}}100%{{fill:{col}}}}}"
                      f".k{i}{{animation:k{i} {D}s linear infinite}}")
            cls = f' class="k{i}"'
        b += f'<rect{cls} x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3" fill="{col}"/>'
    step = MOVE * D / (n - 1)
    seg = 6
    for k in range(seg - 1, -1, -1):
        size = cell - (2 if k else 0) - k * 0.8
        fill = head if k == 0 else body
        op = 1 - k * 0.11
        begin = k * step - D
        b += (f'<rect x="{-size / 2:.1f}" y="{-size / 2:.1f}" width="{size:.1f}" height="{size:.1f}" rx="4" fill="{fill}" opacity="{op:.2f}">'
              f'<animateMotion path="{path}" dur="{D}s" begin="{begin:.2f}s" repeatCount="indefinite" '
              f'calcMode="linear" keyPoints="0;1;1" keyTimes="0;{MOVE};1"/></rect>')
    b += t(x0, H - 26, "less", 10, 600, MUTED)
    for i, col in enumerate(levels):
        b += f'<rect x="{x0 + 32 + i * 14}" y="{H - 35}" width="10" height="10" rx="2" fill="{col}"/>'
    b += t(x0 + 32 + 5 * 14 + 4, H - 26, "more", 10, 600, MUTED)
    b += t(W - x0 - 4, H - 26, "every green square is a meal. commit more, he’s hungry.", 11, 700, MUTED, "end")
    return svg(W, H, b, style)


def build_footer() -> str:
    W, H = 1000, 150
    style = "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}"
    b = card(8, 8, W - 24, H - 24, INK, shadow=0)
    b += t(W / 2 - 22, 62, "GAME SAVED", 24, 800, PAPER, "middle", extra='letter-spacing="3"')
    b += icon("check", W / 2 + 80, 42, 3, ink=SAGE)
    b += t(W / 2 - 8, 96, "thanks for playing. continue?  [Y] / N", 15, 600, FAINT, "middle")
    b += f'<rect class="blink" x="{W / 2 + 168}" y="82" width="10" height="18" fill="{BUTTER}"/>'
    return svg(W, H, b, style)


# ---------------------------------------------------------------- main
def build_all(stats: dict) -> dict:
    files = {
        "header.svg": build_header(),
        "dialog.svg": build_dialog(),
        "stats.svg": build_stats(stats),
        "inventory.svg": build_inventory(),
        "achievements.svg": build_achievements(),
        "footer.svg": build_footer(),
        "snake.svg": build_snake(stats["calendar"]),
        "quest-locked.svg": build_locked_quest(),
        "doors.svg": build_doors(),
        "hotbar.svg": build_hotbar(),
        "layer-surface.svg": build_layer("grass", "SURFACE"),
        "layer-dirt.svg": build_layer("dirt", "DEPTH 8m"),
        "layer-stone.svg": build_layer("stone", "DEPTH 24m"),
        "layer-ore.svg": build_layer("deep", "DEPTH 40m"),
        "layer-bedrock.svg": build_layer("bedrock", "BEDROCK"),
        "label-active.svg": build_label("ACTIVE", "currently grinding these", BUTTER),
        "label-main.svg": build_label("COMPLETED", "loot claimed, bosses defeated", SAGE),
        "banner-quests.svg": build_banner("QUEST LOG", "every card is a repo. click one to enter.", "scroll", BUTTER),
        "banner-inventory.svg": build_banner("INVENTORY", "the stack I carry into every fight", "pack", ROSE),
        "banner-achievements.svg": build_banner("ACHIEVEMENTS", "some earned, some still pending", "trophy", SKY),
        "banner-snake.svg": build_banner("THE SNAKE", "he eats one commit at a time", "snake", SAGE),
        "banner-path.svg": build_banner("CHOOSE YOUR PATH", "four doors. pick wisely.", "door", LILAC),
    }
    for status, quests in (("ACTIVE", ACTIVE_QUESTS), ("DONE", MAIN_QUESTS), ("SIDE", SIDE_QUESTS)):
        for q in quests:
            files[f"quest-{q['repo'].lower().strip('-')}.svg"] = build_quest(q, status)
    return files


def main() -> None:
    offline = "--offline" in sys.argv
    token = None if offline else os.environ.get("GITHUB_TOKEN")
    stats = fetch_stats(token)
    OUT.mkdir(parents=True, exist_ok=True)
    count = 0
    for suffix, theme in (("", LIGHT), ("-dark", DARK)):
        globals().update(theme)
        for name, content in build_all(stats).items():
            (OUT / name.replace(".svg", f"{suffix}.svg")).write_text(content, encoding="utf-8")
            count += 1
    globals().update(LIGHT)
    print(f"wrote {count} cards (light + dark), xp={stats['xp']} level={level_for(stats['xp'])[0]}")


if __name__ == "__main__":
    main()
