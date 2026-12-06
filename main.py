#!/usr/bin/env python3
"""Render a one-page world-news summary for 5 December 2026.

Standard library only.  The image is a deterministic 1024x1024 PNG built from
a small hand-rolled bitmap font and flat polygon/rectangle pictograms.
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------------------
# Canvas / palette
# ---------------------------------------------------------------------------

W = H = 1024

NAVY = (15, 27, 44)
INK = (27, 34, 48)
CREAM = (245, 241, 231)
PAPER = (246, 243, 235)
WHITE = (255, 255, 255)
RED = (193, 18, 46)
AMBER = (243, 181, 41)
GRAY = (78, 86, 99)
SHADOW = (224, 218, 205)


def mix(c1, c2, t):
    """Linear blend, t=0 -> c1, t=1 -> c2."""
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------------------
# Tiny 5x7 bitmap font
# ---------------------------------------------------------------------------

G = {
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    ";": [".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."],
    "'": [".##..", ".##..", ".#...", ".....", ".....", ".....", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "|": [".....", "..#..", "..#..", "..#..", "..#..", "..#..", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
}

FONT = G


# ---------------------------------------------------------------------------
# Pixel buffer helpers
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        self.stride = width * 3
        self.buf = bytearray(bg * (width * height))

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.stride + x * 3
            self.buf[i] = c[0]
            self.buf[i + 1] = c[1]
            self.buf[i + 2] = c[2]

    def rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = yy * self.stride + x0 * 3
            self.buf[i:i + len(row)] = row

    def hline(self, x0, x1, y, c):
        if x1 < x0:
            x0, x1 = x1, x0
        self.rect(x0, y, x1 - x0 + 1, 1, c)

    def circle(self, cx, cy, r, c):
        if r <= 0:
            return
        r2 = r * r
        for dy in range(-r, r + 1):
            span = int(math.isqrt(max(0, r2 - dy * dy)))
            self.hline(cx - span, cx + span, cy + dy, c)

    def polygon(self, pts, c):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            sy = y + 0.5
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= sy < y2p) or (y2p <= sy < y1p):
                    xs.append(x1 + (sy - y1p) * (x2 - x1) / (y2p - y1p))
            if not xs:
                continue
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                xa = int(math.ceil(xs[j] - 0.5))
                xb = int(math.floor(xs[j + 1] - 0.5))
                if xb >= xa:
                    self.hline(xa, xb, y, c)

    def thick_line(self, x0, y0, x1, y1, t, c):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        r = max(0, t // 2)
        for i in range(steps + 1):
            x = int(round(x0 + (x1 - x0) * i / steps))
            y = int(round(y0 + (y1 - y0) * i / steps))
            if r:
                self.circle(x, y, r, c)
            else:
                self.px(x, y, c)


def text_width(text, scale):
    if not text:
        return 0
    return (len(text) * 6 - 1) * scale


def draw_text(cv, text, x, y, scale, color):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT["?"])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    cv.rect(cx + gx * scale, y + gy * scale, scale, scale, color)
        cx += 6 * scale


def wrap_text(text, max_chars, max_lines=None):
    """Wrap on explicit newlines and spaces.  Raises if it will not fit."""
    out = []
    for para in text.upper().split("\n"):
        words = para.split()
        if not words:
            continue
        line = ""
        for word in words:
            while len(word) > max_chars:
                if line:
                    out.append(line)
                    line = ""
                out.append(word[:max_chars])
                word = word[max_chars:]
            if not word:
                continue
            trial = word if not line else line + " " + word
            if len(trial) <= max_chars:
                line = trial
            else:
                if line:
                    out.append(line)
                line = word
        if line:
            out.append(line)
    if max_lines is not None and len(out) > max_lines:
        raise ValueError("text needs %d lines, max %d: %r" % (len(out), max_lines, text))
    return out


def draw_lines(cv, lines, x, y, scale, line_h, color, max_px):
    yy = y
    for line in lines:
        width = text_width(line, scale)
        if width > max_px:
            raise ValueError("line too wide (%d > %d): %r" % (width, max_px, line))
        draw_text(cv, line, x, yy, scale, color)
        yy += line_h
    return yy


# ---------------------------------------------------------------------------
# Pictograms (all are flat shapes drawn inside a tinted circular panel)
# ---------------------------------------------------------------------------

def icon_panel(cv, cx, cy, r, accent):
    tint = mix(accent, WHITE, 0.86)
    cv.circle(cx, cy, r, accent)
    cv.circle(cx, cy, r - 2, tint)
    return tint


def icon_jet(cv, cx, cy, c):
    body = [(cx - 35, cy - 7), (cx + 22, cy - 7), (cx + 39, cy),
            (cx + 22, cy + 7), (cx - 35, cy + 7)]
    cv.polygon(body, c)
    cv.polygon([(cx - 10, cy - 4), (cx + 10, cy - 4),
                (cx + 2, cy - 30), (cx - 23, cy - 30)], c)
    cv.polygon([(cx - 10, cy + 4), (cx + 10, cy + 4),
                (cx + 2, cy + 30), (cx - 23, cy + 30)], c)
    cv.polygon([(cx - 36, cy - 4), (cx - 20, cy - 4),
                (cx - 27, cy - 22), (cx - 40, cy - 22)], c)
    cv.polygon([(cx - 36, cy + 4), (cx - 20, cy + 4),
                (cx - 27, cy + 22), (cx - 40, cy + 22)], c)
    cv.circle(cx + 10, cy, 4, WHITE)
    # simple sea waves to suggest "over strait"
    for ox in (-24, -8, 8, 24):
        cv.thick_line(cx + ox - 6, cy + 40, cx + ox, cy + 36, 2, c)
        cv.thick_line(cx + ox, cy + 36, cx + ox + 6, cy + 40, 2, c)


def icon_warning(cv, cx, cy, c):
    tint = mix(c, WHITE, 0.86)
    outer = [(cx, cy - 31), (cx + 31, cy + 25), (cx - 31, cy + 25)]
    cv.polygon(outer, c)
    inner = [(cx, cy - 20), (cx + 22, cy + 18), (cx - 22, cy + 18)]
    cv.polygon(inner, tint)
    cv.rect(cx - 3, cy - 9, 6, 19, c)
    cv.circle(cx, cy + 16, 4, c)


def icon_flame(cv, cx, cy, c, inner):
    outer = [(cx, cy - 34), (cx + 10, cy - 18), (cx + 20, cy - 10),
             (cx + 24, cy + 2), (cx + 20, cy + 18), (cx + 10, cy + 30),
             (cx - 10, cy + 30), (cx - 20, cy + 18), (cx - 24, cy + 2),
             (cx - 18, cy - 12), (cx - 10, cy - 20)]
    cv.polygon(outer, c)
    cv.polygon([(cx, cy - 12), (cx + 9, cy + 2), (cx + 10, cy + 15),
                (cx + 4, cy + 24), (cx - 4, cy + 24), (cx - 10, cy + 15),
                (cx - 8, cy + 2)], inner)
    # tunnel arch hint
    cv.rect(cx - 28, cy + 30, 56, 4, c)
    cv.rect(cx - 28, cy + 18, 4, 12, c)
    cv.rect(cx + 24, cy + 18, 4, 12, c)


def icon_helmet(cv, cx, cy, c, lamp):
    dome = [(cx - 26, cy + 2)]
    for i in range(19):
        a = math.pi + math.pi * i / 18.0
        dome.append((cx + 26 * math.cos(a), cy + 2 + 26 * math.sin(a)))
    dome.append((cx + 26, cy + 2))
    cv.polygon(dome, c)
    cv.rect(cx - 32, cy + 0, 64, 9, c)
    cv.circle(cx, cy + 9, 7, lamp)
    cv.circle(cx, cy + 9, 3, WHITE)
    # crossed pickaxes hint
    cv.thick_line(cx - 20, cy + 24, cx + 20, cy + 40, 3, c)
    cv.thick_line(cx + 20, cy + 24, cx - 20, cy + 40, 3, c)


def icon_scales(cv, cx, cy, c):
    cv.rect(cx - 28, cy + 28, 56, 6, c)
    cv.rect(cx - 3, cy - 26, 6, 56, c)
    cv.circle(cx, cy - 26, 5, c)
    cv.rect(cx - 34, cy - 20, 68, 5, c)
    cv.rect(cx - 31, cy - 16, 2, 20, c)
    cv.rect(cx + 29, cy - 16, 2, 20, c)
    cv.polygon([(cx - 40, cy + 4), (cx - 20, cy + 4),
                (cx - 24, cy + 16), (cx - 36, cy + 16)], c)
    cv.polygon([(cx + 20, cy + 4), (cx + 40, cy + 4),
                (cx + 36, cy + 16), (cx + 24, cy + 16)], c)
    # gavel hint
    cv.rect(cx + 16, cy + 24, 18, 6, c)
    cv.rect(cx + 23, cy + 16, 4, 10, c)


def star_points(cx, cy, r_out, r_in, points, rot=0.0):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + math.pi * i / points
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def icon_document(cv, cx, cy, c, accent2):
    cv.rect(cx - 24, cy - 31, 48, 62, WHITE)
    cv.rect(cx - 24, cy - 31, 48, 2, c)
    cv.rect(cx - 24, cy + 29, 48, 2, c)
    cv.rect(cx - 24, cy - 31, 2, 62, c)
    cv.rect(cx + 22, cy - 31, 2, 62, c)
    cv.polygon([(cx + 10, cy - 31), (cx + 24, cy - 17), (cx + 10, cy - 17)], c)
    cv.rect(cx - 16, cy - 22, 26, 3, c)
    cv.rect(cx - 16, cy - 15, 26, 3, c)
    cv.polygon(star_points(cx, cy + 10, 15, 6, 5, -math.pi / 2), accent2)


def icon_ball(cv, cx, cy, c):
    cv.circle(cx, cy, 28, c)
    cv.circle(cx, cy, 25, WHITE)
    cv.polygon(star_points(cx, cy, 10, 5, 5, -math.pi / 2), c)
    for i in range(5):
        a = -math.pi / 2 + math.pi / 5 + i * 2 * math.pi / 5
        bx = cx + 18 * math.cos(a)
        by = cy + 18 * math.sin(a)
        cv.polygon(star_points(bx, by, 7, 3.5, 5, a + math.pi / 2), c)
        x0 = cx + 10 * math.cos(a - math.pi / 5)
        y0 = cy + 10 * math.sin(a - math.pi / 5)
        x1 = cx + 16 * math.cos(a)
        y1 = cy + 16 * math.sin(a)
        cv.thick_line(int(x0), int(y0), int(x1), int(y1), 2, c)


def icon_mosaic(cv, cx, cy, c, accent2):
    cv.polygon(star_points(cx, cy, 31, 13, 8, math.pi / 8), c)
    cv.polygon(star_points(cx, cy, 19, 8, 8, math.pi / 8), WHITE)
    cv.polygon(star_points(cx, cy, 11, 5, 8, math.pi / 8), accent2)


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------

DATE_TEXT = "SATURDAY 5 DECEMBER 2026"

STORIES = [
    {
        "region": "MIDDLE EAST", "kind": "CONFLICT",
        "accent": (166, 56, 45),
        "label": "US F-16 DOWN\nOVER STRAIT OF\nHORMUZ",
        "sub": "PILOT RESCUED OFF\nOMAN; FRIENDLY FIRE",
        "icon": "jet",
    },
    {
        "region": "UNITED KINGDOM", "kind": "SECURITY",
        "accent": (29, 76, 125),
        "label": "MI6 CHIEF WARNS\nOF DANGER FROM\nTECH CHANGE",
        "sub": "CALLS RISK\n'UNPRECEDENTED'",
        "icon": "warning",
    },
    {
        "region": "CHINA", "kind": "DISASTER",
        "accent": (178, 36, 44),
        "label": "HIGHWAY\nTUNNEL FIRE\nKILLS 26",
        "label_scale": 5,
        "sub": "DEADLY BLAZE",
        "icon": "flame",
    },
    {
        "region": "PAKISTAN", "kind": "ATTACK",
        "accent": (24, 108, 86),
        "label": "MINE ATTACK\nKILLS AT LEAST\nFIVE",
        "sub": "FOREIGN NATIONALS\nHELD HOSTAGE",
        "icon": "helmet",
    },
    {
        "region": "UNITED STATES", "kind": "JUSTICE",
        "accent": (44, 64, 108),
        "label": "FORT HOOD\nKILLER EXECUTED",
        "sub": "NIDAL HASAN SHOT\nBY FIRING SQUAD;\nFIRST IN DECADES",
        "icon": "scales",
    },
    {
        "region": "ETHIOPIA", "kind": "POLITICS",
        "accent": (108, 68, 148),
        "label": "ABIY AHMED\nIN LINE FOR\nPRESIDENCY",
        "sub": "MAJOR CONSTITUTIONAL\nREFORM APPROVED",
        "icon": "document",
    },
    {
        "region": "FRANCE", "kind": "FOOTBALL",
        "accent": (20, 113, 105),
        "label": "PSG MAKE IT 10\nWINS IN A ROW",
        "sub": "LIGUE 1 VICTORY\nAT TOULOUSE",
        "icon": "ball",
    },
    {
        "region": "NORTH AFRICA", "kind": "CULTURE",
        "accent": (165, 99, 32),
        "label": "UNESCO ADDS\nZELLIGE MOSAIC",
        "sub": "TO HERITAGE LIST;\nALGERIA-MOROCCO\nTENSIONS REIGNITED",
        "icon": "mosaic",
    },
]

TICKER_LINES = [
    "TRUMP NAMES MIKE WALTZ PRESS SECRETARY  |  CUBA WILL SOON BE 'FREE'",
    "HUANG SAID 'I DON'T KNOW' 100+ TIMES  |  5 DIE AT RUSSIAN NUCLEAR ARMS",
    "MACRON DEFENDS LEGACY  |  FRANCE HALVES RUSSIAN TOURIST VISAS",
    "NIGERIA: WORKERS TURN TO STREET TRADING  |  PAPUA UNREST IN INDONESIA",
]


# ---------------------------------------------------------------------------
# Card / page drawing
# ---------------------------------------------------------------------------

def draw_card(cv, story, x, y, w, h):
    accent = story["accent"]

    # shadow, card, border, header
    cv.rect(x + 4, y + 5, w, h, SHADOW)
    cv.rect(x, y, w, h, accent)
    cv.rect(x + 2, y + 2, w - 4, h - 4, WHITE)

    header_h = 24
    cv.rect(x + 2, y + 2, w - 4, header_h, accent)

    region = story["region"]
    kind = story["kind"]
    reg_w = text_width(region, 3)
    kind_w = text_width(kind, 3)
    draw_text(cv, region, x + 14, y + 3, 3, WHITE)
    draw_text(cv, kind, x + w - 14 - kind_w, y + 3, 3, CREAM)
    if x + 14 + reg_w + 10 > x + w - 14 - kind_w:
        raise ValueError("header text collision on %s" % region)

    # pictogram panel
    icon_r = 45
    icon_cx = x + 10 + icon_r
    icon_cy = y + 26 + (h - 26) // 2
    icon_panel(cv, icon_cx, icon_cy, icon_r, accent)

    if story["icon"] == "jet":
        icon_jet(cv, icon_cx, icon_cy, accent)
    elif story["icon"] == "warning":
        icon_warning(cv, icon_cx, icon_cy, accent)
    elif story["icon"] == "flame":
        icon_flame(cv, icon_cx, icon_cy, accent, AMBER)
    elif story["icon"] == "helmet":
        icon_helmet(cv, icon_cx, icon_cy, accent, AMBER)
    elif story["icon"] == "scales":
        icon_scales(cv, icon_cx, icon_cy, accent)
    elif story["icon"] == "document":
        icon_document(cv, icon_cx, icon_cy, accent, AMBER)
    elif story["icon"] == "ball":
        icon_ball(cv, icon_cx, icon_cy, accent)
    elif story["icon"] == "mosaic":
        icon_mosaic(cv, icon_cx, icon_cy, accent, AMBER)

    # text block
    text_x = x + 110
    text_w = w - 110 - 10
    body_y = y + 26
    body_h = h - 26

    label_scale = story.get("label_scale", 4)
    label_max = 12 if label_scale == 5 else 15
    label_lh = 36 if label_scale == 5 else 30
    label_lines = wrap_text(story["label"], label_max, 3)
    sub_lines = wrap_text(story["sub"], 20, 3)
    sub_scale = 3
    sub_lh = 24
    gap = 6 if sub_lines else 0
    total = len(label_lines) * label_lh + gap + len(sub_lines) * sub_lh
    if total > body_h - 14:
        raise ValueError("text block too tall on %s" % story["region"])

    ty = body_y + (body_h - total) // 2
    ty = draw_lines(cv, label_lines, text_x, ty, label_scale, label_lh, INK, text_w)
    ty += gap
    draw_lines(cv, sub_lines, text_x, ty, sub_scale, sub_lh, GRAY, text_w)


def draw_page(cv):
    # newsprint background
    cv.rect(0, 0, W, H, PAPER)

    # masthead
    mast_h = 76
    cv.rect(0, 0, W, mast_h, NAVY)
    cv.rect(0, mast_h - 5, W, 5, RED)

    draw_text(cv, "WORLD NEWS", 24, 13, 7, CREAM)

    right1 = "GLOBAL EDITION"
    right2 = "8 STORIES TODAY"
    draw_text(cv, right1, W - 24 - text_width(right1, 3), 14, 3, AMBER)
    draw_text(cv, right2, W - 24 - text_width(right2, 3), 40, 3, CREAM)

    # date band -- the only date on the page
    date_y = 76
    date_h = 56
    cv.rect(0, date_y, W, date_h, AMBER)
    cv.rect(0, date_y, 24, date_h, RED)
    cv.rect(W - 24, date_y, 24, date_h, RED)
    ds = 6
    dw = text_width(DATE_TEXT, ds)
    draw_text(cv, DATE_TEXT, (W - dw) // 2, date_y + (date_h - 7 * ds) // 2, ds, NAVY)

    # story grid
    margin = 24
    gap_x = 16
    gap_y = 10
    card_w = (W - 2 * margin - gap_x) // 2
    card_h = 188
    top = 138
    for i, story in enumerate(STORIES):
        col = i % 2
        row = i // 2
        x = margin + col * (card_w + gap_x)
        y = top + row * (card_h + gap_y)
        draw_card(cv, story, x, y, card_w, card_h)

    # ticker
    ticker_y = 928
    ticker_h = H - ticker_y
    cv.rect(0, ticker_y, W, ticker_h, NAVY)
    cv.rect(0, ticker_y, W, 4, RED)
    draw_text(cv, "ALSO TODAY", 24, ticker_y + 9, 2, AMBER)

    ticker_line_h = 15
    ty = ticker_y + 29
    draw_lines(cv, TICKER_LINES, 24, ty, 2, ticker_line_h, CREAM, W - 48)


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def write_png(path, cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        start = y * cv.stride
        raw.extend(cv.buf[start:start + cv.stride])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", ihdr))
        f.write(chunk(b"IDAT", compressed))
        f.write(chunk(b"IEND", b""))


def _validate_no_stray_dates():
    """Fail fast if any rendered text contains an unexpected date/year token."""
    texts = [DATE_TEXT]
    for s in STORIES:
        texts.extend([s["region"], s["kind"], s["label"], s["sub"]])
    texts.extend(TICKER_LINES)
    for text in texts:
        # Allow the canonical date string and the year 2026 as part of it only.
        # Flag any other 4-digit year-like token.
        for token in text.replace("\n", " ").split():
            cleaned = token.strip("'.,:;|()!?")
            if len(cleaned) == 4 and cleaned.isdigit() and cleaned != "2026":
                raise ValueError("unexpected year token in text: %r" % token)
        if "DECEMBER" in text.upper() and text != DATE_TEXT:
            raise ValueError("unexpected month name outside date band: %r" % text)


def main():
    out_dir = os.environ.get("OUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    _validate_no_stray_dates()

    cv = Canvas(W, H, PAPER)
    draw_page(cv)
    path = os.path.join(out_dir, "world-news-2026-12-05.png")
    write_png(path, cv)
    size = os.path.getsize(path)
    print("%s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()
