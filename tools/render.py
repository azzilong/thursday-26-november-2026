#!/usr/bin/env python3
"""Render the Thursday 26 November 2026 front page to entry.png.

A dense newspaper front page: masthead, stat strip, region bar, 3 lead
stories, 10 pictured stories, a pinned world map, 22 more one-line
stories, a DATE CHECK box and a source footer. 35 stories, 9 regions.

Deterministic: no network, no clock, no randomness, no timestamps in the
output. Two runs of this script write byte-identical PNG files.
Only the Python standard library and Pillow are used; fonts come from the
system font directories with a fixed fallback order.
"""

import hashlib
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
MARGIN = 36
CW = W - 2 * MARGIN  # 952 content width

PAPER = (248, 242, 226)
INK = (28, 43, 69)
RED = (169, 50, 38)
TEAL = (46, 111, 106)
OCHRE = (185, 138, 47)
SLATE = (90, 107, 122)
PLUM = (122, 74, 107)
GRAY = (107, 107, 96)
GREEN = (74, 124, 89)
BROWN = (146, 98, 66)
LIGHT = (239, 230, 207)
RULE = (216, 207, 184)
NAVYBG = (28, 43, 69)
LAND = (217, 203, 166)
EUROPE_FILL = (230, 216, 180)
SKY = (220, 233, 242)
DUSK = (242, 214, 170)

FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/truetype/noto",
]
FONT_FILES = {
    "serif": ["DejaVuSerif.ttf", "LiberationSerif-Regular.ttf", "NotoSerif-Regular.ttf"],
    "serif_b": ["DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf", "NotoSerif-Bold.ttf"],
    "serif_i": ["DejaVuSerif-Italic.ttf", "LiberationSerif-Italic.ttf", "NotoSerif-Italic.ttf"],
    "sans": ["DejaVuSans.ttf", "LiberationSans-Regular.ttf", "NotoSans-Regular.ttf"],
    "sans_b": ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "NotoSans-Bold.ttf"],
}
_FONT_CACHE = {}


def font(kind, size):
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for name in FONT_FILES[kind]:
        for d in FONT_DIRS:
            path = os.path.join(d, name)
            if os.path.exists(path):
                f = ImageFont.truetype(path, size)
                _FONT_CACHE[key] = f
                return f
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


WARNINGS = []


def warn(msg):
    WARNINGS.append(msg)
    print("WARN:", msg, file=sys.stderr)


def tw(text, f):
    return f.getlength(text)


def draw_centered(d, cx, y, text, f, fill):
    d.text((cx, y), text, font=f, fill=fill, anchor="ma")


def tracked_width(text, f, tracking):
    w = 0
    for ch in text:
        w += f.getlength(ch) + tracking
    return w - tracking if text else 0


def draw_tracked(d, x, y, text, f, fill, tracking=2):
    cx = x
    for ch in text:
        d.text((cx, y), ch, font=f, fill=fill, anchor="la")
        cx += f.getlength(ch) + tracking
    return cx - tracking


def draw_tracked_centered(d, cx, y, text, f, fill, tracking=2):
    w = tracked_width(text, f, tracking)
    draw_tracked(d, cx - w / 2, y, text, f, fill, tracking)
    return w


def fit_font(text, kind, max_size, max_w, min_size=8):
    size = max_size
    while size > min_size:
        f = font(kind, size)
        if tw(text, f) <= max_w:
            return f, size
        size -= 1
    return font(kind, min_size), min_size


def check_fit(text, f, max_w, where):
    w = tw(text, f)
    if w > max_w:
        warn("%s overflows by %.0fpx: %r" % (where, w - max_w, text))
    return w


BADGE_FILL = {
    "CONFIRMED": TEAL,
    "OFFICIAL": INK,
    "REPORTED": OCHRE,
    "CLAIM": RED,
}


def draw_badge(d, x_right, y, label):
    f = font("sans_b", 8)
    w = tw(label, f) + 10
    h = 13
    d.rounded_rectangle([x_right - w, y, x_right, y + h], radius=3, fill=BADGE_FILL[label])
    d.text((x_right - w / 2, y + 2.5), label, font=f, fill=(255, 255, 255), anchor="ma")
    return w


def data_pill(d, x_right, y, label):
    f = font("sans_b", 9)
    w = tw(label, f) + 12
    h = 16
    d.rounded_rectangle([x_right - w, y, x_right, y + h], radius=8, fill=RED)
    d.text((x_right - w / 2, y + 3.5), label, font=f, fill=(255, 255, 255), anchor="ma")


# ---------------------------------------------------------------- data

KICKER = "35 DATED STORIES · 9 REGIONS · 14 FIELDS · EVERY ONE DATED THURSDAY 26 NOVEMBER 2026"
MASTHEAD = "Thursday 26 November 2026"
SUBHEAD = "Macy's 100th parade put off to Saturday  ·  India marks 18 years since 26/11  ·  Gukesh meets Sindarov in Game 3"

STATS = [
    ("12,021", "EBOLA CASES IN DR CONGO"),
    ("113", "DRONES FIRED AT KYIV"),
    ("19", "CIVILIANS KILLED IN SUDAN"),
    ("490,334", "RUSSIAN WAR DEAD, LEAKED FILES"),
    ("$91.46", "BRENT CRUDE, PER BARREL"),
    ("36%", "GARMENT PAY RISE, BANGLADESH"),
]

REGIONS = [
    ("EUROPE", 11, INK),
    ("MIDDLE EAST", 3, RED),
    ("AFRICA", 5, OCHRE),
    ("EAST ASIA", 2, TEAL),
    ("S. & SE ASIA", 6, GREEN),
    ("N. AMERICA", 5, SLATE),
    ("LATIN AMERICA", 1, BROWN),
    ("OCEANIA", 1, PLUM),
    ("WORLD & SPACE", 1, GRAY),
]

LEGEND = "HOW WE CHECKED — CONFIRMED 2+ outlets · OFFICIAL on the record · REPORTED one outlet · CLAIM one side's account · Briefs marked C / O / R / CL"

# leads: (num, place, kicker, headline lines, deck lines, source, badge, pill)
LEADS = [
    (1, "NEW YORK", "THANKSGIVING",
     ["Macy's 100th parade", "put off to Saturday"],
     ["Nor'easter brings 60 mph gusts; balloons",
      "grounded as the show moves to Saturday."],
     "REUTERS · WSJ", "CONFIRMED", "POSTPONED TO SATURDAY"),
    (2, "MUMBAI", "ANNIVERSARY",
     ["India marks 18 years", "since the 26/11 attacks"],
     ["Constitution Day too: 77 years since the",
      "charter's adoption; 166 victims remembered."],
     "IANS · PTI", "CONFIRMED", "18 YEARS · 166 DEAD"),
    (3, "GENEVA", "CHESS",
     ["Gukesh meets Sindarov", "in Game 3 of title match"],
     ["Level at 1–1 after two draws; Sindarov has",
      "White at 14:00 UTC before a rest day."],
     "CHESS.COM · FIDE", "CONFIRMED", "GAME 3 · 14:00 UTC"),
]

# one "WHY IT MATTERS" line under each lead (Gap 4)
LEAD_WHY = [
    "The 100th parade is a national TV ritual.",
    "26/11 still shapes India's security politics.",
    "The youngest champion defends his crown.",
]

# mids: (num, place, headline, deck, source, badge)
MIDS = [
    (4, "KYIV", "Russia fires 113 drones at Kyiv overnight",
     "Ballistic missiles wound 7; air defences down 87 drones.",
     "REUTERS · AP", "CONFIRMED"),
    (5, "SEOUL", "South Korea lifts rate to 3.25%",
     "Bank of Korea's third hike since July; growth outlook up.",
     "REUTERS · WSJ", "CONFIRMED"),
    (6, "ITURI, DR CONGO", "Ebola cases pass 12,000 in DR Congo",
     "5,904 dead in Ituri; second-largest outbreak ever.",
     "REUTERS · AP", "CONFIRMED"),
    (7, "DAMAZIN, SUDAN", "RSF drones kill 19 civilians in Blue Nile",
     "Strikes hit three Damazin neighbourhoods; five hurt at Roseires dam.",
     "REUTERS", "REPORTED"),
    (8, "MOSCOW", "Leaked Russian records put war dead near 490,000",
     "BBC Russian counts 490,334 deaths in leaked Rosstat files.",
     "BBC", "REPORTED"),
    (9, "GAZA CITY", "Israeli strike kills Hamas security chief in Gaza",
     "Mohammad Majid Abu al-Ouf, his wife and two daughters die in Shati.",
     "AP", "CONFIRMED"),
    (10, "RAS TANURA", "Houthis claim strike on Ras Tanura refinery",
     "Brent jumps to $91.46 as Gulf tensions rattle oil; Iran cites mines.",
     "REUTERS", "CLAIM"),
    (11, "NEW YORK", "AI rout sinks Wall Street; Nasdaq falls 4%",
     "S&P 500 drops 2.2% as tariff fears join the AI sell-off.",
     "AP", "CONFIRMED"),
    (12, "DHAKA", "Bangladesh raises garment wages 36%",
     "Entry-level pay rises for millions of factory workers.",
     "REUTERS", "REPORTED"),
    (13, "PYONGYANG", "North Korea expels Swiss envoy, shuts office",
     "Pyongyang gives the Swiss envoy 48 hours to leave; office shut.",
     "AP · REUTERS", "CONFIRMED"),
]

# mid banner chips: (num -> chip text inside the small illustration)
MID_CHIPS = {
    4: "113 DRONES", 5: "3.25%", 6: "12,021", 7: "19 KILLED",
    8: "490,334 DEAD", 9: "4 DEAD", 10: "$91.46", 11: "NASDAQ −4%",
    12: "36% RISE", 13: "48 HOURS",
}

# briefs: (num, headline, source, verification letter C/O/R/CL)
BRIEFS = [
    (14, "EU summit ends early with no budget deal", "AP", "C"),
    (15, "Two Libyan officers die after Ukrainian drone hit", "AP", "C"),
    (16, "Colombia marks 10 years since peace accord", "UN", "O"),
    (17, "Asteroid images show crater from defence test", "BBC", "R"),
    (18, "Ukraine hits Savasleyka air base; five jets damaged", "REUTERS", "R"),
    (19, "Russian strikes cut power in five Ukrainian regions", "REUTERS", "R"),
    (20, "Ukraine drones hit Syzran plants; one killed in Samara", "REUTERS", "R"),
    (21, "Poland urges NATO to weigh downing Russian missiles", "BLOOMBERG", "R"),
    (22, "Zelenskyy to appeal to US Congress if peace bid fails", "BLOOMBERG", "R"),
    (23, "Russian refining at 20-year low after hits on 18 plants", "REUTERS", "R"),
    (24, "Melania reunites nine more Ukrainian and Russian children", "AP", "R"),
    (25, "Judges urge dropping Netanyahu bribery case", "CNN", "C"),
    (26, "Ramaphosa wins court bid; impeachment report set aside", "REUTERS", "C"),
    (27, "India gives Nepal ₹15,000 crore after Modi–Shah talks", "PTI", "R"),
    (28, "Hasina seeks return to Bangladesh on 16 December", "REUTERS", "R"),
    (29, "ECOWAS approves regional force roadmap for 2027", "REUTERS", "R"),
    (30, "Malaysia sues Google for $146m over YouTube posts", "REUTERS", "R"),
    (31, "Indonesia gold mine flood kills nine", "AP", "R"),
    (32, "Australia and Solomons sign landmark security pact", "REUTERS", "R"),
    (33, "US consumer confidence hits near two-year high", "REUTERS", "R"),
    (34, "US economy grew 4.3% in Q3 — second estimate", "BEA", "C"),
    (35, "Abrego Garcia leaves US voluntarily for Spain", "AP", "R"),
]

# timeline strip: (UTC time, event) — the news day behind Thursday's
# editions, with the three stale 25 Nov pegs re-pegged to 26 Nov times
# (see SOURCES.md for the wire timestamp of each peg)
TIMELINE_ROW1 = "01:17 BOK lifts rate to 3.25%  ·  08:26 Kyiv downs 87 of 113 drones  ·  11:00 EU summit opens in Brussels  ·  13:05 Brent $92.41"
TIMELINE_ROW2 = "13:30 US GDP revised up to 4.3%  ·  14:00 Gukesh–Sindarov Game 3 begins  ·  21:00 Wall Street closes, Nasdaq −4%"

DATE_TITLE = "DATE CHECK — WIRES READ UP TO 12:00 UTC, FRI 27 NOV 2026"
DATE_LINES = [
    "Left out — another day's news: COP31 collapse (22 Nov) · Nvidia / Huang scrutiny (24 Nov) · House 259 seats (24 Nov) · Huawei verdict (24 Nov) · Chen Jining probe (24 Nov)",
    "Left out — 25 Nov news, not pictured here: Cairo tanker fire (25 Nov) · US tariff plan (25 Nov) · Shenzhou-24 docking (25 Nov)",
    "Not yet: OPEC+ meets Sun 29 Nov. Also not 26 Nov: Venezuela $237.5bn debt (24 Nov) · Petrobras $122bn plan (23 Nov) · Hormuz claim (24 Nov) · BepiColombo orbit (21 Nov)",
]
FOOTER = "Every story here happened, or was first reported, on Thursday 26 November 2026.   Sources named beside each story · Original drawings."

# map pins: (num, lon, lat, dx, dy) — dx/dy nudge the drawn pin off the true point
# (Seoul #5 and Pyongyang #13 are 1.5 deg apart, so both are nudged apart)
PINS = [
    (1, -74.0, 40.7, 0, 0),
    (2, 72.8, 19.1, 0, 0),
    (3, 6.1, 46.2, 0, 0),
    (4, 30.5, 50.4, 0, 0),
    (5, 127.0, 37.6, -16, 10),
    (6, 29.5, 1.5, 0, 0),
    (7, 34.0, 11.8, 0, 0),
    (8, 37.6, 55.7, 0, 0),
    (9, 34.5, 31.5, 0, 0),
    (10, 50.0, 26.6, 0, 0),
    (11, -74.0, 40.7, 14, 10),
    (12, 90.4, 23.8, 0, 0),
    (13, 125.7, 39.0, 12, -10),
]

# pin colour = story region (same palette as the region bar)
PIN_COLORS = {
    1: SLATE, 2: GREEN, 3: INK, 4: INK, 5: TEAL, 6: OCHRE, 7: OCHRE,
    8: INK, 9: RED, 10: RED, 11: SLATE, 12: GREEN, 13: TEAL,
}

# brief dots: (brief num, lon, lat, region colour) — plotted for the briefs
# that name a place; skipped where the place is already pinned (#28 Dhaka),
# is spaceless (#17 asteroid), national (#23 refining), placeless (#24), or
# unlocated (#31 mine)
BRIEF_DOTS = [
    (14, 4.4, 50.8, INK), (15, 20.1, 32.1, OCHRE), (16, -74.1, 4.7, BROWN),
    (18, 43.3, 55.6, INK), (19, 36.2, 50.0, INK), (20, 48.5, 53.2, INK),
    (21, 21.0, 52.2, INK), (22, -77.0, 39.0, SLATE), (25, 35.2, 31.8, RED),
    (26, 28.2, -25.7, OCHRE), (27, 85.3, 27.7, GREEN), (29, 7.5, 9.1, OCHRE),
    (30, 101.7, 3.1, GREEN), (32, 160.1, -9.6, PLUM), (33, -77.0, 38.9, SLATE),
    (34, -77.0, 37.3, SLATE), (35, -3.7, 40.4, INK),
]

# rough continent outlines in (lon, lat), equirectangular
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 60), (-55, 47),
     (-70, 42), (-75, 35), (-80, 26), (-85, 20), (-90, 15), (-95, 18), (-105, 22),
     (-115, 30), (-125, 40), (-125, 49), (-140, 60), (-155, 58), (-165, 60)],
    # South America
    [(-80, 10), (-70, 12), (-60, 8), (-50, 0), (-35, -8), (-40, -20), (-50, -30),
     (-60, -38), (-70, -50), (-73, -40), (-70, -20), (-80, -5), (-80, 5)],
    # Africa (NE corner trimmed so a Red Sea gap separates it from Arabia)
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31), (33, 27), (39, 18),
     (44, 12), (51, 10), (40, -5), (35, -18), (30, -30), (20, -35), (12, -18),
     (8, -2), (9, 4), (0, 5), (-8, 5), (-15, 11)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57), (10, 59), (18, 56),
     (21, 55), (24, 58), (28, 60), (30, 62), (30, 70), (20, 70), (15, 68), (10, 62),
     (5, 60), (0, 55), (-5, 50), (-10, 48), (-10, 43)],
    # Asia
    [(30, 70), (40, 68), (55, 68), (70, 72), (90, 75), (110, 76), (130, 72),
     (150, 70), (170, 66), (178, 65), (170, 60), (160, 55), (150, 45), (140, 40),
     (130, 35), (127, 35), (122, 30), (120, 25), (110, 20), (105, 10), (100, 8),
     (95, 15), (90, 22), (85, 20), (80, 8), (75, 12), (70, 20), (65, 25), (60, 25),
     (55, 26), (52, 28), (50, 30), (44, 32), (38, 36), (30, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (124, -33), (130, -32), (137, -35),
     (140, -38), (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
     (146, -19), (142, -15), (142, -11), (136, -12), (132, -11), (126, -14),
     (122, -17), (118, -20)],
    # New Zealand
    [(167, -45), (168, -43), (174, -41), (176, -38), (175, -37), (172, -41),
     (167, -44)],
]


# ---------------------------------------------------------------- art

def flame(d, x, y, s, c1, c2):
    d.polygon([(x, y), (x + 0.35 * s, y - 0.7 * s), (x + 0.55 * s, y - 0.3 * s),
               (x + 0.8 * s, y - 0.9 * s), (x + s, y), (x + 0.7 * s, y + 0.15 * s),
               (x + 0.3 * s, y + 0.15 * s)], fill=c1)
    d.polygon([(x + 0.3 * s, y), (x + 0.45 * s, y - 0.4 * s), (x + 0.6 * s, y - 0.15 * s),
               (x + 0.7 * s, y), (x + 0.5 * s, y + 0.1 * s)], fill=c2)


def art_tariffs(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SKY)
    d.rectangle([x, y + h - 16, x + w, y + h], fill=(70, 110, 140))
    d.rectangle([x, y + h - 16, x + w, y + h - 13], fill=(120, 165, 195))
    # container ship (kept strictly inside the panel: hull bottom at y+h-4,
    # tallest stack top at y+h-60, so nothing pokes above the panel)
    hx, hy = x + 28, y + h - 16
    d.polygon([(hx, hy), (hx + 200, hy), (hx + 214, hy + 12), (hx + 6, hy + 12)], fill=INK)
    d.rectangle([hx + 14, hy - 24, hx + 62, hy - 2], fill=RED)
    d.rectangle([hx + 66, hy - 24, hx + 114, hy - 2], fill=TEAL)
    d.rectangle([hx + 118, hy - 24, hx + 166, hy - 2], fill=OCHRE)
    d.rectangle([hx + 38, hy - 44, hx + 86, hy - 26], fill=SLATE)
    d.rectangle([hx + 90, hy - 44, hx + 138, hy - 26], fill=RED)
    d.rectangle([hx + 170, hy - 30, hx + 186, hy - 2], fill=(255, 255, 255))
    d.polygon([(hx + 170, hy - 30), (hx + 178, hy - 42), (hx + 186, hy - 30)], fill=(255, 255, 255))
    # crane
    d.line([(x + 250, y + 6), (x + 250, y + h - 16)], fill=INK, width=3)
    d.line([(x + 250, y + 6), (x + 292, y + 6)], fill=INK, width=3)
    d.line([(x + 292, y + 6), (x + 292, y + 26)], fill=INK, width=2)
    d.rectangle([x + 284, y + 26, x + 300, y + 38], fill=OCHRE)
    # sun
    d.ellipse([x + w - 52, y + 6, x + w - 28, y + 30], fill=(245, 200, 90))


def art_shenzhou(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=NAVYBG)
    for sx, sy, r in [(14, 10, 1), (52, 22, 2), (96, 8, 1), (150, 16, 1), (205, 10, 2),
                      (248, 24, 1), (288, 12, 1), (30, 40, 1), (180, 34, 1), (228, 44, 2),
                      (120, 46, 1), (270, 52, 1)]:
        d.ellipse([x + sx - r, y + sy - r, x + sx + r, y + sy + r], fill=(255, 255, 255))
    # Earth arc at the bottom (kept strictly inside the panel)
    d.ellipse([x, y + h - 16, x + 170, y + h], fill=(70, 110, 180))
    d.ellipse([x, y + h - 10, x + 30, y + h], fill=(90, 160, 110))
    # station: two gold modules + panels
    d.rectangle([x + 196, y + 22, x + 236, y + 32], fill=(220, 180, 90))
    d.rectangle([x + 240, y + 24, x + 268, y + 30], fill=(200, 160, 70))
    d.rectangle([x + 176, y + 24, x + 194, y + 30], fill=(60, 90, 160))
    d.rectangle([x + 270, y + 24, x + 292, y + 30], fill=(60, 90, 160))
    d.ellipse([x + 210, y + 18, x + 224, y + 36], fill=(240, 205, 120))
    # rocket
    rx = x + 118
    d.polygon([(rx - 7, y + 58), (rx + 7, y + 58), (rx + 7, y + 22), (rx, y + 8), (rx - 7, y + 22)],
              fill=(245, 245, 240))
    d.polygon([(rx - 7, y + 22), (rx, y + 8), (rx - 7, y + 14)], fill=RED)
    d.polygon([(rx + 7, y + 22), (rx, y + 8), (rx + 7, y + 14)], fill=RED)
    d.rectangle([rx - 12, y + 50, rx - 7, y + 60], fill=RED)
    d.rectangle([rx + 7, y + 50, rx + 12, y + 60], fill=RED)
    flame(d, rx - 5, y + 58, 10, (240, 140, 40), (250, 210, 80))
    d.ellipse([rx - 2, y + 30, rx + 2, y + 34], fill=(60, 90, 160))


def art_cairo(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=DUSK)
    d.ellipse([x + w - 56, y + 8, x + w - 30, y + 34], fill=(245, 190, 90))
    # smoke
    for sx, sy, r in [(96, 18, 9), (112, 12, 11), (130, 18, 8), (150, 10, 10), (168, 16, 7)]:
        d.ellipse([x + sx - r, y + sy - r, x + sx + r, y + sy + r], fill=(120, 115, 105))
    # road
    d.rectangle([x, y + h - 22, x + w, y + h], fill=(60, 60, 66))
    for lx in range(8, w - 8, 26):
        d.rectangle([x + lx, y + h - 12, x + lx + 12, y + h - 9], fill=(240, 230, 200))
    # tanker
    tx, ty = x + 60, y + h - 40
    d.rounded_rectangle([tx, ty, tx + 92, ty + 18], radius=9, fill=(200, 200, 195))
    d.rectangle([tx + 96, ty + 2, tx + 122, ty + 18], fill=(180, 60, 40))
    d.ellipse([tx + 14, ty + 14, tx + 26, ty + 26], fill=(30, 30, 34))
    d.ellipse([tx + 66, ty + 14, tx + 78, ty + 26], fill=(30, 30, 34))
    d.ellipse([tx + 106, ty + 14, tx + 118, ty + 26], fill=(30, 30, 34))
    # flames over the tanker (kept inside the panel: tallest tip at panel top)
    flame(d, tx + 8, ty, 16, (230, 90, 30), (250, 190, 60))
    flame(d, tx + 44, ty - 2, 20, (230, 90, 30), (250, 190, 60))
    flame(d, tx + 78, ty, 14, (230, 90, 30), (250, 190, 60))
    # cars ahead
    for cx in (x + 200, x + 238, x + 272):
        d.rectangle([cx, y + h - 34, cx + 26, y + h - 22], fill=INK)
        d.rectangle([cx + 4, y + h - 40, cx + 20, y + h - 34], fill=INK)


def mid_art(d, x, y, w, h, num):
    d.rectangle([x, y, x + w, y + h], fill=LIGHT)
    d.rectangle([x, y, x + w, y + h], outline=RULE, width=1)
    if num == 4:  # Kyiv night: drones + explosion over rooftops
        d.rectangle([x, y, x + w, y + h], fill=NAVYBG)
        d.ellipse([x + 8, y + 4, x + 10, y + 6], fill=(255, 255, 255))
        d.ellipse([x + 50, y + 6, x + 52, y + 8], fill=(255, 255, 255))
        for dx0, dy0 in [(12, 10), (30, 6)]:
            d.rectangle([x + dx0, y + dy0, x + dx0 + 10, y + dy0 + 4], fill=(200, 200, 200))
            d.line([(x + dx0 - 3, y + dy0 + 2), (x + dx0 + 13, y + dy0 + 2)], fill=(200, 200, 200), width=1)
        d.polygon([(x + 44, y + 12), (x + 47, y + 18), (x + 52, y + 14), (x + 50, y + 20),
                   (x + 54, y + 24), (x + 47, y + 24), (x + 44, y + 28), (x + 41, y + 22),
                   (x + 36, y + 24), (x + 40, y + 18), (x + 36, y + 15), (x + 42, y + 16)],
                  fill=(250, 190, 60))
        d.rectangle([x + 4, y + 26, x + 20, y + h - 6], fill=(12, 18, 34))
        d.rectangle([x + 24, y + 30, x + 40, y + h - 6], fill=(12, 18, 34))
    elif num == 5:  # Seoul bank + rising rate arrow
        d.rectangle([x, y, x + w, y + h], fill=LIGHT)
        d.polygon([(x + 8, y + 12), (x + 29, y + 4), (x + 50, y + 12)], fill=SLATE)
        for cx0 in (12, 24, 36):
            d.rectangle([x + cx0, y + 13, x + cx0 + 6, y + 26], fill=SLATE)
        d.rectangle([x + 8, y + 26, x + 50, y + 30], fill=SLATE)
        d.line([(x + 8, y + 24), (x + 22, y + 18), (x + 34, y + 14), (x + 48, y + 6)],
               fill=RED, width=3)
        d.polygon([(x + 48, y + 6), (x + 40, y + 5), (x + 46, y + 12)], fill=RED)
    elif num == 6:  # Ebola tent + red cross + virus
        d.rectangle([x, y, x + w, y + h], fill=(238, 232, 214))
        d.polygon([(x + 6, y + 26), (x + 20, y + 10), (x + 34, y + 26)], fill=(245, 245, 240))
        d.rectangle([x + 8, y + 26, x + 32, y + h - 6], fill=(245, 245, 240))
        d.rectangle([x + 17, y + 16, x + 23, y + 26], fill=RED)
        d.rectangle([x + 14, y + 19, x + 26, y + 23], fill=RED)
        for vx, vy in [(44, 10), (50, 22)]:
            d.ellipse([x + vx - 4, y + vy - 4, x + vx + 4, y + vy + 4], fill=(150, 60, 60))
            for ang in (0, 60, 120):
                ex, ey = vx + 7 * math.cos(math.radians(ang)), vy + 7 * math.sin(math.radians(ang))
                d.line([(x + vx, y + vy), (x + ex, y + ey)], fill=(150, 60, 60), width=1)
    if num == 7:  # Sudan drone + building
        d.rectangle([x + 8, y + 20, x + 30, y + h - 6], fill=SLATE)
        d.rectangle([x + 32, y + 26, x + 50, y + h - 6], fill=GRAY)
        d.rectangle([x + 22, y + 6, x + 34, y + 12], fill=INK)
        d.line([(x + 22, y + 9), (x + 12, y + 4)], fill=INK, width=2)
        d.line([(x + 34, y + 9), (x + 44, y + 4)], fill=INK, width=2)
        d.line([(x + 22, y + 9), (x + 12, y + 14)], fill=INK, width=2)
        d.line([(x + 34, y + 9), (x + 44, y + 14)], fill=INK, width=2)
    elif num == 8:  # bar chart of deaths
        d.line([(x + 8, y + h - 8), (x + w - 8, y + h - 8)], fill=INK, width=2)
        d.rectangle([x + 10, y + 20, x + 20, y + h - 8], fill=SLATE)
        d.rectangle([x + 24, y + 14, x + 34, y + h - 8], fill=SLATE)
        d.rectangle([x + 38, y + 6, x + 48, y + h - 8], fill=RED)
    elif num == 13:  # closed gate
        d.rectangle([x + 10, y + 8, x + w - 10, y + h - 6], fill=(200, 210, 220))
        for bx in range(14, w - 12, 8):
            d.line([(x + bx, y + 8), (x + bx, y + h - 6)], fill=INK, width=2)
        d.rectangle([x + 18, y + 16, x + 40, y + 26], fill=RED)
    elif num == 9:  # building + smoke
        d.rectangle([x + 10, y + 22, x + 34, y + h - 6], fill=SLATE)
        d.rectangle([x + 36, y + 26, x + 50, y + h - 6], fill=GRAY)
        for sx, sy, r in [(22, 14, 5), (30, 9, 6), (40, 12, 4)]:
            d.ellipse([x + sx - r, y + sy - r, x + sx + r, y + sy + r], fill=(120, 115, 105))
    elif num == 10:  # refinery
        d.rectangle([x + 8, y + 24, x + 20, y + h - 6], fill=SLATE)
        d.rectangle([x + 24, y + 16, x + 36, y + h - 6], fill=SLATE)
        d.rectangle([x + 40, y + 26, x + 50, y + h - 6], fill=GRAY)
        d.rectangle([x + 12, y + 12, x + 16, y + 24], fill=INK)
        flame(d, x + 10, y + 12, 8, (230, 90, 30), (250, 190, 60))
        d.ellipse([x + 42, y + 6, x + 54, y + 18], fill=(245, 200, 90))
    elif num == 11:  # falling chart
        d.line([(x + 8, y + h - 8), (x + w - 8, y + h - 8)], fill=INK, width=2)
        d.line([(x + 8, y + 8), (x + 8, y + h - 8)], fill=INK, width=2)
        d.line([(x + 12, y + 8), (x + 24, y + 14), (x + 34, y + 12), (x + 46, y + 24)],
               fill=RED, width=3)
        d.polygon([(x + 46, y + 24), (x + 40, y + 22), (x + 44, y + 30)], fill=RED)
    elif num == 12:  # factory
        d.rectangle([x + 8, y + 22, x + 50, y + h - 6], fill=TEAL)
        d.polygon([(x + 8, y + 22), (x + 16, y + 14), (x + 24, y + 22), (x + 32, y + 14),
                   (x + 40, y + 22), (x + 50, y + 22)], fill=TEAL)
        d.rectangle([x + 44, y + 8, x + 48, y + 22], fill=INK)
        for wx in (14, 26, 38):
            d.rectangle([x + wx, y + 26, x + wx + 6, y + 30], fill=(255, 255, 255))


def art_parade(d, x, y, w, h):
    # night scene: navy sky, stars, rain, lit skyline, big balloon, gold "100"
    # (the red pill banner covers the bottom 18px of the panel)
    d.rectangle([x, y, x + w, y + h], fill=(18, 28, 52))
    for sx, sy, r in [(20, 12, 1), (90, 8, 1), (150, 14, 2), (250, 10, 1), (290, 20, 1),
                      (60, 26, 1), (180, 6, 1), (120, 22, 1), (275, 34, 1)]:
        d.ellipse([x + sx - r, y + sy - r, x + sx + r, y + sy + r], fill=(255, 255, 255))
    d.ellipse([x + 14, y + 8, x + 34, y + 28], fill=(235, 230, 205))
    for cx, cy, r in [(70, 10, 12), (100, 8, 14), (240, 12, 13), (268, 15, 11)]:
        d.ellipse([x + cx - r, y + cy - r, x + cx + r, y + cy + r], fill=(52, 60, 82))
    # skyline rising from the banner top
    base = y + h - 18
    for i, (bx, bw, bh) in enumerate([(0, 34, 40), (36, 26, 58), (64, 30, 34),
                                      (96, 24, 48), (122, 32, 62), (156, 26, 38),
                                      (184, 30, 52), (216, 26, 36), (244, 30, 58),
                                      (276, 34, 44)]):
        d.rectangle([x + bx, base - bh, x + bx + bw, base], fill=(10, 16, 32))
        for wy in (8, 20, 32):
            if wy + 4 < bh:
                wx = bx + 5 + (i % 2) * 8
                if wx + 4 < bx + bw:
                    d.rectangle([x + wx, base - bh + wy, x + wx + 4, base - bh + wy + 5],
                                fill=(245, 200, 90))
    # rain streaks
    for rx in range(10, w - 8, 18):
        d.line([(x + rx, y + 30), (x + rx - 4, y + 42)], fill=(150, 180, 210), width=2)
        d.line([(x + rx + 9, y + 52), (x + rx + 5, y + 62)], fill=(150, 180, 210), width=1)
    # big balloon (cream, red stripes) with basket
    bcx, bcy = x + 218, y + 42
    d.ellipse([bcx - 42, bcy - 30, bcx + 42, bcy + 30], fill=(245, 240, 225))
    for ox in (-20, 0, 20):
        d.line([(bcx + ox, bcy - 28), (bcx + ox, bcy + 28)], fill=RED, width=3)
    d.line([(bcx - 24, bcy + 26), (bcx - 10, bcy + 42)], fill=(60, 60, 60), width=2)
    d.line([(bcx + 24, bcy + 26), (bcx + 10, bcy + 42)], fill=(60, 60, 60), width=2)
    d.rectangle([bcx - 11, bcy + 42, bcx + 11, bcy + 52], fill=(146, 98, 66))
    # gold "100" badge
    gcx, gcy = x + 52, y + 46
    d.ellipse([gcx - 25, gcy - 25, gcx + 25, gcy + 25], fill=(220, 180, 90),
              outline=(160, 120, 40), width=2)
    d.text((gcx, gcy), "100", font=font("serif_b", 20), fill=INK, anchor="mm")


def art_india(d, x, y, w, h):
    # tricolour bands fill the visible strip above the banner (bottom 18px);
    # big chakra wheel in the white band, memorial diyas in the green band
    vis = h - 18
    third = vis // 3
    d.rectangle([x, y, x + w, y + third], fill=(230, 130, 40))
    d.rectangle([x, y + third, x + w, y + 2 * third], fill=(245, 240, 225))
    d.rectangle([x, y + 2 * third, x + w, y + vis], fill=(40, 130, 70))
    cx, cy = x + w // 2, y + third + third // 2
    r = 16
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(30, 60, 140), width=3)
    for k in range(12):
        a = math.radians(k * 30)
        d.line([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))],
               fill=(30, 60, 140), width=1)
    d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(30, 60, 140))
    for dx0 in (-90, -30, 30, 90):
        fx = x + w // 2 + dx0
        fy = y + 2 * third + third - 12
        d.polygon([(fx - 8, fy), (fx + 8, fy), (fx + 4, fy + 6), (fx - 4, fy + 6)],
                  fill=(146, 98, 66))
        flame(d, fx - 3, fy - 2, 7, (230, 90, 30), (250, 190, 60))


def _clock(d, cx, cy, r, hour, minute):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255), outline=INK, width=2)
    for k in range(12):
        a = math.radians(k * 30)
        x1, y1 = cx + (r - 3) * math.sin(a), cy - (r - 3) * math.cos(a)
        x2, y2 = cx + (r - 6) * math.sin(a), cy - (r - 6) * math.cos(a)
        d.line([(x1, y1), (x2, y2)], fill=INK, width=1)
    ha = math.radians(((hour % 12) + minute / 60.0) / 12.0 * 360.0)
    ma = math.radians(minute / 60.0 * 360.0)
    d.line([(cx, cy), (cx + (r - 9) * math.sin(ha), cy - (r - 9) * math.cos(ha))],
           fill=INK, width=3)
    d.line([(cx, cy), (cx + (r - 5) * math.sin(ma), cy - (r - 5) * math.cos(ma))],
           fill=RED, width=2)
    d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=INK)


def art_chess(d, x, y, w, h):
    # board + two clocks reading 1:32 + "GUKESH 1–1 SINDAROV" score strip
    # (the red pill banner covers the bottom 18px of the panel)
    d.rectangle([x, y, x + w, y + h], fill=(240, 232, 210))
    s = 15
    for r in range(4):
        for c in range(8):
            if (r + c) % 2 == 0:
                d.rectangle([x + 14 + c * s, y + 6 + r * s, x + 14 + (c + 1) * s, y + 6 + (r + 1) * s],
                            fill=INK)
    # kings on the board
    kx, ky = x + 14 + 3 * s + s // 2, y + 6 + 1 * s + s // 2
    d.ellipse([kx - 6, ky - 6, kx + 6, ky + 6], fill=(255, 255, 255), outline=INK, width=1)
    d.line([(kx, ky - 9), (kx, ky - 3)], fill=INK, width=2)
    d.line([(kx - 3, ky - 6), (kx + 3, ky - 6)], fill=INK, width=2)
    kx2, ky2 = x + 14 + 5 * s + s // 2, y + 6 + 2 * s + s // 2
    d.ellipse([kx2 - 6, ky2 - 6, kx2 + 6, ky2 + 6], fill=INK)
    d.line([(kx2, ky2 - 9), (kx2, ky2 - 3)], fill=(255, 255, 255), width=2)
    d.line([(kx2 - 3, ky2 - 6), (kx2 + 3, ky2 - 6)], fill=(255, 255, 255), width=2)
    _clock(d, x + 192, y + 36, 21, 1, 32)
    _clock(d, x + 262, y + 36, 21, 1, 32)
    f_ck = font("sans_b", 10)
    d.text((x + 192, y + 60), "1:32", font=f_ck, fill=INK, anchor="ma")
    d.text((x + 262, y + 60), "1:32", font=f_ck, fill=INK, anchor="ma")
    # score strip above the banner
    d.rectangle([x + 8, y + h - 36, x + w - 8, y + h - 20], fill=INK)
    f_sc, _ = fit_font("GUKESH 1–1 SINDAROV", "sans_b", 12, w - 24, min_size=9)
    draw_centered(d, x + w / 2, y + h - 36 + 3, "GUKESH 1–1 SINDAROV", f_sc, (255, 255, 255))


LEAD_ART = {1: art_parade, 2: art_india, 3: art_chess}


# ---------------------------------------------------------------- page

def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = 0

    # top bar
    d.rectangle([0, 0, W, 5], fill=RED)

    # kicker
    f_kick = font("sans_b", 12)
    draw_tracked_centered(d, W / 2, 14, KICKER, f_kick, RED, tracking=2)

    # masthead
    f_mast, _ = fit_font(MASTHEAD, "serif_b", 46, CW)
    draw_centered(d, W / 2, 28, MASTHEAD, f_mast, INK)

    # sub-headline
    f_sub, _ = fit_font(SUBHEAD, "serif_i", 15, CW)
    check_fit(SUBHEAD, f_sub, CW, "subhead")
    draw_centered(d, W / 2, 76, SUBHEAD, f_sub, INK)

    # double rule
    d.rectangle([MARGIN, 96, W - MARGIN, 98], fill=INK)
    d.rectangle([MARGIN, 101, W - MARGIN, 102], fill=INK)

    # stat strip
    y_stats = 108
    cell_w = CW / 6
    f_num = font("serif_b", 26)
    f_cap = font("sans_b", 9)
    for i, (num, cap) in enumerate(STATS):
        cx = MARGIN + cell_w * i + cell_w / 2
        check_fit(num, f_num, cell_w - 8, "stat %r" % num)
        draw_centered(d, cx, y_stats, num, f_num, RED if i % 2 == 0 else INK)
        f_c, _ = fit_font(cap, "sans_b", 9, cell_w - 10, min_size=7)
        draw_centered(d, cx, y_stats + 32, cap, f_c, INK)
        if i:
            d.line([(MARGIN + cell_w * i, y_stats + 2), (MARGIN + cell_w * i, y_stats + 42)],
                   fill=RULE, width=1)

    # region bar
    y_reg = 154
    seg_w = CW / len(REGIONS)
    # region bar labels use a fitted size so the 9 segments stay legible;
    # the 9 counts sum to 35 and Latin America is named, not just "S. America"
    for i, (name, count, color) in enumerate(REGIONS):
        x0 = MARGIN + seg_w * i
        d.rectangle([x0, y_reg, x0 + seg_w - 2, y_reg + 24], fill=color)
        label = "%s %d" % (name, count)
        f_r, _ = fit_font(label, "sans_b", 11, seg_w - 8, min_size=7)
        draw_centered(d, x0 + (seg_w - 2) / 2, y_reg + 7, label, f_r, (255, 255, 255))

    # legend
    f_leg = font("sans", 10)
    check_fit(LEGEND, f_leg, CW, "legend")
    draw_centered(d, W / 2, 184, LEGEND, f_leg, GRAY)

    # thursday in utc strip
    y_tl = 198
    tl_h = 30
    d.rectangle([MARGIN, y_tl, W - MARGIN, y_tl + tl_h], outline=INK, width=1)
    f_tlt = font("sans_b", 10)
    f_tl = font("serif", 10)
    tl_title = "THE NEWS DAY IN UTC"
    tx = MARGIN + 8
    d.text((tx, y_tl + 3), tl_title, font=f_tlt, fill=RED, anchor="la")
    items_x = tx + tw(tl_title, f_tlt) + 14
    check_fit(TIMELINE_ROW1, f_tl, W - MARGIN - 8 - items_x, "timeline row 1")
    d.text((items_x, y_tl + 3), TIMELINE_ROW1, font=f_tl, fill=INK, anchor="la")
    check_fit(TIMELINE_ROW2, f_tl, W - MARGIN - 8 - items_x, "timeline row 2")
    d.text((items_x, y_tl + 16), TIMELINE_ROW2, font=f_tl, fill=INK, anchor="la")

    # leads
    lead_w = 310
    lead_gap = (CW - 3 * lead_w) / 2
    y_lead = 238
    art_h = 108
    for num, place, kick, head_lines, deck_lines, source, badge, pill in LEADS:
        x = MARGIN + (num - 1) * (lead_w + lead_gap)
        LEAD_ART[num](d, x, y_lead, lead_w, art_h)
        d.rectangle([x, y_lead, x + lead_w, y_lead + art_h], outline=RULE, width=1)
        # full-width big-number banner inside the illustration
        ban_h = 18
        d.rectangle([x, y_lead + art_h - ban_h, x + lead_w, y_lead + art_h], fill=RED)
        f_ban, _ = fit_font(pill, "sans_b", 14, lead_w - 12, min_size=9)
        draw_centered(d, x + lead_w / 2, y_lead + art_h - ban_h + 3, pill, f_ban, (255, 255, 255))
        # kicker
        f_lk = font("sans_b", 10)
        kick_text = "%d · %s — %s" % (num, place, kick)
        draw_tracked(d, x, y_lead + art_h + 6, kick_text, f_lk, RED, tracking=1)
        d.rectangle([x, y_lead + art_h + 20, x + lead_w, y_lead + art_h + 22], fill=RED)
        # headline
        f_hl = font("serif_b", 16)
        hy = y_lead + art_h + 28
        for j, line in enumerate(head_lines):
            check_fit(line, f_hl, lead_w, "lead %d headline" % num)
            d.text((x, hy + j * 19), line, font=f_hl, fill=INK, anchor="la")
        # deck
        f_dk = font("serif", 11)
        dy = hy + 2 * 19 + 3
        for j, line in enumerate(deck_lines):
            check_fit(line, f_dk, lead_w, "lead %d deck" % num)
            d.text((x, dy + j * 13), line, font=f_dk, fill=INK, anchor="la")
        # why it matters (Gap 4)
        wy = dy + 2 * 13 + 2
        f_wl = font("sans_b", 9)
        why_label = "WHY IT MATTERS:"
        d.text((x, wy), why_label, font=f_wl, fill=RED, anchor="la")
        f_wt = font("serif_i", 9)
        why_text = LEAD_WHY[num - 1]
        check_fit(why_text, f_wt, lead_w - tw(why_label, f_wl) - 4, "lead %d why" % num)
        d.text((x + tw(why_label, f_wl) + 4, wy), why_text, font=f_wt, fill=INK, anchor="la")
        # source + badge
        sy = wy + 13 + 3
        f_src = font("sans", 9)
        d.text((x, sy), source, font=f_src, fill=GRAY, anchor="la")
        draw_badge(d, x + lead_w, sy - 1, badge)
    y_after_leads = y_lead + art_h + 28 + 2 * 19 + 3 + 2 * 13 + 2 + 13 + 3 + 13

    # mids: 2 columns x 5 rows
    mid_w = (CW - 11) / 2
    mid_h = 40
    mid_gap_y = 2
    y_mid = y_after_leads + 4
    for idx, (num, place, head, deck, source, badge) in enumerate(MIDS):
        col = idx % 2
        row = idx // 2
        x = MARGIN + col * (mid_w + 11)
        yy = y_mid + row * (mid_h + mid_gap_y)
        mid_art(d, x, yy, 58, mid_h, num)
        # banner chip inside the small illustration
        chip = MID_CHIPS[num]
        chip_h = 11
        d.rectangle([x, yy + mid_h - chip_h, x + 58, yy + mid_h], fill=RED)
        f_chip, _ = fit_font(chip, "sans_b", 8, 56, min_size=6)
        draw_centered(d, x + 29, yy + mid_h - chip_h + 1, chip, f_chip, (255, 255, 255))
        # number circle overlapping the art corner
        cx, cy, r = x + 58, yy, 8
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
        f_n = font("sans_b", 9)
        d.text((cx, cy - 1), str(num), font=f_n, fill=(255, 255, 255), anchor="mm")
        tx = x + 66
        tw_text = mid_w - 66 - 4
        f_mh = font("serif_b", 13)
        check_fit(head, f_mh, tw_text, "mid %d headline" % num)
        d.text((tx, yy + 1), head, font=f_mh, fill=INK, anchor="la")
        f_md = font("serif", 10)
        check_fit(deck, f_md, tw_text, "mid %d deck" % num)
        d.text((tx, yy + 16), deck, font=f_md, fill=INK, anchor="la")
        f_ms = font("sans", 9)
        d.text((tx, yy + 29), "%s · %s" % (place, source), font=f_ms, fill=GRAY, anchor="la")
        draw_badge(d, x + mid_w, yy + 28, badge)
    y_after_mids = y_mid + 5 * mid_h + 4 * mid_gap_y

    # map
    y_map_title = y_after_mids + 4
    f_sec = font("sans_b", 12)
    draw_tracked(d, MARGIN, y_map_title, "WHERE IT HAPPENED — 13 PLACES + 17 BRIEF DOTS", f_sec, INK, tracking=2)
    d.rectangle([MARGIN, y_map_title + 16, W - MARGIN, y_map_title + 17], fill=INK)
    map_y0 = y_map_title + 21
    map_h = 93
    map_x0, map_x1 = MARGIN, W - MARGIN
    d.rectangle([map_x0, map_y0, map_x1, map_y0 + map_h], fill=NAVYBG)

    def project(lon, lat):
        px = map_x0 + (lon + 170.0) / 360.0 * (map_x1 - map_x0)
        py = map_y0 + (75.0 - lat) / 130.0 * map_h
        return px, py

    # Europe (index 3) gets a lighter fill so Eurasia reads as two landmasses
    for i, poly in enumerate(CONTINENTS):
        fill = EUROPE_FILL if i == 3 else LAND
        d.polygon([project(lon, lat) for lon, lat in poly], fill=fill,
                  outline=(190, 175, 130))
    f_pin = font("sans_b", 9)
    for num, lon, lat, dx, dy in PINS:
        px, py = project(lon, lat)
        qx, qy = px + dx, py + dy
        if dx or dy:
            d.line([(px, py), (qx, qy)], fill=(255, 255, 255), width=1)
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 255, 255))
        d.ellipse([qx - 7, qy - 7, qx + 7, qy + 7], fill=PIN_COLORS[num])
        d.ellipse([qx - 7, qy - 7, qx + 7, qy + 7], outline=(255, 255, 255), width=1)
        d.text((qx, qy - 1), str(num), font=f_pin, fill=(255, 255, 255), anchor="mm")
    for _num, lon, lat, color in BRIEF_DOTS:
        px, py = project(lon, lat)
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=color, outline=(255, 255, 255), width=1)
    y_after_map = map_y0 + map_h

    # also on...
    y_also_title = y_after_map + 6
    draw_tracked(d, MARGIN, y_also_title,
                 "ALSO ON THURSDAY 26 NOVEMBER 2026 — 22 MORE STORIES", f_sec, INK, tracking=2)
    d.rectangle([MARGIN, y_also_title + 16, W - MARGIN, y_also_title + 17], fill=INK)
    y_brief = y_also_title + 22
    brief_pitch = 11
    f_bf = font("serif", 10)
    f_bs = font("sans", 9)
    for i, (num, head, source, letter) in enumerate(BRIEFS):
        col = i // 11
        row = i % 11
        x = MARGIN + col * (mid_w + 11)
        yy = y_brief + row * brief_pitch
        num_text = "%d." % num
        d.text((x, yy), num_text, font=font("sans_b", 10), fill=RED, anchor="la")
        tx = x + tw(num_text, font("sans_b", 10)) + 5
        check_fit(head, f_bf, mid_w - (tx - x) - 84, "brief %d" % num)
        d.text((tx, yy), head, font=f_bf, fill=INK, anchor="la")
        sx = tx + tw(head, f_bf) + 5
        d.text((sx, yy + 0.5), "— " + source + " · " + letter, font=f_bs, fill=GRAY, anchor="la")
    y_after_briefs = y_brief + 11 * brief_pitch

    # date check box
    y_dc = y_after_briefs + 4
    dc_h = 50
    d.rectangle([MARGIN, y_dc, W - MARGIN, y_dc + dc_h], outline=RED, width=1)
    d.rectangle([MARGIN, y_dc, W - MARGIN, y_dc + 15], fill=RED)
    f_dt = font("sans_b", 10)
    draw_tracked(d, MARGIN + 8, y_dc + 2, DATE_TITLE, f_dt, (255, 255, 255), tracking=1)
    f_dl = font("serif", 10)
    for j, line in enumerate(DATE_LINES):
        check_fit(line, f_dl, CW - 16, "date line %d" % j)
        d.text((MARGIN + 8, y_dc + 16 + j * 11), line, font=f_dl, fill=INK, anchor="la")

    # footer
    y_foot = y_dc + dc_h + 4
    f_ft = font("serif_i", 10)
    check_fit(FOOTER, f_ft, CW, "footer")
    draw_centered(d, W / 2, y_foot, FOOTER, f_ft, GRAY)
    bottom = y_foot + 13

    print("sections: leads_end=%d mids_end=%d map_end=%d briefs_end=%d bottom=%d"
          % (y_after_leads, y_after_mids, y_after_map, y_after_briefs, bottom))
    if bottom > H:
        warn("page overflows by %dpx" % (bottom - H))
    return img


def main():
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "entry.png")
    img = render()
    img.save(out, format="PNG", compress_level=6)
    data = open(out, "rb").read()
    print("wrote %s (%d bytes) sha256=%s" % (out, len(data), hashlib.sha256(data).hexdigest()))
    if WARNINGS:
        print("%d warnings" % len(WARNINGS), file=sys.stderr)


if __name__ == "__main__":
    main()
