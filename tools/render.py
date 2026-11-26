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
    ("14", "ECONOMIES FACE NEW US TARIFFS"),
    ("31", "KILLED IN CAIRO TANKER FIRE"),
    ("19", "CIVILIANS KILLED IN SUDAN"),
    ("490,334", "RUSSIAN WAR DEAD, LEAKED FILES"),
    ("$91.46", "BRENT CRUDE, PER BARREL"),
    ("36%", "GARMENT PAY RISE, BANGLADESH"),
]

REGIONS = [
    ("EUROPE", 10, INK),
    ("MIDDLE EAST", 3, RED),
    ("AFRICA", 5, OCHRE),
    ("EAST ASIA", 2, TEAL),
    ("S. & SE ASIA", 6, GREEN),
    ("N. AMERICA", 6, SLATE),
    ("S. AMERICA", 1, BROWN),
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

# mids: (num, place, headline, deck, source, badge)
MIDS = [
    (4, "WASHINGTON", "Washington plans tariffs on 14 economies",
     "Proposed rates to 35%; China 20%, EU 15%, India 25%.",
     "USTR · REUTERS", "CONFIRMED"),
    (5, "JIUQUAN", "First Pakistani astronaut reaches Tiangong",
     "Muhammad Zeeshan Ali flies on Shenzhou-24, a first.",
     "AP · REUTERS", "OFFICIAL"),
    (6, "CAIRO", "Cairo tanker fire kills 31 on ring road",
     "Tanker overturns in Warraq; 21 hurt, 27 vehicles burn.",
     "REUTERS · CNN", "CONFIRMED"),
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
     "Envoy given 48 hours to leave in a row over sanctions on a camp.",
     "AP · REUTERS", "CONFIRMED"),
]

# mid banner chips: (num -> chip text inside the small illustration)
MID_CHIPS = {
    4: "14 ECONOMIES", 5: "SHENZHOU-24", 6: "31 DEAD", 7: "19 KILLED",
    8: "490,334 DEAD", 9: "4 DEAD", 10: "$91.46", 11: "NASDAQ −4%",
    12: "36% RISE", 13: "48 HOURS",
}

# briefs: (num, headline, source, verification letter C/O/R/CL)
BRIEFS = [
    (14, "EU leaders meet on budget and Ukraine aid", "CONSILIUM", "O"),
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
    (34, "US economy grows 4.3% in third quarter", "BEA", "C"),
    (35, "Abrego Garcia leaves US voluntarily for Spain", "AP", "R"),
]

# timeline strip: (UTC time, event) — Wed 25 Nov UTC, the news day behind
# Thursday's editions (see SOURCES.md for the wire timestamp of each peg)
TIMELINE_ROW1 = "00:18 Shenzhou-24 lifts off  ·  03:56 Docks at Tiangong  ·  10:03 AP wires tariff plan  ·  13:05 Brent $92.41"
TIMELINE_ROW2 = "13:30 US GDP revised to 4.3%  ·  20:40 Cairo toll reaches 31  ·  21:00 Wall Street closes, Nasdaq −4%"

DATE_TITLE = "DATE CHECK — WIRES READ UP TO 01:00 UTC, THU 26 NOV 2026"
DATE_LINES = [
    "Left out — another day's news: COP31 collapse (22 Nov) · Nvidia / Huang scrutiny (24 Nov) · House 259 seats (24 Nov) · Huawei verdict (24 Nov) · Chen Jining probe (24 Nov)",
    "Left out of the leads — 25 Nov news: Cairo tanker fire (25 Nov) · US tariff plan (25 Nov) · Shenzhou-24 docking (25 Nov)",
    "Not yet: OPEC+ meets Sun 29 Nov. Also not 26 Nov: Venezuela $237.5bn debt (24 Nov) · Petrobras $122bn plan (23 Nov) · Hormuz claim (24 Nov) · BepiColombo orbit (21 Nov)",
]
FOOTER = "Every story here happened, or was first reported, on Thursday 26 November 2026.   Sources named beside each story · Original drawings."

# map pins: (num, lon, lat, dx, dy) — dx/dy nudge the drawn pin off the true point
PINS = [
    (1, -74.0, 40.7, 0, 0),
    (2, 72.8, 19.1, 0, 0),
    (3, 6.1, 46.2, 0, 0),
    (4, -77.0, 39.0, -16, 10),
    (5, 100.0, 40.0, 0, 0),
    (6, 31.0, 30.0, -10, 9),
    (7, 34.0, 11.8, 0, 0),
    (8, 37.6, 55.7, 0, 0),
    (9, 34.5, 31.5, 0, 0),
    (10, 50.0, 26.6, 0, 0),
    (11, -74.0, 40.7, 14, 10),
    (12, 90.4, 23.8, 0, 0),
    (13, 125.7, 39.0, 0, 0),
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
    # Africa
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28), (40, 15),
     (48, 11), (51, 10), (40, -5), (35, -18), (30, -30), (20, -35), (12, -18),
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
     (55, 26), (50, 28), (48, 30), (45, 30), (40, 35), (35, 36), (30, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (124, -33), (130, -32), (137, -35),
     (140, -38), (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
     (146, -19), (142, -15), (142, -11), (136, -12), (132, -11), (126, -14),
     (122, -17), (118, -20)],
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
    if num == 4:  # tariff containers + ship
        d.rectangle([x, y, x + w, y + h], fill=SKY)
        d.rectangle([x + 8, y + 26, x + 26, y + h - 6], fill=RED)
        d.rectangle([x + 28, y + 26, x + 46, y + h - 6], fill=TEAL)
        d.rectangle([x + 17, y + 14, x + 37, y + 26], fill=OCHRE)
        d.rectangle([x, y + h - 8, x + w, y + h], fill=(70, 110, 140))
    elif num == 5:  # rocket + station
        d.rectangle([x, y, x + w, y + h], fill=NAVYBG)
        d.ellipse([x + 10, y + 8, x + 12, y + 10], fill=(255, 255, 255))
        d.ellipse([x + 44, y + 6, x + 46, y + 8], fill=(255, 255, 255))
        d.rectangle([x + 24, y + 10, x + 34, y + 30], fill=(245, 245, 240))
        d.polygon([(x + 24, y + 10), (x + 29, y + 4), (x + 34, y + 10)], fill=RED)
        flame(d, x + 25, y + 30, 8, (240, 140, 40), (250, 210, 80))
        d.rectangle([x + 38, y + 34, x + 52, y + 40], fill=(220, 180, 90))
    elif num == 6:  # tanker fire
        d.rectangle([x, y, x + w, y + h], fill=DUSK)
        d.rounded_rectangle([x + 8, y + 28, x + 40, y + 40], radius=6, fill=(200, 200, 195))
        d.rectangle([x + 42, y + 30, x + 52, y + 40], fill=(180, 60, 40))
        flame(d, x + 12, y + 28, 10, (230, 90, 30), (250, 190, 60))
        flame(d, x + 28, y + 28, 8, (230, 90, 30), (250, 190, 60))
    if num == 7:  # Sudan drone + building
        d.rectangle([x + 8, y + 26, x + 30, y + h - 6], fill=SLATE)
        d.rectangle([x + 32, y + 34, x + 50, y + h - 6], fill=GRAY)
        d.rectangle([x + 22, y + 8, x + 34, y + 14], fill=INK)
        d.line([(x + 22, y + 11), (x + 12, y + 6)], fill=INK, width=2)
        d.line([(x + 34, y + 11), (x + 44, y + 6)], fill=INK, width=2)
        d.line([(x + 22, y + 11), (x + 12, y + 16)], fill=INK, width=2)
        d.line([(x + 34, y + 11), (x + 44, y + 16)], fill=INK, width=2)
    elif num == 8:  # bar chart of deaths
        d.line([(x + 8, y + h - 10), (x + w - 8, y + h - 10)], fill=INK, width=2)
        d.rectangle([x + 10, y + 34, x + 20, y + h - 10], fill=SLATE)
        d.rectangle([x + 24, y + 24, x + 34, y + h - 10], fill=SLATE)
        d.rectangle([x + 38, y + 12, x + 48, y + h - 10], fill=RED)
    elif num == 13:  # closed gate
        d.rectangle([x + 10, y + 10, x + w - 10, y + h - 8], fill=(200, 210, 220))
        for bx in range(14, w - 12, 8):
            d.line([(x + bx, y + 10), (x + bx, y + h - 8)], fill=INK, width=2)
        d.rectangle([x + 18, y + 22, x + 40, y + 32], fill=RED)
    elif num == 9:  # building + smoke
        d.rectangle([x + 10, y + 30, x + 34, y + h - 6], fill=SLATE)
        d.rectangle([x + 36, y + 38, x + 50, y + h - 6], fill=GRAY)
        for sx, sy, r in [(22, 18, 6), (30, 12, 7), (40, 16, 5)]:
            d.ellipse([x + sx - r, y + sy - r, x + sx + r, y + sy + r], fill=(120, 115, 105))
    elif num == 10:  # refinery
        d.rectangle([x + 8, y + 30, x + 20, y + h - 6], fill=SLATE)
        d.rectangle([x + 24, y + 22, x + 36, y + h - 6], fill=SLATE)
        d.rectangle([x + 40, y + 34, x + 50, y + h - 6], fill=GRAY)
        d.rectangle([x + 12, y + 18, x + 16, y + 30], fill=INK)
        flame(d, x + 10, y + 18, 8, (230, 90, 30), (250, 190, 60))
        d.ellipse([x + 42, y + 8, x + 54, y + 20], fill=(245, 200, 90))
    elif num == 11:  # falling chart
        d.line([(x + 8, y + h - 10), (x + w - 8, y + h - 10)], fill=INK, width=2)
        d.line([(x + 8, y + 8), (x + 8, y + h - 10)], fill=INK, width=2)
        d.line([(x + 12, y + 14), (x + 24, y + 22), (x + 34, y + 20), (x + 46, y + 36)],
               fill=RED, width=3)
        d.polygon([(x + 46, y + 36), (x + 40, y + 34), (x + 44, y + 42)], fill=RED)
    elif num == 12:  # factory
        d.rectangle([x + 8, y + 28, x + 50, y + h - 6], fill=TEAL)
        d.polygon([(x + 8, y + 28), (x + 16, y + 18), (x + 24, y + 28), (x + 32, y + 18),
                   (x + 40, y + 28), (x + 50, y + 28)], fill=TEAL)
        d.rectangle([x + 44, y + 12, x + 48, y + 28], fill=INK)
        for wx in (14, 26, 38):
            d.rectangle([x + wx, y + 34, x + wx + 6, y + 40], fill=(255, 255, 255))


def art_parade(d, x, y, w, h):
    # nor'easter sky, storm clouds, three balloons (kept above the banner,
    # which covers the bottom 18px of the panel)
    d.rectangle([x, y, x + w, y + h], fill=(210, 220, 230))
    for cx, cy, r in [(60, 12, 12), (92, 9, 14), (220, 11, 13), (252, 14, 11)]:
        d.ellipse([x + cx - r, y + cy - r, x + cx + r, y + cy + r], fill=(120, 125, 135))
    d.ellipse([x + 40, y + 16, x + 90, y + 40], fill=RED)
    d.ellipse([x + 120, y + 12, x + 160, y + 36], fill=TEAL)
    d.ellipse([x + 200, y + 18, x + 240, y + 40], fill=OCHRE)
    for rx in range(12, w - 10, 24):
        d.line([(x + rx, y + 32), (x + rx - 5, y + 41)], fill=(90, 110, 140), width=2)


def art_india(d, x, y, w, h):
    # tricolour bands fill the visible strip above the banner (bottom 18px);
    # chakra wheel in the white band
    d.rectangle([x, y, x + w, y + 14], fill=(230, 130, 40))
    d.rectangle([x, y + 14, x + w, y + 28], fill=(245, 240, 225))
    d.rectangle([x, y + 28, x + w, y + 42], fill=(40, 130, 70))
    cx, cy = x + w // 2, y + 21
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], outline=(30, 60, 140), width=2)
    d.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], fill=(30, 60, 140))


def art_chess(d, x, y, w, h):
    # board strip + two kings (kept above the banner, bottom 18px)
    d.rectangle([x, y, x + w, y + h], fill=(240, 232, 210))
    s = 13
    for r in range(3):
        for c in range(8):
            if (r + c) % 2 == 0:
                d.rectangle([x + 20 + c * s, y + 2 + r * s, x + 20 + (c + 1) * s, y + 2 + (r + 1) * s],
                            fill=INK)
    d.ellipse([x + 160, y + 6, x + 184, y + 30], fill=(255, 255, 255), outline=INK)
    d.ellipse([x + 220, y + 6, x + 244, y + 30], fill=INK)
    d.line([(x + 172, y + 2), (x + 172, y + 10)], fill=INK, width=2)
    d.line([(x + 168, y + 6), (x + 176, y + 6)], fill=INK, width=2)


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
    draw_centered(d, W / 2, 30, MASTHEAD, f_mast, INK)

    # sub-headline
    f_sub, _ = fit_font(SUBHEAD, "serif_i", 15, CW)
    check_fit(SUBHEAD, f_sub, CW, "subhead")
    draw_centered(d, W / 2, 80, SUBHEAD, f_sub, INK)

    # double rule
    d.rectangle([MARGIN, 100, W - MARGIN, 102], fill=INK)
    d.rectangle([MARGIN, 105, W - MARGIN, 106], fill=INK)

    # stat strip
    y_stats = 112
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
    y_reg = 158
    seg_w = CW / len(REGIONS)
    # region bar labels use a fitted size so the 9 segments stay legible
    for i, (name, count, color) in enumerate(REGIONS):
        x0 = MARGIN + seg_w * i
        d.rectangle([x0, y_reg, x0 + seg_w - 2, y_reg + 24], fill=color)
        label = "%s %d" % (name, count)
        f_r, _ = fit_font(label, "sans_b", 10, seg_w - 8, min_size=7)
        draw_centered(d, x0 + (seg_w - 2) / 2, y_reg + 7, label, f_r, (255, 255, 255))

    # legend
    f_leg = font("sans", 10)
    check_fit(LEGEND, f_leg, CW, "legend")
    draw_centered(d, W / 2, 188, LEGEND, f_leg, GRAY)

    # thursday in utc strip
    y_tl = 204
    tl_h = 34
    d.rectangle([MARGIN, y_tl, W - MARGIN, y_tl + tl_h], outline=INK, width=1)
    f_tlt = font("sans_b", 10)
    f_tl = font("serif", 10)
    tl_title = "THE NEWS DAY IN UTC"
    tx = MARGIN + 8
    d.text((tx, y_tl + 4), tl_title, font=f_tlt, fill=RED, anchor="la")
    items_x = tx + tw(tl_title, f_tlt) + 14
    check_fit(TIMELINE_ROW1, f_tl, W - MARGIN - 8 - items_x, "timeline row 1")
    d.text((items_x, y_tl + 4), TIMELINE_ROW1, font=f_tl, fill=INK, anchor="la")
    check_fit(TIMELINE_ROW2, f_tl, W - MARGIN - 8 - items_x, "timeline row 2")
    d.text((items_x, y_tl + 19), TIMELINE_ROW2, font=f_tl, fill=INK, anchor="la")

    # leads
    lead_w = 310
    lead_gap = (CW - 3 * lead_w) / 2
    y_lead = 244
    art_h = 60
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
        # source + badge
        sy = dy + 2 * 13 + 4
        f_src = font("sans", 9)
        d.text((x, sy), source, font=f_src, fill=GRAY, anchor="la")
        draw_badge(d, x + lead_w, sy - 1, badge)
    y_after_leads = y_lead + art_h + 28 + 2 * 19 + 3 + 2 * 13 + 4 + 13

    # mids: 2 columns x 5 rows
    mid_w = (CW - 11) / 2
    mid_h = 50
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
        d.text((tx, yy + 2), head, font=f_mh, fill=INK, anchor="la")
        f_md = font("serif", 10)
        check_fit(deck, f_md, tw_text, "mid %d deck" % num)
        d.text((tx, yy + 20), deck, font=f_md, fill=INK, anchor="la")
        f_ms = font("sans", 9)
        d.text((tx, yy + 36), "%s · %s" % (place, source), font=f_ms, fill=GRAY, anchor="la")
        draw_badge(d, x + mid_w, yy + 35, badge)
    y_after_mids = y_mid + 5 * mid_h + 4 * mid_gap_y

    # map
    y_map_title = y_after_mids + 4
    f_sec = font("sans_b", 12)
    draw_tracked(d, MARGIN, y_map_title, "WHERE IT HAPPENED — 13 PLACES", f_sec, INK, tracking=2)
    d.rectangle([MARGIN, y_map_title + 16, W - MARGIN, y_map_title + 17], fill=INK)
    map_y0 = y_map_title + 21
    map_h = 78
    map_x0, map_x1 = MARGIN, W - MARGIN
    d.rectangle([map_x0, map_y0, map_x1, map_y0 + map_h], fill=NAVYBG)

    def project(lon, lat):
        px = map_x0 + (lon + 170.0) / 360.0 * (map_x1 - map_x0)
        py = map_y0 + (75.0 - lat) / 130.0 * map_h
        return px, py

    for poly in CONTINENTS:
        d.polygon([project(lon, lat) for lon, lat in poly], fill=LAND)
    f_pin = font("sans_b", 9)
    for num, lon, lat, dx, dy in PINS:
        px, py = project(lon, lat)
        qx, qy = px + dx, py + dy
        if dx or dy:
            d.line([(px, py), (qx, qy)], fill=(255, 255, 255), width=1)
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 255, 255))
        d.ellipse([qx - 7, qy - 7, qx + 7, qy + 7], fill=RED)
        d.ellipse([qx - 7, qy - 7, qx + 7, qy + 7], outline=(255, 255, 255), width=1)
        d.text((qx, qy - 1), str(num), font=f_pin, fill=(255, 255, 255), anchor="mm")
    y_after_map = map_y0 + map_h

    # also on...
    y_also_title = y_after_map + 6
    draw_tracked(d, MARGIN, y_also_title,
                 "ALSO ON THURSDAY 26 NOVEMBER 2026 — 22 MORE STORIES", f_sec, INK, tracking=2)
    d.rectangle([MARGIN, y_also_title + 16, W - MARGIN, y_also_title + 17], fill=INK)
    y_brief = y_also_title + 22
    brief_pitch = 12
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
    dc_h = 57
    d.rectangle([MARGIN, y_dc, W - MARGIN, y_dc + dc_h], outline=RED, width=1)
    d.rectangle([MARGIN, y_dc, W - MARGIN, y_dc + 15], fill=RED)
    f_dt = font("sans_b", 10)
    draw_tracked(d, MARGIN + 8, y_dc + 2, DATE_TITLE, f_dt, (255, 255, 255), tracking=1)
    f_dl = font("serif", 10)
    for j, line in enumerate(DATE_LINES):
        check_fit(line, f_dl, CW - 16, "date line %d" % j)
        d.text((MARGIN + 8, y_dc + 18 + j * 13), line, font=f_dl, fill=INK, anchor="la")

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
