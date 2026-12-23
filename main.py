# SPDX-License-Identifier: MIT
"""Caught Red-Pawed: a guilty dog beside the ruined Christmas dinner.

Pure-standard-library illustration. Everything is drawn with a small
supersampling rasteriser (2x) written for this entry: gradient ellipses,
scanline polygons, capsules, fur/needle strokes and a hand-made 5x7 font,
then box-downsampled to 1024x1024 and encoded as PNG with zlib+struct.
Writes /output/entry.png (OUTPUT_DIR may override the directory locally).
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor for anti-aliasing
RW, RH = W * SS, H * SS
pix = bytearray(RW * RH * 3)
rng = random.Random(20261225)


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def blend(x, y, c, alpha=1.0):
    if 0 <= x < RW and 0 <= y < RH:
        i = (y * RW + x) * 3
        if alpha >= 1.0:
            pix[i], pix[i + 1], pix[i + 2] = c
        elif alpha > 0:
            pix[i] = int(pix[i] + (c[0] - pix[i]) * alpha)
            pix[i + 1] = int(pix[i + 1] + (c[1] - pix[i + 1]) * alpha)
            pix[i + 2] = int(pix[i + 2] + (c[2] - pix[i + 2]) * alpha)


def rect(x0, y0, x1, y1, c, alpha=1.0):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(RW, x1), min(RH, y1)
    if alpha >= 1.0:
        row = bytes(c) * max(0, x1 - x0)
        for y in range(y0, y1):
            i = (y * RW + x0) * 3
            pix[i:i + len(row)] = row
    else:
        for y in range(y0, y1):
            for x in range(x0, x1):
                blend(x, y, c, alpha)


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical gradient rectangle, filled a scanline at a time."""
    for yy in range(int(y0), int(y1)):
        t = (yy - y0) / max(1.0, y1 - y0)
        rect(x0, yy, x1, yy + 1, mix(top, bottom, t))


def ellipse(cx, cy, rx, ry, c, alpha=1.0, edge=None, lx=-0.35, ly=-0.45):
    """Ellipse; if edge is given, shade from c near the light to edge."""
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS) + 1
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS) + 1
    for y in range(max(0, y0), min(RH, y1)):
        ny = (y / SS - cy) / ry
        if abs(ny) > 1:
            continue
        span = rx * math.sqrt(1 - ny * ny)
        xa, xb = int((cx - span) * SS), int((cx + span) * SS)
        if edge is None and alpha >= 1.0:
            row = bytes(c) * max(0, xb - xa)
            i = (y * RW + max(0, xa)) * 3
            pix[i:i + len(row)] = row
        else:
            for x in range(max(0, xa), min(RW, xb)):
                nx = (x / SS - cx) / rx
                col = c
                if edge is not None:
                    d = math.hypot(nx - lx, ny - ly) / 1.55
                    col = mix(c, edge, min(1.0, d))
                blend(x, y, col, alpha)


def ring(cx, cy, rx, ry, thick, c, alpha=1.0):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS) + 1
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS) + 1
    irx, iry = max(1, rx - thick), max(1, ry - thick)
    for y in range(max(0, y0), min(RH, y1)):
        for x in range(max(0, x0), min(RW, x1)):
            nx, ny = (x / SS - cx) / rx, (y / SS - cy) / ry
            if nx * nx + ny * ny <= 1:
                ix, iy = (x / SS - cx) / irx, (y / SS - cy) / iry
                if ix * ix + iy * iy >= 1:
                    blend(x, y, c, alpha)


def poly(points, c, alpha=1.0, bottom=None):
    """Scanline polygon fill; optional vertical gradient to bottom."""
    ys = [p[1] for p in points]
    ylo, yhi = int(min(ys)), int(max(ys)) + 1
    n = len(points)
    for yy in range(ylo, yhi):
        yc = yy + 0.5
        nodes = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                nodes.append(x1 + (yc - y1) / (y2 - y1) * (x2 - x1))
        nodes.sort()
        col = c if bottom is None else mix(c, bottom, (yy - ylo) / max(1, yhi - ylo))
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], yy, nodes[i + 1], yy + 1, col, alpha)


def capsule(x1, y1, x2, y2, r, c, alpha=1.0):
    """Thick round-capped line segment."""
    x0 = int((min(x1, x2) - r) * SS)
    x3 = int((max(x1, x2) + r) * SS) + 1
    y0 = int((min(y1, y2) - r) * SS)
    y3 = int((max(y1, y2) + r) * SS) + 1
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, y0), min(RH, y3)):
        py = y / SS
        for x in range(max(0, x0), min(RW, x3)):
            px = x / SS
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length2))
            if math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)) <= r:
                blend(x, y, c, alpha)


def path(points, r, c, alpha=1.0):
    for a, b in zip(points, points[1:]):
        capsule(a[0], a[1], b[0], b[1], r, c, alpha)


def arc(cx, cy, rx, ry, a0, a1, r, c, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    path(pts, r, c, alpha)


def blob_chain(points, r0, r1, c, edge=None):
    """Tapered organic shape (ear, tail) from circles along a curve."""
    n = len(points)
    for i, (x, y) in enumerate(points):
        r = r0 + (r1 - r0) * i / max(1, n - 1)
        ellipse(x, y, r, r * 1.12, c, edge=edge)


def curve(p0, p1, p2, steps=26):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / steps for i in range(steps + 1))]


def star(cx, cy, r, c):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(pts, c)


def splat(cx, cy, r, c, alpha=1.0, seed=1):
    r2 = random.Random(seed)
    for _ in range(16):
        ang, dist = r2.uniform(0, 6.283), r2.uniform(0, r * 0.75)
        rr = r * r2.uniform(0.22, 0.55)
        ellipse(cx + dist * math.cos(ang), cy + dist * math.sin(ang) * 0.55,
                rr, rr * 0.55, c, alpha=alpha)
    ellipse(cx, cy, r * 0.72, r * 0.42, c, alpha=alpha)


def pawprint(cx, cy, s, ang, c, alpha=0.9):
    ca, sa = math.cos(ang), math.sin(ang)

    def place(dx, dy, rx, ry):
        ellipse(cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s,
                rx * s, ry * s, c, alpha=alpha)
    place(0, 8, 15, 12)
    for dx, dy in ((-17, -8), (-6, -15), (6, -15), (17, -8)):
        place(dx, dy, 6.5, 8.5)


FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ' ': ("00000",) * 7,
}


def text(s, cx, cy, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x + gx * scale, cy + gy * scale,
                         x + (gx + 1) * scale, cy + (gy + 1) * scale, c)
        x += 6 * scale


# ---------------------------------------------------------------- palette
INK = (58, 32, 24)
WALL_T, WALL_B = (122, 44, 48), (84, 30, 38)
CREAM = (250, 238, 214)
GOLD = (244, 183, 64)
RED = (196, 38, 44)
DEEP_RED = (140, 24, 34)
GREEN_D, GREEN_M, GREEN_L = (24, 78, 52), (34, 110, 66), (64, 150, 88)
FUR_L, FUR, FUR_D, FUR_X = (232, 176, 104), (204, 138, 72), (156, 96, 48), (112, 64, 34)
BELLY = (248, 226, 188)
BONE = (246, 240, 224)


def room():
    vgrad(0, 0, W, 724, WALL_T, WALL_B)
    # subtle wallpaper stripes + dots
    for x in range(24, W, 72):
        rect(x, 0, x + 14, 724, (255, 210, 180), alpha=0.05)
    for y in range(40, 700, 64):
        for x in range(40 + (y // 64 % 2) * 36, W, 72):
            ellipse(x, y, 4, 4, (255, 214, 170), alpha=0.10)
    # wainscot
    rect(0, 646, W, 724, (96, 52, 40))
    rect(0, 646, W, 658, (140, 84, 58))
    for x in range(30, W - 60, 128):
        rect(x, 668, x + 92, 710, (80, 42, 34))
        rect(x + 5, 673, x + 87, 705, (104, 58, 44))
    # wooden floor with perspective planks
    vgrad(0, 724, W, H, (146, 92, 54), (94, 56, 32))
    for i, y in enumerate((752, 792, 842, 902, 972)):
        rect(0, y, W, y + 4, (70, 40, 24), alpha=0.55)
    for x in range(-300, 1400, 150):
        capsule(x, 724, x + (x - 512) * 0.55, 1024, 2.2, (70, 40, 24), alpha=0.45)
    for _ in range(240):  # grain flecks
        x, y = rng.uniform(0, W), rng.uniform(730, 1018)
        capsule(x, y, x + rng.uniform(14, 52), y + rng.uniform(-2, 2), 1.4,
                (255, 205, 150) if rng.random() < 0.5 else (60, 34, 20), alpha=0.16)
    # big rug under table and dog
    ellipse(540, 922, 470, 96, (128, 30, 40))
    ellipse(540, 922, 438, 82, (158, 42, 48))
    ring(540, 922, 398, 68, 5, GOLD, alpha=0.55)
    ring(540, 922, 330, 50, 4, CREAM, alpha=0.4)
    for x in range(190, 920, 62):
        star(x, 922 + (18 if (x // 62) % 2 else -18), 9, GOLD)
    # crooked framed picture (the chaos reached the walls)
    poly([(392, 118), (548, 96), (566, 238), (410, 262)], (92, 58, 34))
    poly([(408, 132), (534, 114), (548, 224), (422, 244)], (196, 216, 222))
    poly([(422, 244), (470, 168), (506, 210), (528, 182), (548, 224)], (90, 128, 110))
    ellipse(452, 148, 17, 17, (250, 220, 130))
    capsule(392, 118, 566, 238, 2, (60, 36, 20), alpha=0.5)


def garland_and_lights():
    # swagged garland across the top with glowing bulbs
    for (x0, x1) in ((0, 350), (350, 700), (700, 1024)):
        pts = curve((x0, 6), ((x0 + x1) / 2, 108), (x1, 6), 40)
        path(pts, 13, GREEN_D)
        path([(x, y - 5) for x, y in pts], 8, GREEN_M)
        for i, (x, y) in enumerate(pts[::3]):
            capsule(x, y, x + rng.uniform(-16, 16), y + rng.uniform(8, 22), 2.4, GREEN_L, alpha=0.8)
            if i % 2 == 0:
                col = [(255, 92, 84), GOLD, (110, 210, 255), (140, 255, 170)][i % 4]
                ellipse(x, y + 16, 17, 17, col, alpha=0.20)
                ellipse(x, y + 16, 6.5, 8.5, col)
                ellipse(x - 2, y + 12, 2.2, 3, (255, 255, 255))


def tree():
    ellipse(178, 812, 168, 30, (0, 0, 0), alpha=0.28)
    rect(158, 716, 200, 792, (96, 58, 34))
    poly([(112, 792), (246, 792), (228, 748), (130, 748)], RED, bottom=DEEP_RED)
    rect(112, 748, 246, 762, GOLD)
    layers = [(178, 122, 74, 302), (178, 222, 116, 438), (178, 344, 152, 578),
              (178, 474, 186, 706), (178, 600, 208, 796)]
    for cx, top, half, bot in layers:
        pts = [(cx, top)]
        steps = 7
        for i in range(1, steps + 1):      # jagged right edge
            t = i / steps
            pts.append((cx + half * t - (16 if i % 2 else 0), top + (bot - top) * t))
        pts.append((cx, bot - 26))
        for i in range(steps, 0, -1):      # jagged left edge
            t = i / steps
            pts.append((cx - half * t + (16 if i % 2 else 0), top + (bot - top) * t))
        poly(pts, GREEN_M, bottom=GREEN_D)
        for _ in range(130):               # needle strokes
            t = rng.random()
            y = top + (bot - top) * t
            x = cx + rng.uniform(-1, 1) * half * t * 0.94
            capsule(x, y, x + rng.uniform(-13, 13), y + rng.uniform(7, 18), 2.0,
                    GREEN_L if rng.random() < 0.45 else GREEN_D, alpha=0.65)
    # tinsel garlands hugging each tier (shallow swags, not bananas)
    for cy, rx in ((268, 62), (404, 100), (544, 136), (676, 168), (766, 190)):
        arc(178, cy - 30, rx, 34, 0.35, math.pi - 0.35, 4.0, GOLD, alpha=0.9)
        arc(178, cy - 25, rx, 34, 0.35, math.pi - 0.35, 1.8, (255, 230, 160), alpha=0.9)
    # ornaments with highlights
    cols = [RED, GOLD, (86, 160, 230), (240, 130, 190), (250, 240, 220)]
    spots = [(150, 220), (205, 268), (128, 330), (228, 372), (168, 420), (96, 478),
             (262, 500), (150, 548), (232, 590), (84, 630), (300, 664), (176, 686),
             (110, 716), (262, 726), (196, 330), (120, 580)]
    for i, (x, y) in enumerate(spots):
        c = cols[i % len(cols)]
        ellipse(x, y, 17, 17, c, edge=shade(c, 0.55))
        ellipse(x - 6, y - 7, 5, 6, (255, 255, 255), alpha=0.85)
        rect(x - 4, y - 23, x + 4, y - 15, GOLD)
    # star with glow
    ellipse(178, 96, 56, 56, GOLD, alpha=0.22)
    star(178, 96, 40, GOLD)
    star(178, 96, 27, (255, 226, 140))
    # presents, one already torn open
    gift(66, 806, 104, 74, (44, 110, 140), GOLD)
    gift(258, 822, 116, 82, RED, CREAM)
    gift(150, 862, 92, 62, (88, 58, 140), GOLD)
    poly([(258, 822), (318, 782), (352, 806), (300, 838)], (240, 120, 128))  # torn lid
    path(curve((316, 820), (380, 858), (430, 838), 24), 5, CREAM)           # escaped ribbon


def gift(x, y, w, h, c, ribbon):
    rect(x, y, x + w, y + h, shade(c, 0.82))
    rect(x, y, x + w, y + 16, c)
    rect(x + w / 2 - 8, y, x + w / 2 + 8, y + h, ribbon)
    rect(x, y + h / 2 - 6, x + w, y + h / 2 + 6, ribbon, alpha=0.85)
    ellipse(x + w / 2 - 17, y - 8, 17, 10, ribbon)
    ellipse(x + w / 2 + 17, y - 8, 17, 10, ribbon)


def overturned_chair():
    # chair on its back, legs in the air, left of the table
    ellipse(300, 918, 120, 22, (0, 0, 0), alpha=0.25)
    wood, wood_d = (120, 74, 42), (88, 52, 30)
    poly([(216, 872), (372, 838), (392, 892), (238, 928)], wood, bottom=wood_d)
    for x, y, x2, y2 in ((238, 880, 196, 766), (282, 868, 252, 748),
                         (338, 856, 330, 738), (378, 848, 392, 742)):
        capsule(x, y, x2, y2, 11, wood)
        capsule(x, y, x2, y2, 5, shade(wood, 1.25))
        ellipse(x2, y2, 13, 10, wood_d)
    capsule(214, 806, 386, 792, 7, wood_d)
    capsule(230, 842, 388, 830, 7, wood_d)
    # a cracker / party hat that landed on a chair leg
    poly([(316, 738), (352, 738), (334, 686)], GOLD, bottom=(214, 140, 40))
    ellipse(334, 682, 10, 10, RED)


def table_and_ruin():
    ellipse(478, 908, 300, 34, (0, 0, 0), alpha=0.26)
    # legs
    for x in (300, 640):
        poly([(x, 646), (x + 34, 646), (x + 26, 902), (x - 4, 902)], (92, 56, 34),
             bottom=(64, 38, 24))
    capsule(306, 836, 668, 836, 9, (76, 46, 28))
    # tablecloth dragged half off, hanging skewed to the right
    poly([(238, 596), (716, 572), (764, 700), (700, 806), (612, 700),
          (520, 782), (430, 692), (330, 760), (262, 700)], CREAM, bottom=(216, 196, 168))
    poly([(238, 596), (716, 572), (764, 700), (700, 806), (612, 700),
          (520, 782), (430, 692), (330, 760), (262, 700)], (0, 0, 0), alpha=0.0)
    for i in range(9):  # red checks showing on the cloth edge
        x = 286 + i * 52
        rect(x, 636 + (i % 2) * 26, x + 24, 660 + (i % 2) * 26, RED, alpha=0.35)
    # tabletop
    poly([(226, 600), (724, 574), (764, 626), (262, 656)], (150, 96, 58), bottom=(112, 68, 40))
    poly([(226, 600), (724, 574), (740, 596), (246, 624)], (186, 128, 80))
    # gravy + cranberry spills running off the edge
    splat(560, 612, 74, (122, 74, 36), seed=7)
    splat(392, 626, 52, (158, 24, 40), seed=11)
    for x, ln in ((548, 96), (586, 64), (398, 80)):
        capsule(x, 628, x + 4, 628 + ln, 7, (122, 74, 36) if x > 450 else (158, 24, 40))
        ellipse(x + 4, 632 + ln, 9, 12, (122, 74, 36) if x > 450 else (158, 24, 40))
    # plates: one flipped, one sliding off, peas everywhere
    plate(318, 596, 62, 20, tilt=0)
    ellipse(318, 590, 44, 14, (238, 232, 220))
    splat(318, 590, 34, (246, 240, 214), seed=3)          # mashed potato
    plate(676, 600, 58, 19, tilt=1)
    ellipse(676, 594, 38, 12, (200, 60, 52), alpha=0.8)
    for _ in range(46):
        x, y = rng.uniform(262, 724), rng.uniform(578, 640)
        ellipse(x, y, 6, 5.4, (86, 168, 74), edge=(44, 104, 44))
    for _ in range(14):  # carrot coins
        x, y = rng.uniform(280, 710), rng.uniform(582, 636)
        ellipse(x, y, 9, 5, (238, 128, 44), edge=(190, 88, 28))
    # sprouts that escaped (nobody mourns them)
    for x, y in ((452, 646), (700, 660), (356, 668), (610, 690)):
        ellipse(x, y, 13, 12, (96, 158, 78), edge=(52, 104, 48))
        arc(x, y, 8, 7, 0.4, 2.6, 2, (52, 104, 48))
    # fallen candlestick + extinguished candle, smoke curl
    capsule(286, 618, 352, 634, 8, GOLD)
    capsule(340, 632, 404, 622, 11, CREAM)
    ellipse(408, 621, 7, 7, (70, 60, 58))
    path(curve((412, 612), (436, 576), (414, 540), 24), 3.4, (220, 220, 228), alpha=0.55)
    path(curve((420, 606), (452, 566), (438, 528), 24), 2.6, (220, 220, 228), alpha=0.4)
    # tipped wine bottle, red puddle
    splat(648, 640, 56, (128, 18, 36), seed=19)
    capsule(596, 616, 668, 640, 21, (30, 84, 54))
    capsule(660, 638, 706, 650, 9, (30, 84, 54))
    rect(622, 606, 650, 636, CREAM)
    ellipse(712, 652, 8, 6, (160, 110, 70))
    # gravy boat on its side
    ellipse(452, 640, 40, 18, (238, 240, 246), edge=(176, 184, 200))
    splat(492, 648, 30, (122, 74, 36), seed=23)
    turkey_carcass()


def plate(cx, cy, rx, ry, tilt=0):
    ellipse(cx, cy + 5, rx, ry, (0, 0, 0), alpha=0.18)
    ellipse(cx, cy, rx, ry, (244, 246, 250), edge=(184, 192, 208))
    ring(cx, cy, rx - 3, ry - 2, 3, GOLD, alpha=0.8)


def turkey_carcass():
    # the centrepiece: picked-clean skeleton on a silver platter
    ellipse(492, 606, 168, 40, (0, 0, 0), alpha=0.2)
    ellipse(492, 596, 172, 42, (206, 214, 226), edge=(140, 152, 172))
    ellipse(492, 590, 148, 34, (232, 238, 248), edge=(172, 184, 204))
    for x in range(356, 636, 28):  # platter rim beads
        ellipse(x, 596 + 30 * math.sin((x - 356) / 280 * math.pi), 5, 4, (150, 162, 182))
    # remaining browned meat patches under the ribs
    ellipse(492, 556, 118, 52, (168, 102, 52), edge=(116, 64, 32))
    ellipse(440, 540, 62, 36, (196, 128, 66), edge=(140, 84, 40))
    ellipse(552, 544, 56, 34, (186, 116, 58), edge=(128, 74, 36))
    # rib cage: separate diagonal ribs over dark meat, gaps between them
    for i in range(6):
        x = 430 + i * 28
        drop = 54 - abs(i - 2.5) * 6
        path(curve((x, 518), (x - 24, 518 + drop * 0.55), (x - 6, 518 + drop), 18),
             5, BONE)
    capsule(408, 516, 580, 516, 6, (232, 222, 198))   # spine
    for x in range(420, 578, 26):
        ellipse(x, 514, 8, 7, BONE)
    # wishbone, pulled and wished upon (small, on the platter)
    path(curve((492, 592), (478, 566), (466, 558), 12), 5, BONE)
    path(curve((492, 592), (506, 566), (518, 558), 12), 5, BONE)
    # drumstick bones crossed like pirate flags
    for (x1, y1, x2, y2) in ((388, 566, 330, 500), (598, 566, 656, 500)):
        capsule(x1, y1, x2, y2, 9, BONE)
        ellipse(x2 - 8, y2 - 4, 13, 12, BONE)
        ellipse(x2 + 9, y2 + 3, 13, 12, BONE)
        ellipse(x1, y1, 20, 16, (150, 88, 44), edge=(104, 56, 28))  # last scraps
    # paper frills + holly garnish, still festive
    for x, y in ((330, 496), (656, 496)):
        poly([(x - 16, y + 6), (x + 16, y + 6), (x + 8, y - 20), (x - 8, y - 20)], CREAM)
    for x, y in ((404, 592), (580, 592), (492, 606)):
        ellipse(x - 12, y, 15, 7, GREEN_M)
        ellipse(x + 12, y, 15, 7, GREEN_M)
        ellipse(x, y - 4, 7, 7, RED)
        ellipse(x - 2, y - 7, 2.4, 2.4, (255, 255, 255))
    # steam of a dinner that was, until recently, dinner (S-curves)
    for x in (448, 502, 552):
        pts = curve((x, 456), (x - 20, 424), (x, 398), 14) + \
            curve((x, 398), (x + 20, 372), (x + 2, 344), 14)[1:]
        path(pts, 3.6, (255, 250, 240), alpha=0.38)


def floor_mess():
    # smashed plate shards, peas, a lone sprout rolling away
    for (x, y, a) in ((430, 952, 0.4), (492, 972, 2.2), (556, 946, 4.0), (382, 928, 5.2)):
        poly([(x, y), (x + 44 * math.cos(a), y + 16 * math.sin(a)),
              (x + 18 * math.cos(a + 1.2), y + 22 * math.sin(a + 1.2))],
             (240, 244, 250), bottom=(190, 198, 214))
    for _ in range(30):
        ellipse(rng.uniform(300, 760), rng.uniform(884, 992), 6, 5.4,
                (86, 168, 74), edge=(44, 104, 44))
    splat(612, 930, 46, (246, 240, 214), seed=31)     # mashed potato, floor edition
    splat(352, 884, 40, (158, 24, 40), seed=37)       # cranberry
    ellipse(736, 962, 15, 14, (96, 158, 78), edge=(52, 104, 48))
    # the incriminating red paw-print trail: table -> dog
    trail = [(470, 872, 0.5), (548, 900, 0.9), (622, 884, 0.4),
             (692, 916, 0.8), (756, 896, 0.3)]
    for i, (x, y, a) in enumerate(trail):
        pawprint(x, y, 1.2 - i * 0.06, a, (224, 52, 66), alpha=0.95 - i * 0.08)
    pawprint(430, 828, 0.8, 0.2, (168, 26, 42), alpha=0.55)   # one on the cloth route


def dog():
    cx = 796
    ellipse(cx + 6, 964, 212, 40, (0, 0, 0), alpha=0.3)
    # tail wagging innocently (too innocently) behind the body
    for k, alpha in enumerate((0.35, 0.6, 1.0)):
        pts = curve((cx + 150, 856), (cx + 238, 800 - k * 26), (cx + 196, 700 - k * 30), 24)
        path(pts, 21 - k * 3, FUR_D, alpha=alpha)
    ellipse(cx + 196, 668, 30, 36, FUR, edge=FUR_D)
    # haunches + sitting body
    ellipse(cx - 128, 858, 86, 108, FUR, edge=FUR_D)
    ellipse(cx + 132, 858, 86, 108, FUR, edge=FUR_D)
    ellipse(cx, 742, 168, 226, FUR_L, edge=FUR_D)
    ellipse(cx, 792, 112, 158, BELLY, edge=(224, 192, 148))
    # round post-dinner belly button + gravy drip on the chest
    ellipse(cx, 846, 7, 6, FUR_D, alpha=0.7)
    capsule(cx - 30, 636, cx - 24, 706, 8, (122, 74, 36))
    ellipse(cx - 23, 712, 11, 14, (122, 74, 36))
    splat(cx + 44, 668, 26, (158, 24, 40), seed=41)
    # hind paws splayed, cranberry between the toes
    for sx in (-1, 1):
        ellipse(cx + sx * 152, 948, 62, 34, FUR, edge=FUR_D)
        for t in (-26, 0, 26):
            capsule(cx + sx * 152 + t, 928, cx + sx * 152 + t, 950, 3.4, FUR_X)
        ellipse(cx + sx * 152, 940, 17, 12, (206, 120, 110), alpha=0.85)
    # front leg planted, trying to look casual
    capsule(cx + 84, 700, cx + 96, 922, 40, FUR)
    capsule(cx + 72, 706, cx + 84, 916, 15, FUR_L, alpha=0.8)
    ellipse(cx + 100, 940, 52, 30, FUR, edge=FUR_D)
    for t in (-22, 0, 22):
        capsule(cx + 100 + t, 922, cx + 100 + t, 944, 3.4, FUR_X)
    # THE raised paw: literally red, held up in surrender / denial
    capsule(cx - 118, 692, cx - 214, 578, 38, FUR)
    capsule(cx - 132, 686, cx - 222, 586, 14, FUR_L, alpha=0.8)
    ellipse(cx - 234, 542, 58, 68, FUR, edge=FUR_D)             # paw back
    ellipse(cx - 234, 556, 42, 48, (214, 92, 92), edge=(168, 40, 52))  # cranberry palm
    ellipse(cx - 234, 576, 22, 18, (238, 140, 138))             # main pad
    for dx, dy in ((-32, 518), (-11, 505), (11, 505), (32, 518)):
        ellipse(cx - 234 + dx, dy, 12.5, 15.5, (238, 140, 138))
        ellipse(cx - 234 + dx, dy - 17, 8.5, 10.5, FUR_L)       # toes above pads
    splat(cx - 270, 596, 22, (168, 26, 42), seed=43)            # dripping evidence
    capsule(cx - 260, 606, cx - 256, 654, 5, (168, 26, 42))
    ellipse(cx - 255, 660, 8, 11, (168, 26, 42))
    # drumstick hidden behind the back, peeking out (he forgot)
    capsule(cx + 168, 640, cx + 224, 566, 10, BONE)
    ellipse(cx + 228, 556, 17, 16, BONE)
    ellipse(cx + 210, 544, 16, 15, BONE)
    ellipse(cx + 162, 652, 40, 34, (176, 106, 54), edge=(122, 68, 34))
    arc(cx + 162, 652, 30, 24, 3.4, 5.6, 5, (214, 148, 84))
    # collar + bell
    arc(cx, 540, 128, 92, 0.35, math.pi - 0.35, 17, RED)
    arc(cx, 540, 128, 92, 0.35, math.pi - 0.35, 6, (232, 84, 88))
    ellipse(cx, 640, 24, 24, GOLD, edge=(186, 128, 36))
    capsule(cx - 14, 652, cx + 14, 652, 4, (140, 96, 28))
    ellipse(cx, 660, 5, 5, (120, 80, 24))
    ellipse(cx - 8, 630, 6, 6, (255, 246, 210))
    head(cx)
    fur_strokes(cx)


def head(cx):
    cy = 404
    # floppy ears, pinned back in guilt
    blob_chain(curve((cx - 118, cy - 108), (cx - 196, cy - 30), (cx - 172, cy + 128), 22),
               52, 40, FUR_D, edge=FUR_X)
    blob_chain(curve((cx + 118, cy - 108), (cx + 198, cy - 26), (cx + 176, cy + 132), 22),
               52, 40, FUR_D, edge=FUR_X)
    for sx in (-1, 1):  # inner ear
        blob_chain(curve((cx + sx * 138, cy - 66), (cx + sx * 176, cy + 6),
                         (cx + sx * 160, cy + 104), 18), 26, 20, (196, 128, 104),
                   edge=(160, 92, 74))
    # skull + cheeks
    ellipse(cx, cy, 158, 148, FUR_L, edge=FUR_D)
    ellipse(cx - 96, cy + 62, 66, 58, FUR, edge=FUR_D)
    ellipse(cx + 96, cy + 62, 66, 58, FUR, edge=FUR_D)
    ellipse(cx, cy - 96, 96, 62, FUR_L, edge=FUR)      # forehead dome
    # muzzle
    ellipse(cx, cy + 78, 92, 68, BELLY, edge=(222, 190, 146))
    ellipse(cx, cy + 44, 46, 34, (252, 238, 214), edge=(228, 200, 158))
    # nose, with gravy on it
    ellipse(cx, cy + 34, 34, 25, (52, 34, 36), edge=(24, 16, 20))
    ellipse(cx - 12, cy + 24, 11, 7, (255, 255, 255), alpha=0.75)
    splat(cx + 26, cy + 52, 17, (122, 74, 36), seed=47)
    capsule(cx + 30, cy + 58, cx + 34, cy + 96, 5, (122, 74, 36))
    # wobbly guilty mouth + one innocent tooth
    path(curve((cx - 52, cy + 108), (cx - 26, cy + 96), (cx, cy + 106), 14), 4.6, INK)
    path(curve((cx, cy + 106), (cx + 28, cy + 118), (cx + 54, cy + 102), 14), 4.6, INK)
    poly([(cx + 18, cy + 112), (cx + 32, cy + 111), (cx + 25, cy + 126)], (255, 255, 255))
    capsule(cx, cy + 58, cx, cy + 104, 4, INK, alpha=0.65)
    # cranberry smear across one cheek, like lipstick
    splat(cx - 104, cy + 74, 26, (168, 26, 42), seed=53)
    # HUGE side-eye: pupils slid hard toward the turkey / away from blame
    for sx in (-1, 1):
        ex = cx + sx * 66
        ellipse(ex, cy - 26, 41, 47, (255, 255, 255), edge=(206, 196, 186))
        ellipse(ex - 17, cy - 34, 19, 23, (84, 50, 28))          # iris, looking left-up
        ellipse(ex - 18, cy - 35, 10.5, 13, (26, 18, 16))        # pupil
        ellipse(ex - 24, cy - 46, 5.5, 6.5, (255, 255, 255))
        ellipse(ex - 9, cy - 22, 3, 3.6, (255, 255, 255), alpha=0.9)
        arc(ex, cy - 26, 41, 47, math.pi * 1.08, math.pi * 1.92, 5, INK)  # upper lid line
        # raised, worried eyebrow, held high above the eye (not angry)
        path(curve((ex - 34, cy - 112), (ex - 2, cy - 134), (ex + 34, cy - 118), 16),
             6.5, FUR_X)
        path(curve((ex - 34, cy - 116), (ex - 2, cy - 138), (ex + 34, cy - 122), 16),
             2.8, FUR_D)
    # forehead worry wrinkles
    for dy, wdt in ((-148, 52), (-132, 66)):
        arc(cx, cy + dy + 40, wdt, 34, math.pi * 1.18, math.pi * 1.82, 3.6, FUR_D, alpha=0.75)
    # sweat drops of a dog who has been FOUND OUT
    for x, y, s in ((cx - 168, cy - 96, 1.0), (cx + 176, cy - 70, 0.8), (cx - 152, cy - 150, 0.7)):
        poly([(x, y - 22 * s), (x + 13 * s, y + 8 * s), (x - 13 * s, y + 8 * s)],
             (140, 210, 250))
        ellipse(x, y + 10 * s, 13 * s, 12 * s, (140, 210, 250), edge=(96, 168, 222))
        ellipse(x - 4 * s, y + 4 * s, 3.6 * s, 5 * s, (255, 255, 255))
    santa_hat(cx, cy)


def santa_hat(cx, cy):
    # hat knocked sideways, pompom flopped over one ear
    poly([(cx - 128, cy - 104), (cx + 96, cy - 150), (cx + 196, cy - 196),
          (cx + 214, cy - 128), (cx + 120, cy - 96), (cx - 60, cy - 66)],
         RED, bottom=DEEP_RED)
    poly([(cx - 128, cy - 104), (cx + 20, cy - 132), (cx - 20, cy - 76), (cx - 96, cy - 72)],
         (232, 84, 88), alpha=0.75)
    # fluffy trim band, tilted
    path(curve((cx - 140, cy - 92), (cx - 10, cy - 140), (cx + 128, cy - 122), 28),
         27, (252, 250, 246))
    for i in range(15):
        t = i / 14
        x = cx - 140 + 268 * t
        y = cy - 92 - 48 * math.sin(t * math.pi) - 26 * t + rng.uniform(-5, 5)
        ellipse(x, y, rng.uniform(17, 25), rng.uniform(15, 21), (255, 255, 252),
                edge=(214, 214, 226))
    # pompom
    for dx, dy, r in ((0, 0, 34), (-24, 12, 24), (24, 10, 25), (-8, -22, 24), (14, -18, 22)):
        ellipse(cx + 212 + dx, cy - 150 + dy, r, r * 0.92, (255, 255, 252),
                edge=(208, 208, 222))
    # a sprig of holly stuck in the hat (he was IN the decorations too)
    ellipse(cx - 96, cy - 128, 22, 10, GREEN_M)
    ellipse(cx - 74, cy - 140, 20, 9, GREEN_L)
    ellipse(cx - 84, cy - 122, 8, 8, RED)
    ellipse(cx - 70, cy - 130, 7, 7, RED)


def fur_strokes(cx):
    # short directional strokes for a painted-fur feel
    zones = [(cx, 742, 158, 214), (cx, 404, 146, 136)]
    for zx, zy, rx, ry in zones:
        for _ in range(210):
            ang, dist = rng.uniform(0, 6.283), math.sqrt(rng.random())
            x, y = zx + rx * dist * math.cos(ang), zy + ry * dist * math.sin(ang)
            if zy == 404 and y > 440:      # keep muzzle and eyes clean
                continue
            if zy == 742 and abs(x - zx) < 96 and y > 660:  # keep the belly soft
                continue
            ln = rng.uniform(7, 14)
            col = FUR_L if rng.random() < 0.5 else FUR_D
            capsule(x, y, x + ln * 0.3, y + ln, 1.7, col, alpha=0.16)


def thought_bubble():
    # his entire defence strategy, in one bubble
    for x, y, r in ((660, 232, 13), (634, 272, 9), (614, 306, 6)):
        ellipse(x, y, r, r, (255, 252, 246), edge=(214, 206, 196))
    for dx, dy, rx, ry in ((0, 0, 192, 70), (-124, 13, 90, 53), (124, 11, 94, 55),
                           (-62, -32, 102, 50), (68, -34, 106, 52)):
        ellipse(716 + dx, 146 + dy, rx, ry, (255, 252, 246), edge=(216, 208, 198))
    ellipse(716, 146, 192, 70, (255, 252, 246))
    text("ACT NATURAL...", 716, 127, 5, (96, 52, 44))


def finish_and_write(path):
    """Box-downsample 2x with a gentle vignette, then write the PNG."""
    raw = bytearray()
    cx = cy = W / 2
    for y in range(H):
        raw.append(0)  # filter: none
        sy = y * SS
        for x in range(W):
            sx = x * SS
            r = g = b = 0
            for dy in range(SS):
                i = ((sy + dy) * RW + sx) * 3
                for dx in range(SS):
                    r += pix[i + dx * 3]
                    g += pix[i + dx * 3 + 1]
                    b += pix[i + dx * 3 + 2]
            n = SS * SS
            d = math.hypot(x - cx, y - cy) / (W * 0.72)
            vig = 1.0 - 0.16 * max(0.0, d - 0.55) ** 2
            raw += bytes((min(255, int(r / n * vig)),
                          min(255, int(g / n * vig)),
                          min(255, int(b / n * vig))))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    room()
    garland_and_lights()
    tree()
    overturned_chair()
    table_and_ruin()
    floor_mess()
    dog()
    thought_bubble()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = finish_and_write(path)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
