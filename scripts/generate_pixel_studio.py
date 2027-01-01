#!/usr/bin/env python3
"""Generate GitSkins Pixel Studio-style dark/light SVGs for @notanlee."""

from __future__ import annotations

import datetime as dt
import io
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "pixel-studio"
CACHE_PATH = Path(os.environ.get("TEMP", "/tmp")) / "notanlee_stats.json"

THEMES = {
    "dark": {
        "card_bg": "#151B23",
        "card_border": "#262C36",
        "accent": "#3FB950",
        "accent_soft": "#7EE787",
        "text": "#F0F6FC",
        "muted": "#9198A1",
        "dash": "#262C36",
        "avatar_border": "#F0F6FC",
        "heatmap": ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"],
        "room_border": "#262C36",
        "wall_a": "#1C2130",
        "wall_b": "#232A3B",
        "floor_a": "#3A2C24",
        "floor_b": "#33261F",
        "baseboard": "#2B2118",
        "window_frame": "#11151D",
        "window_sill": "#6B4A32",
        "sky": "#7D8FA3",
        "rain": "#A5C8FF",
        "cloud": "#FFFFFF",
        "desk_top": "#6B4A32",
        "desk_front": "#563A27",
        "desk_leg": "#432D1F",
        "monitor_bezel": "#11151D",
        "monitor_screen": "#181F2A",
        "monitor_prompt": "#C9D1D9",
        "chair": "#2B3242",
        "chair_hi": "#394256",
        "nameplate_bg": "#F4E9D4",
        "nameplate_fg": "#1C2130",
        "nameplate_border": "#11151D",
        "clock_face": "#F4E9D4",
        "clock_rim": "#11151D",
        "lamp_shade": "#F2D06B",
        "lamp_glow": "#F2D06B",
        "shelf": "#563A27",
        "shelf_edge": "#6B4A32",
        "pot": "#9E5330",
        "pot_rim": "#B5623B",
        "plant_a": "#2EA043",
        "plant_b": "#3FB950",
        "mug": "#F0F6FC",
        "cat_a": "#E59A4B",
        "cat_b": "#C47A31",
        "cat_ear": "#F2B87A",
        "z_color": "#9198A1",
        "watermark": "#6E7681",
        "card_tiles": {
            "sonora": ("#163659", "#3178C6", "#204E81"),
            "mc-sniper": ("#123823", "#3FB950", "#1F6F3D"),
            "focus-timer": ("#4A1D18", "#F05138", "#A33422"),
            "notanlee-site": ("#2D1B4E", "#A371F7", "#6E40C9"),
        },
    },
    "light": {
        "card_bg": "#F6F8FA",
        "card_border": "#D0D7DE",
        "accent": "#1A7F37",
        "accent_soft": "#7EE787",
        "text": "#1F2328",
        "muted": "#57606A",
        "dash": "#D0D7DE",
        "avatar_border": "#1F2328",
        "heatmap": ["#EBEDF0", "#9BE9A8", "#40C463", "#30A14E", "#216E39"],
        "room_border": "#D0D7DE",
        "wall_a": "#DCE4F0",
        "wall_b": "#CFD9E8",
        "floor_a": "#8C684C",
        "floor_b": "#7A5940",
        "baseboard": "#5E4330",
        "window_frame": "#3B4454",
        "window_sill": "#8C684C",
        "sky": "#9DC3E6",
        "rain": "#E6F2FF",
        "cloud": "#FFFFFF",
        "desk_top": "#A07654",
        "desk_front": "#805C40",
        "desk_leg": "#664830",
        "monitor_bezel": "#24292F",
        "monitor_screen": "#181F2A",
        "monitor_prompt": "#C9D1D9",
        "chair": "#424A53",
        "chair_hi": "#57606A",
        "nameplate_bg": "#FFF8E7",
        "nameplate_fg": "#1F2328",
        "nameplate_border": "#3B4454",
        "clock_face": "#FFF8E7",
        "clock_rim": "#3B4454",
        "lamp_shade": "#F2C94C",
        "lamp_glow": "#F2D06B",
        "shelf": "#805C40",
        "shelf_edge": "#A07654",
        "pot": "#B5623B",
        "pot_rim": "#C9754D",
        "plant_a": "#1A7F37",
        "plant_b": "#2DA44E",
        "mug": "#FFFFFF",
        "cat_a": "#E59A4B",
        "cat_b": "#C47A31",
        "cat_ear": "#F2B87A",
        "z_color": "#57606A",
        "watermark": "#57606A",
        "card_tiles": {
            "sonora": ("#DDF4FF", "#0969DA", "#218BFF"),
            "mc-sniper": ("#DAFBE1", "#1A7F37", "#2DA44E"),
            "focus-timer": ("#FFEBE9", "#CF222E", "#FA4549"),
            "notanlee-site": ("#FBEFFF", "#8250DF", "#A475F9"),
        },
    },
}

# Crisp 5x7 pixel bitmap font
FONT_5X7: dict[str, list[str]] = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}

STAR_SPRITE = [
    "...#...",
    "...#...",
    "..###..",
    "#######",
    ".#####.",
    ".##.##.",
    "#.....#",
]

# 4 unique symmetric 8x8 pixel-invader style sprites (2 = bright, 1 = shadow)
PROJECT_SPRITES = {
    "sonora": [
        "00222200",
        "02211220",
        "22100122",
        "21222212",
        "21200212",
        "22122122",
        "02100120",
        "20011002",
    ],
    "mc-sniper": [
        "22222222",
        "21111112",
        "21000012",
        "21022012",
        "21222212",
        "21200212",
        "21111112",
        "22222222",
    ],
    "focus-timer": [
        "00222200",
        "02111120",
        "21222212",
        "21022012",
        "21002212",
        "21222212",
        "02111120",
        "00200200",
    ],
    "notanlee-site": [
        "02000020",
        "00222200",
        "02122120",
        "22211222",
        "20222202",
        "20100102",
        "00200200",
        "02000020",
    ],
}


def pixel_text_width(text: str, scale: float, gap: float | None = None) -> float:
    if not text:
        return 0.0
    g = scale if gap is None else gap
    return len(text) * (5 * scale) + (len(text) - 1) * g


def render_pixel_text(
    text: str,
    x: float,
    y: float,
    scale: float,
    color: str,
    gap: float | None = None,
    align: str = "left",
) -> str:
    text = text.upper()
    g = scale if gap is None else gap
    total_w = pixel_text_width(text, scale, g)
    if align == "center":
        start_x = x - total_w / 2.0
    elif align == "right":
        start_x = x - total_w
    else:
        start_x = x

    rects = []
    cx = start_x
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for row_idx, row in enumerate(glyph):
            col = 0
            while col < len(row):
                if row[col] == "#":
                    end = col
                    while end + 1 < len(row) and row[end + 1] == "#":
                        end += 1
                    w = (end - col + 1) * scale
                    rects.append(
                        f'<rect x="{cx + col * scale:.2f}" y="{y + row_idx * scale:.2f}" '
                        f'width="{w:.2f}" height="{scale:.2f}" fill="{color}"/>'
                    )
                    col = end + 1
                else:
                    col += 1
        cx += 5 * scale + g
    return "\n".join(rects)


def render_sprite(grid: list[str], x: float, y: float, size: float, c_bright: str, c_mid: str) -> str:
    rects = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "2":
                fill = c_bright
            elif ch == "1":
                fill = c_mid
            else:
                continue
            rects.append(
                f'<rect x="{x + c * size:.2f}" y="{y + r * size:.2f}" '
                f'width="{size:.2f}" height="{size:.2f}" fill="{fill}"/>'
            )
    return "\n".join(rects)


def render_star(x: float, y: float, size: float, color: str) -> str:
    rects = []
    for r, row in enumerate(STAR_SPRITE):
        for c, ch in enumerate(row):
            if ch == "#":
                rects.append(
                    f'<rect x="{x + c * size:.2f}" y="{y + r * size:.2f}" '
                    f'width="{size:.2f}" height="{size:.2f}" fill="{color}"/>'
                )
    return "\n".join(rects)


def load_stats() -> dict:
    if CACHE_PATH.exists():
        raw = CACHE_PATH.read_text(encoding="utf-8-sig")
        data = json.loads(raw)
        if "data" in data and "viewer" in data["data"]:
            return data["data"]["viewer"]

    query = {
        "query": (
            "query { viewer { login name bio avatarUrl followers { totalCount } "
            "repositories(first: 50, ownerAffiliations: OWNER, privacy: PUBLIC) { "
            "totalCount nodes { name stargazerCount description primaryLanguage { name color } url "
            "defaultBranchRef { target { ... on Commit { history(first: 5) { "
            "nodes { messageHeadline committedDate } } } } } } } "
            "pullRequests { totalCount } "
            "contributionsCollection { totalCommitContributions totalPullRequestContributions "
            "contributionCalendar { totalContributions weeks { contributionDays { date contributionCount color } } } } } }"
        )
    }
    proc = subprocess.run(
        ["gh", "api", "graphql", "--input", "-"],
        input=json.dumps(query),
        text=True,
        capture_output=True,
        check=True,
    )
    CACHE_PATH.write_text(proc.stdout, encoding="utf-8")
    return json.loads(proc.stdout)["data"]["viewer"]


def compute_streaks(weeks: list[dict]) -> tuple[int, int]:
    days = []
    for w in weeks:
        for d in w.get("contributionDays", []):
            days.append((d["date"], int(d["contributionCount"])))
    days.sort(key=lambda item: item[0])

    best = 0
    run = 0
    for _, count in days:
        if count > 0:
            run += 1
            if run > best:
                best = run
        else:
            run = 0

    current = 0
    # Walk backwards from the latest day (allow today to be 0 if yesterday had a contribution)
    idx = len(days) - 1
    if idx >= 0 and days[idx][1] == 0:
        idx -= 1
    while idx >= 0 and days[idx][1] > 0:
        current += 1
        idx -= 1
    return current, best


def pixelate_avatar_rects(avatar_url: str, x: float, y: float, total_size: float = 132.0, grid_n: int = 24) -> str:
    cell = total_size / grid_n
    try:
        req = urllib.request.Request(avatar_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            img_bytes = resp.read()
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        w, h = img.size
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        img = img.crop((left, top, left + side, top + side))
        img = img.resize((grid_n, grid_n), Image.Resampling.BILINEAR)
        img = img.quantize(colors=28, method=Image.Quantize.MEDIANCUT).convert("RGB")
        pixels = img.load()
        rects = []
        for r in range(grid_n):
            c = 0
            while c < grid_n:
                rgb = pixels[c, r]
                end = c
                while end + 1 < grid_n and pixels[end + 1, r] == rgb:
                    end += 1
                hex_c = f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
                rects.append(
                    f'<rect x="{x + c * cell:.2f}" y="{y + r * cell:.2f}" '
                    f'width="{(end - c + 1) * cell + 0.05:.2f}" height="{cell + 0.05:.2f}" fill="{hex_c}"/>'
                )
                c = end + 1
        return "\n".join(rects)
    except Exception as exc:
        print(f"Warning: avatar download failed ({exc}), using fallback pixel portrait", file=sys.stderr)
        # Cute fallback 8x8 pixel dev face
        palette = {".": "#F0D890", "H": "#24292F", "S": "#F0C090", "E": "#11151D", "B": "#3FB950"}
        art = [
            "..HHHH..",
            ".HHHHHH.",
            ".HSSSSH.",
            ".HSESSH.",
            ".HSSSSH.",
            "..SSSS..",
            ".BBBBBB.",
            "BBBBBBBB",
        ]
        fc = total_size / 8.0
        rects = []
        for r, row in enumerate(art):
            for c, ch in enumerate(row):
                rects.append(
                    f'<rect x="{x + c * fc:.2f}" y="{y + r * fc:.2f}" '
                    f'width="{fc + 0.05:.2f}" height="{fc + 0.05:.2f}" fill="{palette[ch]}"/>'
                )
        return "\n".join(rects)


def get_recent_commits(viewer: dict) -> list[str]:
    allowed = {"sonora", "mc-sniper", "focus-timer", "notanlee.github.io"}
    items = []
    for repo in viewer["repositories"]["nodes"]:
        rname = repo["name"]
        if rname not in allowed:
            continue
        ref = repo.get("defaultBranchRef")
        if not ref:
            continue
        for node in ref["target"]["history"]["nodes"]:
            msg = node["messageHeadline"].strip()
            date = node["committedDate"]
            if msg.lower().startswith("merge pull request"):
                continue
            label = f"{rname}: {msg}"
            if len(label) > 36:
                label = label[:35] + "…"
            items.append((date, label))
    items.sort(key=lambda it: it[0], reverse=True)
    lines = [label for _, label in items[:8]]
    if not lines:
        lines = [
            "sonora: native Apple Music desktop",
            "mc-sniper: v1.2.0 update",
            "focus-timer: update README",
            "notanlee.github.io: v20 release",
        ]
    return lines


def gen_pixel_room(theme: dict, commits: list[str]) -> str:
    # Vertical wallpaper stripes
    stripes = []
    for sx in range(0, 880, 32):
        stripes.append(f'<rect x="{sx}" y="0" width="16" height="332" fill="{theme["wall_b"]}"/>')

    # Floor planks
    planks = []
    for py, col in [(332, theme["floor_a"]), (360, theme["floor_b"]), (390, theme["floor_a"]), (420, theme["floor_b"])]:
        planks.append(f'<rect x="0" y="{py}" width="880" height="30" fill="{col}"/>')
        planks.append(f'<rect x="0" y="{py}" width="880" height="2" fill="{theme["baseboard"]}" opacity="0.55"/>')

    # Animated rain drops inside window panes
    rain_drops = []
    drop_positions = [
        (82, 130, "1.1s", "0s"),
        (106, 150, "0.9s", "0.3s"),
        (128, 125, "1.2s", "0.6s"),
        (158, 140, "1.0s", "0.2s"),
        (182, 122, "1.15s", "0.5s"),
        (202, 156, "0.95s", "0.1s"),
        (94, 185, "1.05s", "0.4s"),
        (168, 195, "1.2s", "0.7s"),
    ]
    for dx, dy, dur, begin in drop_positions:
        rain_drops.append(
            f'<rect x="{dx}" y="{dy}" width="3" height="10" fill="{theme["rain"]}" opacity="0.85">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'from="0 -25" to="0 55" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0.9;0.9;0" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>'
            f"</rect>"
        )

    # Scrolling commit log inside monitor
    log_lines = []
    loop_commits = ["$ git log --oneline"] + commits + ["$ git log --oneline"] + commits[:4]
    for idx, line in enumerate(loop_commits):
        ly = 212 + idx * 16
        fill = theme["monitor_prompt"] if line.startswith("$ ") else theme["accent_soft"]
        log_lines.append(
            f'<text x="342" y="{ly}" fill="{fill}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="8.6">{escape(line)}</text>'
        )
    scroll_dist = (len(commits) + 1) * 16

    nameplate_text = render_pixel_text("NOTANLEE", 440, 62, 3.0, theme["nameplate_fg"], gap=3.0, align="center")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="448" viewBox="0 0 880 448" shape-rendering="crispEdges">
  <defs>
    <clipPath id="roomClip"><rect x="0" y="0" width="880" height="448" rx="12"/></clipPath>
    <clipPath id="winClip"><rect x="68" y="108" width="144" height="132"/></clipPath>
    <clipPath id="screenClip"><rect x="332" y="182" width="216" height="106"/></clipPath>
  </defs>

  <g clip-path="url(#roomClip)">
    <!-- Wallpaper -->
    <rect x="0" y="0" width="880" height="332" fill="{theme["wall_a"]}"/>
    {"".join(stripes)}

    <!-- Baseboard & floor -->
    <rect x="0" y="324" width="880" height="10" fill="{theme["baseboard"]}"/>
    {"".join(planks)}

    <!-- Left 4-pane window with live-style rain -->
    <rect x="58" y="98" width="164" height="152" fill="{theme["window_frame"]}"/>
    <rect x="68" y="108" width="144" height="132" fill="{theme["sky"]}"/>
    <g clip-path="url(#winClip)">
      <!-- Pixel clouds -->
      <rect x="82" y="128" width="38" height="10" fill="{theme["cloud"]}" opacity="0.9"/>
      <rect x="92" y="120" width="22" height="8" fill="{theme["cloud"]}" opacity="0.9"/>
      <rect x="148" y="142" width="44" height="10" fill="{theme["cloud"]}" opacity="0.85"/>
      <rect x="160" y="134" width="24" height="8" fill="{theme["cloud"]}" opacity="0.85"/>
      <rect x="78" y="196" width="32" height="8" fill="{theme["cloud"]}" opacity="0.65"/>
      {"".join(rain_drops)}
    </g>
    <!-- Window mullions -->
    <rect x="137" y="108" width="6" height="132" fill="{theme["window_frame"]}"/>
    <rect x="68" y="171" width="144" height="6" fill="{theme["window_frame"]}"/>
    <!-- Window sill -->
    <rect x="50" y="246" width="180" height="10" fill="{theme["window_sill"]}"/>
    <rect x="50" y="256" width="180" height="4" fill="{theme["desk_leg"]}"/>

    <!-- Potted pixel plant -->
    <rect x="108" y="330" width="44" height="32" fill="{theme["pot"]}"/>
    <rect x="102" y="322" width="56" height="10" fill="{theme["pot_rim"]}"/>
    <rect x="126" y="274" width="8" height="48" fill="{theme["plant_a"]}"/>
    <rect x="106" y="286" width="20" height="10" fill="{theme["plant_b"]}"/>
    <rect x="134" y="294" width="22" height="10" fill="{theme["plant_b"]}"/>
    <rect x="114" y="268" width="14" height="10" fill="{theme["plant_b"]}"/>
    <rect x="130" y="272" width="18" height="10" fill="{theme["plant_a"]}"/>

    <!-- Wall-mounted cream nameplate -->
    <rect x="316" y="46" width="248" height="54" fill="{theme["nameplate_border"]}"/>
    <rect x="322" y="52" width="236" height="42" fill="{theme["nameplate_bg"]}"/>
    {nameplate_text}

    <!-- Wall analog clock -->
    <rect x="688" y="54" width="64" height="64" rx="32" fill="{theme["clock_rim"]}"/>
    <rect x="694" y="60" width="52" height="52" rx="26" fill="{theme["clock_face"]}"/>
    <rect x="719" y="66" width="2" height="5" fill="{theme["clock_rim"]}"/>
    <rect x="719" y="101" width="2" height="5" fill="{theme["clock_rim"]}"/>
    <rect x="700" y="85" width="5" height="2" fill="{theme["clock_rim"]}"/>
    <rect x="735" y="85" width="5" height="2" fill="{theme["clock_rim"]}"/>
    <line x1="720" y1="86" x2="709" y2="78" stroke="{theme["clock_rim"]}" stroke-width="3"/>
    <line x1="720" y1="86" x2="733" y2="73" stroke="{theme["clock_rim"]}" stroke-width="2"/>

    <!-- Top shelf: color-coded language books -->
    <rect x="636" y="182" width="180" height="8" fill="{theme["shelf_edge"]}"/>
    <rect x="636" y="190" width="180" height="4" fill="{theme["shelf"]}"/>
    <!-- Books: TS, Rust, Swift, Java, Python -->
    <rect x="648" y="138" width="18" height="44" fill="#3178C6"/>
    <rect x="652" y="144" width="10" height="4" fill="#A5C8FF"/>
    <rect x="668" y="146" width="16" height="36" fill="#DEA584"/>
    <rect x="672" y="152" width="8" height="4" fill="#563A27"/>
    <rect x="686" y="134" width="20" height="48" fill="#F05138"/>
    <rect x="690" y="142" width="12" height="4" fill="#FFC9C0"/>
    <rect x="708" y="144" width="16" height="38" fill="#B07219"/>
    <rect x="726" y="140" width="18" height="42" fill="#3572A5"/>
    <rect x="730" y="146" width="10" height="4" fill="#FFD43B"/>
    <rect x="748" y="148" width="14" height="34" fill="#3FB950"/>

    <!-- Bottom shelf: 3 gold pixel trophies -->
    <rect x="636" y="256" width="180" height="8" fill="{theme["shelf_edge"]}"/>
    <rect x="636" y="264" width="180" height="4" fill="{theme["shelf"]}"/>
    <g>
      <rect x="722" y="232" width="18" height="12" fill="#F2C94C"/>
      <rect x="727" y="244" width="8" height="6" fill="#D4A017"/>
      <rect x="724" y="250" width="14" height="6" fill="#8C684C"/>

      <rect x="750" y="228" width="18" height="16" fill="#F2C94C"/>
      <rect x="755" y="244" width="8" height="6" fill="#D4A017"/>
      <rect x="752" y="250" width="14" height="6" fill="#8C684C"/>

      <rect x="778" y="234" width="18" height="10" fill="#F2C94C"/>
      <rect x="783" y="244" width="8" height="6" fill="#D4A017"/>
      <rect x="780" y="250" width="14" height="6" fill="#8C684C"/>
    </g>

    <!-- Sleeping orange pixel cat -->
    <g>
      <rect x="668" y="348" width="54" height="22" fill="{theme["cat_a"]}"/>
      <rect x="652" y="356" width="18" height="12" fill="{theme["cat_b"]}"/>
      <rect x="712" y="338" width="24" height="24" fill="{theme["cat_a"]}"/>
      <rect x="714" y="332" width="6" height="6" fill="{theme["cat_a"]}"/>
      <rect x="728" y="332" width="6" height="6" fill="{theme["cat_a"]}"/>
      <rect x="716" y="334" width="3" height="3" fill="{theme["cat_ear"]}"/>
      <rect x="730" y="334" width="3" height="3" fill="{theme["cat_ear"]}"/>
      <rect x="720" y="346" width="4" height="2" fill="#11151D"/>
      <rect x="728" y="346" width="4" height="2" fill="#11151D"/>
      <rect x="684" y="348" width="6" height="12" fill="{theme["cat_b"]}"/>
      <rect x="698" y="348" width="6" height="12" fill="{theme["cat_b"]}"/>
      <text x="742" y="318" fill="{theme["z_color"]}" font-family="ui-monospace, monospace" font-size="14" font-weight="700">
        Z
        <animate attributeName="opacity" values="0.2;1;0.2" dur="2.6s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 6; 4 -8; 0 6" dur="2.6s" repeatCount="indefinite"/>
      </text>
    </g>

    <!-- Desk lamp with soft warm cone -->
    <polygon points="274,200 326,200 356,304 244,304" fill="{theme["lamp_glow"]}" opacity="0.11"/>
    <rect x="292" y="200" width="8" height="98" fill="{theme["monitor_bezel"]}"/>
    <rect x="276" y="294" width="40" height="8" fill="{theme["monitor_bezel"]}"/>
    <rect x="272" y="182" width="48" height="22" fill="{theme["lamp_shade"]}"/>

    <!-- Wide monitor -->
    <rect x="322" y="172" width="236" height="126" fill="{theme["monitor_bezel"]}"/>
    <rect x="332" y="182" width="216" height="106" fill="{theme["monitor_screen"]}"/>
    <g clip-path="url(#screenClip)">
      <g>
        {"".join(log_lines)}
        <animateTransform attributeName="transform" type="translate" from="0 0" to="0 -{scroll_dist}" dur="16s" repeatCount="indefinite"/>
      </g>
    </g>
    <!-- Monitor stand -->
    <rect x="424" y="298" width="32" height="8" fill="{theme["monitor_bezel"]}"/>

    <!-- Steaming white coffee mug -->
    <rect x="572" y="278" width="22" height="26" fill="{theme["mug"]}"/>
    <rect x="594" y="284" width="6" height="14" fill="{theme["mug"]}"/>
    <rect x="576" y="266" width="3" height="8" fill="{theme["mug"]}" opacity="0.55">
      <animate attributeName="opacity" values="0.1;0.65;0.1" dur="2.2s" repeatCount="indefinite"/>
      <animateTransform attributeName="transform" type="translate" values="0 2;0 -8" dur="2.2s" repeatCount="indefinite"/>
    </rect>
    <rect x="585" y="262" width="3" height="8" fill="{theme["mug"]}" opacity="0.45">
      <animate attributeName="opacity" values="0.1;0.6;0.1" dur="2.5s" begin="0.7s" repeatCount="indefinite"/>
      <animateTransform attributeName="transform" type="translate" values="0 2;0 -8" dur="2.5s" begin="0.7s" repeatCount="indefinite"/>
    </rect>

    <!-- Wooden desk -->
    <rect x="242" y="302" width="396" height="14" fill="{theme["desk_top"]}"/>
    <rect x="242" y="316" width="396" height="10" fill="{theme["desk_front"]}"/>
    <rect x="262" y="326" width="18" height="62" fill="{theme["desk_leg"]}"/>
    <rect x="600" y="326" width="18" height="62" fill="{theme["desk_leg"]}"/>

    <!-- Pixel office chair -->
    <rect x="404" y="286" width="72" height="58" fill="{theme["chair"]}"/>
    <rect x="410" y="292" width="60" height="46" fill="{theme["chair_hi"]}"/>
    <rect x="434" y="344" width="12" height="36" fill="{theme["monitor_bezel"]}"/>
    <rect x="402" y="380" width="76" height="8" fill="{theme["monitor_bezel"]}"/>

    <!-- Subtle watermark -->
    <text x="860" y="432" text-anchor="end" fill="{theme["watermark"]}" font-family="ui-monospace, monospace" font-size="11">@notanlee</text>
  </g>
  <rect x="0.5" y="0.5" width="879" height="447" rx="12" fill="none" stroke="{theme["room_border"]}"/>
</svg>'''


def gen_studio_about(theme: dict, viewer: dict, avatar_rects: str) -> str:
    header = render_pixel_text("> ABOUT", 36, 36, 3.0, theme["accent"], gap=3.0)
    followers = viewer["followers"]["totalCount"]
    pub_repos = viewer["repositories"]["totalCount"]
    f_label = "follower" if followers == 1 else "followers"
    meta = f"@{viewer['login']} · guns.lol/notanlee · {followers} {f_label} · {pub_repos} public repositories"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="230" viewBox="0 0 880 230">
  <rect x="0.5" y="0.5" width="879" height="229" rx="14" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>

  <!-- > ABOUT pixel header -->
  <g shape-rendering="crispEdges">
    {header}
  </g>

  <!-- Name, bio, metadata -->
  <text x="36" y="106" fill="{theme["text"]}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', sans-serif" font-size="30" font-weight="800">{escape(viewer["name"] or viewer["login"])}</text>
  <text x="36" y="140" fill="{theme["text"]}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', sans-serif" font-size="16.5" opacity="0.92">mck larper — building desktop apps, iOS utilities, and Minecraft tools.</text>
  <text x="36" y="164" fill="{theme["muted"]}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', sans-serif" font-size="15.5">Working on sonora right now.</text>
  <text x="36" y="196" fill="{theme["muted"]}" font-family="ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace" font-size="13">{escape(meta)}</text>

  <!-- Pixelated avatar in crisp square border -->
  <g shape-rendering="crispEdges">
    <rect x="706" y="45" width="140" height="140" fill="{theme["card_bg"]}" stroke="{theme["avatar_border"]}" stroke-width="2"/>
    {avatar_rects}
  </g>
</svg>'''


def gen_pixel_hud(theme: dict, commits: int, prs: int, stars: int, best_streak: int) -> str:
    cols = [
        (36, str(commits), "COMMITS"),
        (246, str(prs), "PULL REQS"),
        (456, str(stars), "STARS"),
        (666, f"{best_streak}D", "BEST STREAK"),
    ]
    parts = []
    for cx, val, label in cols:
        parts.append(render_pixel_text(val, cx, 18, 4.0, theme["text"], gap=4.0))
        parts.append(render_pixel_text(label, cx, 55, 2.0, theme["muted"], gap=2.0))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="84" viewBox="0 0 880 84" shape-rendering="crispEdges">
  <rect x="0.5" y="0.5" width="879" height="83" rx="12" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>
  {"".join(parts)}
</svg>'''


def gen_pixel_header(theme: dict, title: str) -> str:
    header_text = f"> {title}"
    scale = 3.0
    text_w = pixel_text_width(header_text, scale, scale)
    line_x = 12 + text_w + 20
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="44" viewBox="0 0 880 44" shape-rendering="crispEdges">
  {render_pixel_text(header_text, 12, 12, scale, theme["accent"], gap=scale)}
  <line x1="{line_x:.1f}" y1="22.5" x2="868" y2="22.5" stroke="{theme["dash"]}" stroke-width="2" stroke-dasharray="5 6"/>
</svg>'''


def gen_project_card(
    theme: dict,
    slug: str,
    name: str,
    desc_lines: list[str],
    stars: int,
    lang_code: str,
    lang_label: str,
) -> str:
    tile_bg, c_bright, c_mid = theme["card_tiles"][slug]
    sprite = render_sprite(PROJECT_SPRITES[slug], 36, 46, 9.5, c_bright, c_mid)
    star_icon = render_star(148, 126, 2.0, theme["accent"])
    star_text = render_pixel_text(str(stars), 168, 126, 2.0, theme["accent"], gap=2.0)

    desc_svg = []
    for idx, line in enumerate(desc_lines[:2]):
        desc_svg.append(
            f'<text x="148" y="{78 + idx * 19}" fill="{theme["muted"]}" '
            f'font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', sans-serif" font-size="13">{escape(line)}</text>'
        )

    lang_text_x = 398
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="430" height="168" viewBox="0 0 430 168">
  <rect x="0.5" y="0.5" width="429" height="167" rx="12" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>

  <!-- Left pixel emblem tile -->
  <rect x="24" y="34" width="100" height="100" rx="8" fill="{tile_bg}"/>
  <g shape-rendering="crispEdges">
    {sprite}
  </g>

  <!-- Repo title & description -->
  <text x="148" y="54" fill="{theme["text"]}" font-family="ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace" font-size="15" font-weight="700">{escape(name)}</text>
  {"".join(desc_svg)}

  <!-- Bottom metadata row -->
  <g shape-rendering="crispEdges">
    {star_icon}
    {star_text}
    <rect x="292" y="123" width="22" height="18" rx="3" fill="{c_bright}"/>
  </g>
  <text x="303" y="136" text-anchor="middle" fill="#FFFFFF" font-family="ui-monospace, monospace" font-size="9.5" font-weight="800">{escape(lang_code)}</text>
  <text x="322" y="136" fill="{theme["muted"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12">{escape(lang_label)}</text>
</svg>'''


def gen_studio_log(theme: dict, weeks: list[dict], current_streak: int, best_streak: int, this_year: int) -> str:
    header = render_pixel_text("> ACTIVITY", 36, 30, 3.0, theme["accent"], gap=3.0)

    # Last 26 weeks
    recent_weeks = weeks[-26:]
    cell = 15
    gap = 4
    start_x = 36
    start_y = 76
    cells = []
    for wi, week in enumerate(recent_weeks):
        days = week.get("contributionDays", [])
        for di, day in enumerate(days):
            cnt = int(day["contributionCount"])
            if cnt == 0:
                lvl = 0
            elif cnt <= 1:
                lvl = 1
            elif cnt <= 3:
                lvl = 2
            elif cnt <= 6:
                lvl = 3
            else:
                lvl = 4
            cx = start_x + wi * (cell + gap)
            cy = start_y + di * (cell + gap)
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="{cell}" height="{cell}" rx="2.5" fill="{theme["heatmap"][lvl]}"/>'
            )

    cur_label = "day" if current_streak == 1 else "days"
    best_label = "day" if best_streak == 1 else "days"
    sx = 578

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="264" viewBox="0 0 880 264">
  <rect x="0.5" y="0.5" width="879" height="263" rx="14" fill="{theme["card_bg"]}" stroke="{theme["card_border"]}"/>

  <!-- > ACTIVITY pixel header -->
  <g shape-rendering="crispEdges">
    {header}
  </g>

  <!-- 26-week contribution heatmap -->
  <g shape-rendering="crispEdges">
    {"".join(cells)}
  </g>

  <!-- Stacked summary stats -->
  <text x="{sx}" y="96" fill="{theme["muted"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" letter-spacing="0.8">CURRENT STREAK</text>
  <text x="{sx}" y="122" fill="{theme["text"]}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="22" font-weight="800">{current_streak} {cur_label}</text>

  <text x="{sx}" y="156" fill="{theme["muted"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" letter-spacing="0.8">BEST STREAK</text>
  <text x="{sx}" y="182" fill="{theme["text"]}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="22" font-weight="800">{best_streak} {best_label}</text>

  <text x="{sx}" y="216" fill="{theme["muted"]}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11.5" letter-spacing="0.8">THIS YEAR</text>
  <text x="{sx}" y="242" fill="{theme["text"]}" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="22" font-weight="800">{this_year:,}</text>
</svg>'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    viewer = load_stats()

    weeks = viewer["contributionsCollection"]["contributionCalendar"]["weeks"]
    this_year = int(viewer["contributionsCollection"]["contributionCalendar"]["totalContributions"])
    commits_count = int(viewer["contributionsCollection"]["totalCommitContributions"])
    prs_count = int(viewer["pullRequests"]["totalCount"])
    stars_by_name = {r["name"]: int(r["stargazerCount"]) for r in viewer["repositories"]["nodes"]}
    total_stars = sum(stars_by_name.values())
    current_streak, best_streak = compute_streaks(weeks)
    recent_commits = get_recent_commits(viewer)

    # Pixelated avatar centered in the 140x140 border box (4px padding on each side -> 132x132)
    avatar_rects = pixelate_avatar_rects(viewer["avatarUrl"], 710, 49, total_size=132.0, grid_n=24)

    projects = [
        {
            "slug": "sonora",
            "name": "sonora",
            "desc": ["Open-source Apple Music desktop client", "for Windows 11."],
            "stars": stars_by_name.get("sonora", 0),
            "code": "TS",
            "lang": "TypeScript",
        },
        {
            "slug": "mc-sniper",
            "name": "mc-sniper",
            "desc": ["High-speed Minecraft Java Edition", "username availability tool."],
            "stars": stars_by_name.get("mc-sniper", 0),
            "code": "MC",
            "lang": "Minecraft",
        },
        {
            "slug": "focus-timer",
            "name": "focus-timer",
            "desc": ["Terminal-style Pomodoro timer & study", "companion for iPhone (paused)."],
            "stars": stars_by_name.get("focus-timer", 0),
            "code": "SW",
            "lang": "SwiftUI",
        },
        {
            "slug": "notanlee-site",
            "name": "notanlee.github.io",
            "desc": ["Personal & $ Focus web showcase", "hosted on GitHub Pages."],
            "stars": stars_by_name.get("notanlee.github.io", 0),
            "code": "WB",
            "lang": "HTML / JS",
        },
    ]

    for mode, theme in THEMES.items():
        (OUT_DIR / f"pixel-room-{mode}.svg").write_text(gen_pixel_room(theme, recent_commits), encoding="utf-8")
        (OUT_DIR / f"studio-about-{mode}.svg").write_text(gen_studio_about(theme, viewer, avatar_rects), encoding="utf-8")
        (OUT_DIR / f"pixel-hud-{mode}.svg").write_text(
            gen_pixel_hud(theme, commits_count, prs_count, total_stars, best_streak), encoding="utf-8"
        )
        (OUT_DIR / f"pixel-header-projects-{mode}.svg").write_text(gen_pixel_header(theme, "PROJECTS"), encoding="utf-8")
        (OUT_DIR / f"pixel-header-memes-{mode}.svg").write_text(gen_pixel_header(theme, "MEMES"), encoding="utf-8")
        for proj in projects:
            (OUT_DIR / f"pixel-card-{proj['slug']}-{mode}.svg").write_text(
                gen_project_card(theme, proj["slug"], proj["name"], proj["desc"], proj["stars"], proj["code"], proj["lang"]),
                encoding="utf-8",
            )
        (OUT_DIR / f"studio-log-{mode}.svg").write_text(
            gen_studio_log(theme, weeks, current_streak, best_streak, this_year), encoding="utf-8"
        )

    print(
        f"Generated Pixel Studio SVGs in {OUT_DIR} | "
        f"commits={commits_count}, prs={prs_count}, stars={total_stars}, "
        f"cur_streak={current_streak}, best_streak={best_streak}, year={this_year}"
    )


if __name__ == "__main__":
    main()
