"""Builds the RPG "save file" cards for the profile README.

Run locally:   GITHUB_TOKEN=$(gh auth token) python scripts/build_cards.py
Run offline:   python scripts/build_cards.py --offline   (uses fallback numbers)

Writes SVGs into assets/game/. A daily GitHub Action re-runs this so the
XP bar, level and stats stay real.
"""

from __future__ import annotations

import json
import math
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
PAPER = "#F6F0E4"
PAPER_2 = "#EDE5D5"
INK = "#2F2E2B"
MUTED = "#7D776C"
FAINT = "#C9BFAC"
SAGE = "#B5C4A1"
SAGE_D = "#8FA27A"
ROSE = "#E3B7AE"
BUTTER = "#EEDC9E"
SKY = "#B3C9D1"
LILAC = "#C9BFD8"

FONT = "ui-monospace, 'SFMono-Regular', 'JetBrains Mono', Menlo, Consolas, 'Courier New', monospace"

# ---------------------------------------------------------------- content
ACTIVE_QUESTS = [
    dict(repo="Voicee", title="CallFlow (Voicee)", desc="AI outbound calling agent: qualifies leads, hands off to humans",
         loot="Python · Asterisk · React · Docker", diff=5),
    dict(repo="ORBIT", title="ORBIT", desc="Matrix chat client for Android + desktop with voice, video, screen share",
         loot="Kotlin · Compose MP · WebRTC", diff=5),
    dict(repo="Education-", title="AI Core", desc="Open-source playground that explains AI visually, one visualizer at a time",
         loot="React · TypeScript · Vite", diff=4),
    dict(repo="JEPA-EC", title="JEPA-EC", desc="Reading the JEPA papers until the architecture finally makes sense",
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
    dict(repo="OSINT-PIC", title="POICC", desc="OSINT pipeline: collect, enrich, summarize and report live updates",
         loot="FastAPI · SQLAlchemy · LLMs", diff=5),
    dict(repo="TIKTOK-DATA", title="GHOST TikTok Suite", desc="Desktop toolkit for TikTok profile, video and comment analysis",
         loot="PySide6 · Selenium", diff=4),
    dict(repo="Instagram-scraper", title="Instagram Crawler", desc="GUI crawler for profiles, posts and comments, batch mode included",
         loot="Playwright · CustomTkinter", diff=3),
    dict(repo="TIKTOK-OSINT", title="TikTok OSINT", desc="Scripts for public TikTok data collection and digging",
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
    fallback = dict(xp=256, repos=31, stars=7, followers=5, joined="2023-03-18", this_year=256)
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
    per_year = {int(k[1:]): v["contributionCalendar"]["totalContributions"] for k, v in years.items()}
    return dict(
        xp=sum(per_year.values()),
        this_year=per_year.get(now.year, 0),
        repos=base["repositories"]["totalCount"],
        stars=sum(n["stargazerCount"] for n in base["repositories"]["nodes"]),
        followers=base["followers"]["totalCount"],
        joined=joined,
    )


def level_for(xp: int) -> tuple[int, int, int]:
    """Level curve: xp needed for level L is 10 * L^2."""
    lvl = max(1, int(math.sqrt(xp / 10)))
    lo, hi = 10 * lvl * lvl, 10 * (lvl + 1) ** 2
    return lvl, lo, hi


# ---------------------------------------------------------------- svg helpers
def t(x, y, s, size=14, weight=400, fill=INK, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>')


def card(x, y, w, h, fill=PAPER, r=12, shadow=5, stroke=2.5, dashed=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    out = ""
    if shadow:
        out += f'<rect x="{x + shadow}" y="{y + shadow}" width="{w}" height="{h}" rx="{r}" fill="{INK}"/>'
    out += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{INK}" stroke-width="{stroke}"{dash}/>')
    return out


def chip(x, y, label, fill, size=11):
    w = len(label) * size * 0.62 + 16
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{size + 10}" rx="4" fill="{fill}" stroke="{INK}" stroke-width="1.8"/>'
            + t(x + 8, y + size + 3, label, size, 700)), w


def blocks(x, y, n_filled, n_total, w=14, h=14, gap=3, fill=SAGE_D, empty=PAPER_2):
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


# ---------------------------------------------------------------- cards
def build_header() -> str:
    W, H = 1000, 300
    style = (
        "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
        "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}"
        "@keyframes chew{0%,100%{transform:translateX(0)}50%{transform:translateX(2px)}}"
        ".blink{animation:blink 1.1s steps(1) infinite}"
        ".bob{animation:bob 2.4s ease-in-out infinite}"
        ".chew{animation:chew .5s steps(2) infinite}"
    )
    b = card(8, 8, W - 24, H - 24, PAPER)
    # grass strip
    for i in range(0, W - 30, 12):
        hgt = 8 if (i // 12) % 3 else 12
        b += f'<rect x="{14 + i}" y="{H - 22 - hgt}" width="8" height="{hgt}" fill="{SAGE}"/>'
    # cow
    colors = {"#": INK, "w": PAPER, "p": ROSE}
    b += '<g class="bob">'
    b += f'<g class="chew">{sprite(COW, 60, 88, 7, colors)}</g>'
    b += sprite(COW_BODY, 60 + 7 * 7, 88 + 7 * 9, 7, colors)
    b += "</g>"
    # speech bubble
    b += f'<rect x="40" y="30" width="210" height="44" rx="10" fill="#FFFFFF" stroke="{INK}" stroke-width="2"/>'
    b += f'<path d="M90 74 L98 86 L106 74" fill="#FFFFFF" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
    b += f'<rect x="91" y="71" width="14" height="4" fill="#FFFFFF"/>'
    b += t(145, 50, "moo. it works on", 13, 600, anchor="middle")
    b += t(145, 66, "my machine.", 13, 600, anchor="middle")

    # title block
    c, w = chip(330, 46, "PLAYER 1", BUTTER, 12)
    b += c
    c2, _ = chip(330 + w + 10, 46, "ONLINE", SAGE, 12)
    b += c2
    b += t(330, 120, "MUZAMMIL HAIDER", 46, 800)
    b += t(330, 156, "class: AI engineer · subclass: python goblin", 16, 500, MUTED)
    b += t(330, 182, "region: Islamabad, PK · server: localhost:8000", 16, 500, MUTED)
    b += t(330, 236, "▶ PRESS START", 18, 800, extra='class="blink"')
    b += t(W - 40, 236, "difficulty: prod", 13, 600, MUTED, "end")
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
    label = {"ACTIVE": "IN PROGRESS", "DONE": "COMPLETED ✓", "SIDE": "SIDE QUEST"}[status]
    style = (
        "@keyframes load{0%{width:0}100%{width:150px}}"
        ".load{animation:load 3s steps(10) infinite}"
    )
    b = card(4, 4, W - 14, H - 14, PAPER, r=10, shadow=4)
    c, _ = chip(20, 18, label, fill, 11)
    b += c
    stars = "★" * q["diff"] + "☆" * (5 - q["diff"])
    b += t(W - 30, 33, stars, 14, 700, INK, "end")
    b += t(20, 72, q["title"], 20, 800)
    for i, line in enumerate(wrap(q["desc"], 50)[:2]):
        b += t(20, 96 + i * 18, line, 13, 500, MUTED)
    b += t(20, 146, f"loot: {q['loot']}", 12, 700, INK)
    if status == "ACTIVE":
        b += f'<rect x="{W - 186}" y="134" width="156" height="14" rx="3" fill="{PAPER_2}" stroke="{INK}" stroke-width="1.5"/>'
        b += f'<rect class="load" x="{W - 183}" y="137" width="0" height="8" fill="{BUTTER}"/>'
    return svg(W, H, b, style)


def build_locked_quest() -> str:
    W, H = 480, 168
    b = card(4, 4, W - 14, H - 14, PAPER_2, r=10, shadow=0, dashed=True)
    b += t(W / 2 - 5, 66, "🔒", 28, 400, anchor="middle")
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
            b += t(cx, cy + 6, "★", 17, 700, INK, "middle")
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


def build_footer() -> str:
    W, H = 1000, 150
    style = "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}"
    b = card(8, 8, W - 24, H - 24, INK, shadow=0)
    b += t(W / 2 - 8, 62, "GAME SAVED ✓", 24, 800, PAPER, "middle")
    b += t(W / 2 - 8, 96, "thanks for playing. continue?  [Y] / N", 15, 600, FAINT, "middle")
    b += f'<rect class="blink" x="{W / 2 + 168}" y="82" width="10" height="18" fill="{BUTTER}"/>'
    return svg(W, H, b, style)


# ---------------------------------------------------------------- main
def main() -> None:
    offline = "--offline" in sys.argv
    token = None if offline else os.environ.get("GITHUB_TOKEN")
    stats = fetch_stats(token)
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "header.svg": build_header(),
        "stats.svg": build_stats(stats),
        "inventory.svg": build_inventory(),
        "achievements.svg": build_achievements(),
        "footer.svg": build_footer(),
        "quest-locked.svg": build_locked_quest(),
    }
    for status, quests in (("ACTIVE", ACTIVE_QUESTS), ("DONE", MAIN_QUESTS), ("SIDE", SIDE_QUESTS)):
        for q in quests:
            files[f"quest-{q['repo'].lower().strip('-')}.svg"] = build_quest(q, status)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
    print(f"wrote {len(files)} cards · xp={stats['xp']} level={level_for(stats['xp'])[0]}")


if __name__ == "__main__":
    main()
