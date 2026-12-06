#!/usr/bin/env python3
"""Render a deterministic one-page world-news poster for 5 December 2026.

The program uses only the Python standard library.  It draws into an RGB
canvas, embeds a compact 5x7 bitmap font, and writes a valid PNG with a
hand-rolled encoder.  Output is placed in OUT_DIR (default: /output).
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
OUT_NAME = "world-news-2026-12-05.png"

PAPER = (244, 239, 229)
CARD = (255, 252, 245)
INK = (22, 31, 43)
NAVY = (16, 26, 43)
RED = (185, 28, 28)
GOLD = (244, 193, 68)
WHITE = (255, 255, 255)
MUTED = (91, 101, 116)
SUB = (69, 82, 100)
RULE = (42, 52, 66)
SHADOW = (213, 205, 190)

IMG = bytearray(W * H * 3)


# ---------------------------------------------------------------------------
# Primitive drawing
# ---------------------------------------------------------------------------

def put_pixel(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        IMG[i] = color[0]
        IMG[i + 1] = color[1]
        IMG[i + 2] = color[2]


def fill_rect(x, y, w, h, color):
    x0 = max(0, int(x))
    y0 = max(0, int(y))
    x1 = min(W, int(x + w))
    y1 = min(H, int(y + h))
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for yy in range(y0, y1):
        start = (yy * W + x0) * 3
        IMG[start:start + len(row)] = row


def draw_rect_outline(x, y, w, h, color, t=2):
    fill_rect(x, y, w, t, color)
    fill_rect(x, y + h - t, w, t, color)
    fill_rect(x, y, t, h, color)
    fill_rect(x + w - t, y, t, h, color)


def fill_circle(cx, cy, r, color):
    x0 = int(math.floor(cx - r))
    x1 = int(math.ceil(cx + r))
    y0 = int(math.floor(cy - r))
    y1 = int(math.ceil(cy + r))
    rr = r * r
    for yy in range(y0, y1 + 1):
        dy = yy + 0.5 - cy
        if abs(dy) > r:
            continue
        dx = math.sqrt(max(0.0, rr - dy * dy))
        xa = int(math.ceil(cx - dx - 0.5))
        xb = int(math.floor(cx + dx - 0.5))
        if xb >= xa:
            fill_rect(xa, yy, xb - xa + 1, 1, color)


def fill_poly(points, color):
    pts = [(float(px), float(py)) for px, py in points]
    if len(pts) < 3:
        return
    y_min = max(0, int(math.floor(min(py for _, py in pts))))
    y_max = min(H - 1, int(math.ceil(max(py for _, py in pts))))
    n = len(pts)
    for yy in range(y_min, y_max + 1):
        sy = yy + 0.5
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= sy < y2) or (y2 <= sy < y1):
                xs.append(x1 + (sy - y1) * (x2 - x1) / (y2 - y1))
        if len(xs) < 2:
            continue
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            xa = int(math.ceil(xs[j] - 0.5))
            xb = int(math.floor(xs[j + 1] - 0.5))
            if xb >= xa:
                fill_rect(xa, yy, xb - xa + 1, 1, color)


def draw_line(x1, y1, x2, y2, color, width=1):
    x1 = int(round(x1))
    y1 = int(round(y1))
    x2 = int(round(x2))
    y2 = int(round(y2))
    dx = abs(x2 - x1)
    sx = 1 if x1 < x2 else -1
    dy = -abs(y2 - y1)
    sy = 1 if y1 < y2 else -1
    err = dx + dy
    half = max(0, width // 2)
    while True:
        if width <= 1:
            put_pixel(x1, y1, color)
        else:
            fill_rect(x1 - half, y1 - half, width, width, color)
        if x1 == x2 and y1 == y2:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x1 += sx
        if e2 <= dx:
            err += dx
            y1 += sy


def regular_polygon(cx, cy, radius, sides, start_deg=0.0):
    pts = []
    for i in range(sides):
        a = math.radians(start_deg + i * 360.0 / sides)
        pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
    return pts


def fill_wedge(cx, cy, inner, outer, start_deg, end_deg, color, steps=24):
    pts = []
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + outer * math.cos(a), cy + outer * math.sin(a)))
    for i in range(steps, -1, -1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + inner * math.cos(a), cy + inner * math.sin(a)))
    fill_poly(pts, color)


def star_polygon(cx, cy, outer, inner, points=8, start_deg=-90.0):
    pts = []
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        a = math.radians(start_deg + i * 180.0 / points)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def blend(c1, c2, amount):
    anti = 1.0 - amount
    return (
        int(c1[0] * anti + c2[0] * amount),
        int(c1[1] * anti + c2[1] * amount),
        int(c1[2] * anti + c2[2] * amount),
    )


# ---------------------------------------------------------------------------
# 5x7 bitmap font
# ---------------------------------------------------------------------------

FONT = {
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "01100", "00100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "01100", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "'": ("00100", "00100", "00000", "00000", "00000", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "%": ("11001", "11010", "00100", "01000", "10110", "00110", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
}


def text_width(text, scale):
    if not text:
        return 0
    return (len(text) * 6 - 1) * scale


def draw_text(x, y, text, scale, color):
    text = text.upper()
    cx = int(round(x))
    cy = int(round(y))
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("unsupported glyph: %r" % ch)
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, cy + row * scale, scale, scale, color)
        cx += 6 * scale
    return text_width(text, scale)


def require_fit(text, scale, max_width, where):
    w = text_width(text, scale)
    if w > max_width:
        raise ValueError("%s text too wide: %r (%d > %d)" % (where, text, w, max_width))
    return w


# ---------------------------------------------------------------------------
# Pictograms (all drawn in a 100x100 local frame)
# ---------------------------------------------------------------------------

def icon_jet(ox, oy):
    fill_rect(ox, oy, 100, 100, (219, 234, 254))
    fill_rect(ox, oy + 80, 100, 20, (147, 197, 253))
    for wx in range(0, 100, 20):
        draw_line(ox + wx, oy + 89, ox + wx + 11, oy + 89, (219, 234, 254), 2)
    draw_line(ox + 6, oy + 24, ox + 25, oy + 19, WHITE, 2)
    draw_line(ox + 62, oy + 14, ox + 82, oy + 10, WHITE, 2)
    navy = (28, 43, 67)
    # Top-down fighter silhouette.
    fill_poly([(ox + 46, oy + 7), (ox + 54, oy + 7), (ox + 57, oy + 65),
               (ox + 50, oy + 86), (ox + 43, oy + 65)], navy)
    fill_poly([(ox + 46, oy + 34), (ox + 7, oy + 59), (ox + 11, oy + 68),
               (ox + 46, oy + 52)], navy)
    fill_poly([(ox + 54, oy + 34), (ox + 93, oy + 59), (ox + 89, oy + 68),
               (ox + 54, oy + 52)], navy)
    fill_poly([(ox + 46, oy + 64), (ox + 33, oy + 82), (ox + 38, oy + 88),
               (ox + 46, oy + 76)], navy)
    fill_poly([(ox + 54, oy + 64), (ox + 67, oy + 82), (ox + 62, oy + 88),
               (ox + 54, oy + 76)], navy)
    fill_poly([(ox + 48, oy + 21), (ox + 52, oy + 21), (ox + 53, oy + 34),
               (ox + 50, oy + 38), (ox + 47, oy + 34)], (147, 197, 253))
    # Impact burst beneath the jet.
    fill_poly(star_polygon(ox + 20, oy + 82, 19, 8, 8), (249, 115, 22))
    fill_poly(star_polygon(ox + 20, oy + 82, 11, 5, 8), (250, 204, 21))
    fill_circle(ox + 20, oy + 82, 4, (185, 28, 28))


def icon_mine(ox, oy):
    fill_rect(ox, oy, 100, 100, (254, 243, 199))
    dark = (74, 44, 23)
    fill_circle(ox + 50, oy + 43, 39, dark)
    fill_rect(ox + 11, oy + 43, 78, 57, dark)
    fill_circle(ox + 50, oy + 43, 29, (254, 243, 199))
    fill_rect(ox + 21, oy + 43, 58, 57, (254, 243, 199))
    # Rails and sleepers.
    draw_line(ox + 27, oy + 100, ox + 38, oy + 74, (120, 53, 15), 4)
    draw_line(ox + 73, oy + 100, ox + 62, oy + 74, (120, 53, 15), 4)
    for yy in (78, 86, 94):
        draw_line(ox + 30, oy + yy, ox + 70, oy + yy, (146, 64, 14), 2)
    # Mine cart.
    fill_poly([(ox + 34, oy + 63), (ox + 66, oy + 63),
               (ox + 62, oy + 84), (ox + 38, oy + 84)], (146, 64, 14))
    fill_rect(ox + 32, oy + 60, 36, 4, (120, 53, 15))
    fill_circle(ox + 42, oy + 88, 8, (31, 41, 55))
    fill_circle(ox + 42, oy + 88, 3, (229, 231, 235))
    fill_circle(ox + 62, oy + 88, 8, (31, 41, 55))
    fill_circle(ox + 62, oy + 88, 3, (229, 231, 235))
    # Rough rocks above the cart lip.
    fill_circle(ox + 41, oy + 58, 6, (120, 113, 108))
    fill_circle(ox + 51, oy + 55, 7, (87, 83, 78))
    fill_circle(ox + 61, oy + 59, 5, (168, 162, 158))


def icon_tunnel(ox, oy):
    fill_rect(ox, oy, 100, 100, (229, 231, 235))
    # Concrete arch.
    fill_circle(ox + 50, oy + 44, 38, (107, 114, 128))
    fill_rect(ox + 12, oy + 44, 76, 56, (107, 114, 128))
    fill_circle(ox + 50, oy + 44, 28, (17, 24, 39))
    fill_rect(ox + 22, oy + 44, 56, 56, (17, 24, 39))
    # Road and centre dashes.
    fill_rect(ox + 23, oy + 78, 54, 22, (31, 41, 55))
    for yy in (82, 90, 98):
        fill_rect(ox + 48, oy + yy, 4, 5, (250, 204, 21))
    # Fire and smoke in the tunnel.
    fill_circle(ox + 37, oy + 24, 8, (75, 85, 99))
    fill_circle(ox + 50, oy + 17, 10, (75, 85, 99))
    fill_circle(ox + 63, oy + 25, 7, (75, 85, 99))
    fill_poly([(ox + 24, oy + 93), (ox + 28, oy + 65), (ox + 35, oy + 80),
               (ox + 40, oy + 57), (ox + 46, oy + 80), (ox + 52, oy + 66),
               (ox + 58, oy + 93)], (249, 115, 22))
    fill_poly([(ox + 30, oy + 93), (ox + 34, oy + 73), (ox + 39, oy + 84),
               (ox + 43, oy + 68), (ox + 49, oy + 93)], (250, 204, 21))
    fill_poly([(ox + 41, oy + 93), (ox + 45, oy + 79), (ox + 49, oy + 87),
               (ox + 53, oy + 76), (ox + 57, oy + 93)], (254, 240, 138))


def icon_whitehouse(ox, oy):
    fill_rect(ox, oy, 100, 100, (219, 234, 254))
    blue = (30, 58, 138)
    # Flag.
    draw_line(ox + 50, oy + 11, ox + 50, oy + 51, blue, 2)
    fill_poly([(ox + 52, oy + 13), (ox + 72, oy + 19), (ox + 52, oy + 25)],
              (185, 28, 28))
    # Pediment.
    fill_poly([(ox + 7, oy + 53), (ox + 50, oy + 29), (ox + 93, oy + 53)], blue)
    fill_poly([(ox + 15, oy + 51), (ox + 50, oy + 34), (ox + 85, oy + 51)], WHITE)
    # Main facade.
    fill_rect(ox + 17, oy + 52, 66, 37, WHITE)
    draw_rect_outline(ox + 17, oy + 52, 66, 37, blue, 2)
    for cx in (25, 39, 53, 67, 81):
        fill_rect(ox + cx, oy + 55, 2, 27, blue)
    for cx in (21, 35, 49, 63, 77):
        fill_rect(ox + cx, oy + 52, 8, 3, (191, 219, 254))
    # Door and steps.
    fill_rect(ox + 46, oy + 69, 8, 20, blue)
    fill_rect(ox + 14, oy + 89, 72, 4, blue)
    fill_rect(ox + 10, oy + 94, 80, 4, blue)


def icon_radiation(ox, oy):
    fill_rect(ox, oy, 100, 100, (254, 240, 138))
    ink = (17, 24, 39)
    fill_circle(ox + 50, oy + 50, 44, ink)
    fill_circle(ox + 50, oy + 50, 41, (254, 240, 138))
    for center in (0, 120, 240):
        fill_wedge(ox + 50, oy + 51, 12, 36, center - 29, center + 29, ink)
    fill_circle(ox + 50, oy + 51, 12, ink)
    fill_circle(ox + 50, oy + 51, 5, (254, 240, 138))


def icon_market(ox, oy):
    fill_rect(ox, oy, 100, 100, (220, 252, 231))
    green = (21, 128, 61)
    cream = (255, 247, 224)
    # Striped awning, built from radial wedges.
    for i in range(5):
        x1 = 8 + i * 17
        x2 = x1 + 17
        color = green if i % 2 == 0 else cream
        fill_poly([(ox + 50, oy + 8), (ox + x1, oy + 33),
                   (ox + x2, oy + 33)], color)
    for i in range(5):
        cx = 12 + i * 19
        color = green if i % 2 == 0 else cream
        fill_circle(ox + cx, oy + 33, 7, color)
    # Poles and table.
    fill_rect(ox + 17, oy + 33, 4, 55, (146, 64, 14))
    fill_rect(ox + 79, oy + 33, 4, 55, (146, 64, 14))
    fill_rect(ox + 11, oy + 63, 78, 8, (146, 64, 14))
    fill_rect(ox + 16, oy + 71, 68, 21, (180, 83, 9))
    # Produce and crates on the stall.
    fill_rect(ox + 23, oy + 49, 17, 13, (249, 115, 22))
    fill_rect(ox + 43, oy + 45, 18, 17, (234, 179, 8))
    fill_rect(ox + 64, oy + 51, 15, 11, (21, 128, 61))
    for px, py in ((27, 50), (35, 50), (47, 46), (55, 46), (68, 52), (75, 52)):
        fill_circle(ox + px, oy + py, 2, cream)
    draw_line(ox + 8, oy + 95, ox + 92, oy + 95, (22, 101, 52), 3)


def icon_mosaic(ox, oy):
    fill_rect(ox, oy, 100, 100, (204, 251, 241))
    tiles = [
        (15, 118, 110), (234, 88, 12), (255, 237, 213), (13, 148, 136),
        (245, 158, 11), (15, 118, 110), (255, 237, 213), (234, 88, 12),
    ]
    # Mosaic field.
    for row in range(4):
        for col in range(4):
            fill_rect(ox + col * 25, oy + row * 25, 24, 24,
                      tiles[(row * 3 + col) % len(tiles)])
    # Eight-point zellige star.
    fill_poly(star_polygon(ox + 50, oy + 50, 39, 17, 8), (69, 26, 3))
    fill_poly(star_polygon(ox + 50, oy + 50, 35, 14, 8), (255, 247, 237))
    fill_circle(ox + 50, oy + 50, 10, (234, 88, 12))
    fill_poly(star_polygon(ox + 50, oy + 50, 6, 2, 8), (15, 118, 110))


def icon_football(ox, oy):
    fill_rect(ox, oy, 100, 100, (224, 242, 254))
    fill_rect(ox, oy + 78, 100, 22, (134, 239, 172))
    draw_line(ox, oy + 78, ox + 100, oy + 78, WHITE, 2)
    draw_line(ox + 50, oy + 78, ox + 50, oy + 100, WHITE, 2)
    fill_circle(ox + 50, oy + 50, 40, (30, 41, 59))
    fill_circle(ox + 50, oy + 50, 36, WHITE)
    ink = (17, 24, 39)
    center = regular_polygon(ox + 50, oy + 50, 12, 5, -90)
    fill_poly(center, ink)
    for i in range(5):
        a = math.radians(-90 + i * 72)
        px = ox + 50 + 26 * math.cos(a)
        py = oy + 50 + 26 * math.sin(a)
        fill_poly(regular_polygon(px, py, 7, 5, -90 + i * 72), ink)
    for i in range(5):
        a = math.radians(-90 + i * 72)
        x1 = ox + 50 + 12 * math.cos(a)
        y1 = oy + 50 + 12 * math.sin(a)
        x2 = ox + 50 + 19 * math.cos(a)
        y2 = oy + 50 + 19 * math.sin(a)
        draw_line(x1, y1, x2, y2, ink, 2)
    fill_circle(ox + 50, oy + 89, 9, (22, 101, 52))


ICONS = {
    "jet": icon_jet,
    "mine": icon_mine,
    "tunnel": icon_tunnel,
    "whitehouse": icon_whitehouse,
    "radiation": icon_radiation,
    "market": icon_market,
    "mosaic": icon_mosaic,
    "football": icon_football,
}


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------

STORIES = [
    {
        "header": "MIDDLE EAST / CONFLICT",
        "accent": (153, 27, 27),
        "icon": "jet",
        "head": ("US F-16 DOWN", "IN HORMUZ"),
        "sub": ("PILOT RESCUED; IRAN SAYS", "FRIENDLY FIRE"),
    },
    {
        "header": "SOUTH ASIA / SECURITY",
        "accent": (180, 83, 9),
        "icon": "mine",
        "head": ("MINE ATTACK", "IN PAKISTAN"),
        "sub": ("FIVE KILLED; FOREIGN", "NATIONALS HELD"),
    },
    {
        "header": "EAST ASIA / DISASTER",
        "accent": (194, 65, 12),
        "icon": "tunnel",
        "head": ("CHINA TUNNEL", "FIRE KILLS 26"),
        "sub": ("HIGHWAY TUNNEL", "FIRE DISASTER"),
    },
    {
        "header": "NORTH AMERICA / POLITICS",
        "accent": (30, 64, 175),
        "icon": "whitehouse",
        "head": ("TRUMP NAMES", "MIKE WALTZ"),
        "sub": ("WHITE HOUSE PRESS", "SECRETARY"),
    },
    {
        "header": "EUROPE / SCIENCE",
        "accent": (109, 40, 217),
        "icon": "radiation",
        "head": ("FIVE DIE AT", "RUSSIAN SITE"),
        "sub": ("NUCLEAR ARMS", "CENTRE"),
    },
    {
        "header": "AFRICA / ECONOMY",
        "accent": (21, 128, 61),
        "icon": "market",
        "head": ("NIGERIA CRISIS", "STREET TRADING"),
        "sub": ("CORPORATE WORKERS", "TURN TO STALLS"),
    },
    {
        "header": "NORTH AFRICA / CULTURE",
        "accent": (15, 118, 110),
        "icon": "mosaic",
        "head": ("ZELLIGE JOINS", "UNESCO LIST"),
        "sub": ("MOSAIC ART REIGNITES", "ALGERIA-MOROCCO TENSIONS"),
    },
    {
        "header": "SPORT / FOOTBALL",
        "accent": (190, 18, 60),
        "icon": "football",
        "head": ("PSG MAKE IT 10", "WINS IN A ROW"),
        "sub": ("VICTORY AT TOULOUSE", "IN LIGUE 1"),
    },
]

TICKER = [
    "CUBA: TRUMP SAYS IT WILL SOON BE FREE // FRANCE HALVES RUSSIAN VISAS",
    "ETHIOPIA REFORM CLEARS PATH TO PRESIDENCY // MI6 CHIEF WARNS ON TECH",
    "BILLIE HOLIDAY PARDONED // PAPUA UNREST: INDEPENDENCE CLAIMS",
]


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

CARD_X = (24, 520)
CARD_TOP = 168
CARD_W = 480
CARD_H = 170
CARD_GAP_Y = 12
HEADER_H = 30
HEAD_SCALE = 4
HEAD_LINE = 34
SUB_SCALE = 2
SUB_LINE = 20
TEXT_X_OFF = 128
TEXT_W = 340
DATE_TEXT = "5 DECEMBER 2026"


def draw_masthead():
    fill_rect(0, 0, W, H, PAPER)
    fill_rect(0, 0, W, 12, RED)
    draw_text(28, 20, "GLOBAL EDITION", 2, MUTED)
    right = "THE DAY IN 8 STORIES"
    draw_text(W - 28 - text_width(right, 2), 20, right, 2, MUTED)

    fill_rect(0, 38, W, 108, NAVY)
    fill_rect(0, 144, W, 2, RED)
    draw_text(28, 64, "WORLD NEWS", 8, WHITE)
    fill_rect(28, 128, 150, 4, GOLD)

    block_x = 600
    block_y = 52
    block_w = 392
    block_h = 80
    fill_rect(block_x, block_y, block_w, block_h, GOLD)
    draw_rect_outline(block_x, block_y, block_w, block_h, INK, 2)
    date_x = block_x + (block_w - text_width(DATE_TEXT, 4)) // 2
    draw_text(date_x, 64, DATE_TEXT, 4, INK)
    weekday = "SATURDAY"
    draw_text(block_x + (block_w - text_width(weekday, 2)) // 2, 103, weekday, 2, NAVY)

    fill_rect(24, 154, W - 48, 2, INK)
    fill_rect(24, 159, W - 48, 1, INK)


def draw_story_card(x, y, story):
    fill_rect(x + 5, y + 5, CARD_W, CARD_H, SHADOW)
    fill_rect(x, y, CARD_W, CARD_H, CARD)
    draw_rect_outline(x, y, CARD_W, CARD_H, INK, 2)

    accent = story["accent"]
    fill_rect(x + 2, y + 2, CARD_W - 4, HEADER_H - 4, accent)
    fill_rect(x + 2, y + HEADER_H - 4, CARD_W - 4, 2, blend(accent, INK, 0.35))
    require_fit(story["header"], 2, CARD_W - 32, "card header")
    draw_text(x + 12, y + 8, story["header"], 2, WHITE)

    ox = x + 14
    oy = y + 44
    ICONS[story["icon"]](ox, oy)

    tx = x + TEXT_X_OFF
    ty = y + 44
    if len(story["head"]) != 2 or len(story["sub"]) != 2:
        raise ValueError("each story needs two headline and two sub lines")
    for line in story["head"]:
        require_fit(line, HEAD_SCALE, TEXT_W, "headline")
        draw_text(tx, ty, line, HEAD_SCALE, INK)
        ty += HEAD_LINE
    ty += 8
    for line in story["sub"]:
        require_fit(line, SUB_SCALE, TEXT_W, "sub-line")
        draw_text(tx, ty, line, SUB_SCALE, SUB)
        ty += SUB_LINE
    if ty > y + CARD_H - 8:
        raise ValueError("card text overflows: %r" % story["header"])


def draw_ticker():
    y = 896
    h = 104
    fill_rect(24, y, W - 48, h, NAVY)
    fill_rect(24, y, W - 48, 4, RED)
    draw_text(40, y + 12, "MORE HEADLINES", 2, GOLD)
    ty = y + 38
    inner = W - 48 - 32
    for line in TICKER:
        require_fit(line, 2, inner, "ticker")
        draw_text(40, ty, line, 2, WHITE)
        ty += 22
    if (ty - 22) + 14 > y + h - 4:
        raise ValueError("ticker overflows")


def render():
    draw_masthead()
    for index, story in enumerate(STORIES):
        row = index // 2
        col = index % 2
        draw_story_card(CARD_X[col], CARD_TOP + row * (CARD_H + CARD_GAP_Y), story)
    draw_ticker()


# ---------------------------------------------------------------------------
# PNG writer
# ---------------------------------------------------------------------------

def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(IMG[y * stride:(y + 1) * stride])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", compressed)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    render()
    out_dir = os.environ.get("OUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, OUT_NAME))


if __name__ == "__main__":
    main()
