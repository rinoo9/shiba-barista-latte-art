#!/usr/bin/env python3
"""A very focused Shiba barista pouring latte art, drawn pixel by pixel.

Pure standard library: the grader image has no Pillow, so this file carries
its own tiny rasterizer and PNG encoder. Deterministic output every run.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)
seed = 20261223


def rnd():
    global seed
    seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
    return seed / 0x7FFFFFFF


def put(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = c
        else:
            px[i] = int(px[i] * (1 - a) + c[0] * a)
            px[i + 1] = int(px[i + 1] * (1 - a) + c[1] * a)
            px[i + 2] = int(px[i + 2] * (1 - a) + c[2] * a)


def mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def rect(x0, y0, x1, y1, c, a=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            put(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot)
    R = int(max(rx, ry)) + 2
    for y in range(int(cy - R), int(cy + R) + 1):
        for x in range(int(cx - R), int(cx + R) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                put(x, y, c, a)


def ring(cx, cy, rx, ry, thick, c, a=1.0):
    R = int(max(rx, ry)) + thick + 2
    for y in range(int(cy - R), int(cy + R) + 1):
        for x in range(int(cx - R), int(cx + R) + 1):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) <= thick:
                put(x, y, c, a)


def poly(points, c, a=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                put(x, y, c, a)


def line(x1, y1, x2, y2, thick, c, a=1.0):
    steps = int(math.hypot(x2 - x1, y2 - y1)) + 1
    for s in range(steps + 1):
        t = s / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                thick / 2, thick / 2, c, a)


def curve(points, thick, c, a=1.0):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], thick, c, a)


def bez(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        out.append((mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] +
                    3 * mt * t * t * p2[0] + t ** 3 * p3[0],
                    mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] +
                    3 * mt * t * t * p2[1] + t ** 3 * p3[1]))
    return out


# ---------- cafe backdrop ----------
for y in range(H):
    t = y / H
    c = mix((38, 74, 78), (146, 104, 66), t ** 1.4)
    rect(0, y, W, y + 1, c)
# warm bokeh
for _ in range(90):
    x, y = rnd() * W, rnd() * 620
    r = 8 + rnd() * 46
    ellipse(x, y, r, r, (255, 196, 120), 0.05 + rnd() * 0.10)
# arched window, morning light
poly([(70, 640), (70, 240), (120, 130), (210, 84), (300, 130),
      (350, 240), (350, 640)], (250, 214, 150))
poly([(92, 640), (92, 248), (136, 152), (210, 110), (284, 152),
      (328, 248), (328, 640)], (255, 232, 184))
for i in range(4):
    line(140 + i * 48, 150, 140 + i * 48, 640, 7, (120, 82, 52), 0.45)
line(92, 380, 328, 380, 9, (120, 82, 52), 0.55)
ellipse(210, 250, 58, 58, (255, 244, 205), 0.9)
# menu board
rect(700, 96, 964, 330, (43, 48, 48))
rect(712, 108, 952, 318, (56, 64, 62))
for row in range(5):
    y = 142 + row * 36
    line(736, y, 736 + 90 + (row * 37) % 70, y, 7, (238, 230, 205), 0.85)
    line(892, y, 928, y, 7, (255, 205, 130), 0.9)
ellipse(832, 128, 34, 16, (255, 205, 130), 0.9)
# shelves with cups and jars
for sy in (392, 512):
    rect(690, sy, 972, sy + 16, (96, 62, 38))
    rect(690, sy, 972, sy + 5, (140, 96, 58))
for i, cx in enumerate((736, 806, 876, 936)):
    col = [(214, 92, 74), (240, 226, 196), (104, 160, 150),
           (236, 176, 92)][i]
    poly([(cx - 26, 392), (cx + 26, 392), (cx + 19, 344),
          (cx - 19, 344)], col)
    ring(cx + 32, 368, 13, 16, 6, col)
for i, cx in enumerate((742, 830, 918)):
    rect(cx - 30, 428, cx + 30, 512, (226, 214, 190), 0.92)
    rect(cx - 30, 470, cx + 30, 512, (104, 66, 38))
    rect(cx - 34, 418, cx + 34, 432, (70, 46, 30))
# hanging lamps
for lx in (470, 640):
    line(lx, 0, lx, 118, 6, (30, 30, 30))
    poly([(lx - 62, 190), (lx + 62, 190), (lx + 24, 118),
          (lx - 24, 118)], (198, 84, 58))
    ellipse(lx, 196, 30, 18, (255, 220, 150))
    ellipse(lx, 250, 120, 90, (255, 205, 130), 0.13)

# ---------- the Shiba ----------
fur = (216, 138, 66)
fur_dark = (176, 100, 44)
cream = (250, 232, 198)
# body behind counter, apron over chest
ellipse(430, 800, 250, 300, fur)
poly([(300, 620), (560, 620), (620, 1024), (240, 1024)], (62, 96, 92))
poly([(300, 620), (560, 620), (580, 760), (280, 760)], (76, 116, 110))
line(330, 620, 430, 500, 26, (62, 96, 92))
line(530, 620, 430, 500, 26, (62, 96, 92))
rect(368, 646, 492, 694, (250, 240, 218))       # name tag
ellipse(430, 670, 30, 13, (198, 84, 58))
rect(360, 820, 500, 920, (52, 82, 78))
line(360, 820, 500, 820, 8, (240, 226, 196), 0.7)
ellipse(430, 700, 52, 40, cream, 0.95)          # chest bib
# ears
poly([(252, 330), (238, 128), (372, 226)], fur_dark)
poly([(608, 330), (622, 128), (488, 226)], fur_dark)
poly([(272, 300), (264, 176), (344, 238)], (244, 178, 150))
poly([(588, 300), (596, 176), (516, 238)], (244, 178, 150))
# head
ellipse(430, 420, 215, 195, fur)
ellipse(430, 360, 200, 150, mix(fur, (255, 190, 110), 0.35), 0.8)
# cream cheeks and muzzle, aimed down-right at the cup
ellipse(330, 500, 105, 92, cream)
ellipse(540, 500, 105, 92, cream)
ellipse(470, 545, 118, 82, cream)
ellipse(470, 575, 92, 54, mix(cream, (255, 255, 255), 0.4))
# barista cap
poly([(268, 300), (300, 196), (430, 158), (560, 196), (592, 300),
      (430, 252)], (54, 84, 80))
poly([(268, 300), (592, 300), (560, 338), (300, 338)], (40, 66, 62))
ellipse(430, 196, 26, 20, (255, 205, 130))
line(300, 322, 560, 322, 7, (255, 205, 130), 0.9)
# focused eyes, glancing down at the pour
for ex in (348, 512):
    ellipse(ex, 428, 34, 40, (255, 250, 240))
    ellipse(ex + 13, 444, 19, 23, (38, 26, 20))
    ellipse(ex + 19, 436, 6, 7, (255, 255, 255))
    curve(bez((ex - 42, 392), (ex - 10, 372), (ex + 26, 374),
              (ex + 44, 396)), 13, fur_dark)
# nose, mouth, tongue of concentration
ellipse(492, 530, 34, 25, (42, 30, 28))
ellipse(480, 520, 11, 7, (255, 255, 255), 0.75)
curve(bez((492, 552), (492, 578), (462, 592), (438, 584)), 9, (90, 52, 40))
curve(bez((492, 552), (496, 580), (526, 592), (548, 580)), 9, (90, 52, 40))
ellipse(452, 600, 24, 34, (244, 130, 140), 0.95, rot=0.35)
line(446, 578, 458, 620, 5, (214, 96, 108), 0.8)
# blush and fur strokes
ellipse(300, 520, 42, 24, (244, 150, 120), 0.45)
ellipse(585, 512, 38, 22, (244, 150, 120), 0.4)
for _ in range(420):
    ang = rnd() * math.tau
    rr = 0.55 + rnd() * 0.45
    x = 430 + math.cos(ang) * 205 * rr
    y = 420 + math.sin(ang) * 185 * rr
    if 330 < y < 470 and abs(x - 430) > 120:
        line(x, y, x + (rnd() - 0.5) * 16, y + 8 + rnd() * 12, 3,
             fur_dark if rnd() < 0.5 else (240, 170, 96), 0.28)

# ---------- counter ----------
rect(0, 806, W, H, (110, 72, 42))
for y in range(806, H, 34):
    line(0, y, W, y + 6, 5, (84, 52, 30), 0.7)
rect(0, 788, W, 820, (150, 102, 60))
rect(0, 788, W, 798, (186, 136, 86))
ellipse(700, 852, 300, 40, (60, 36, 20), 0.35)

# ---------- arm, pitcher, the pour ----------
curve(bez((560, 700), (660, 700), (700, 640), (726, 586)), 74, fur)
curve(bez((560, 700), (660, 700), (700, 640), (726, 586)), 74, fur_dark, 0.25)
# steel pitcher, tilted
poly([(700, 470), (824, 512), (796, 648), (688, 616)], (196, 204, 210))
poly([(700, 470), (762, 490), (742, 632), (688, 616)], (226, 232, 236))
poly([(700, 470), (824, 512), (812, 548), (706, 512)], (150, 160, 168))
ring(688, 556, 34, 52, 15, (170, 180, 188))
ellipse(732, 606, 52, 42, cream)                # paw gripping
for i in range(3):
    line(706 + i * 26, 580, 700 + i * 26, 622, 6, fur_dark, 0.6)
poly([(800, 500), (856, 536), (806, 560)], (210, 218, 224))  # spout
# milk stream into the cup
curve(bez((850, 540), (856, 620), (812, 684), (752, 714)), 13,
      (255, 248, 232))
curve(bez((850, 540), (856, 620), (812, 684), (752, 714)), 6,
      (255, 255, 255))
ellipse(756, 720, 26, 10, (255, 248, 232), 0.9)

# ---------- the cup with rosetta latte art ----------
ellipse(700, 892, 238, 52, (238, 230, 214))    # saucer
ellipse(700, 884, 200, 42, (250, 244, 230))
ring(918, 792, 52, 62, 24, (244, 238, 226))     # handle
poly([(512, 716), (888, 716), (848, 872), (552, 872)], (244, 238, 226))
poly([(512, 716), (640, 716), (612, 872), (552, 872)], (255, 252, 244))
poly([(800, 716), (888, 716), (848, 872), (786, 872)], (216, 206, 188))
line(540, 812, 860, 812, 10, (198, 84, 58), 0.85)
ellipse(700, 716, 188, 58, (122, 74, 40))       # coffee surface
ellipse(700, 712, 172, 50, (146, 92, 50))
# rosetta: stacked cream leaves, then a heart
for i in range(6):
    yy = 742 - i * 11
    ww = 96 - i * 13
    ellipse(700 - ww // 2, yy, ww // 2, 13, (250, 238, 214), 0.95, rot=0.5)
    ellipse(700 + ww // 2, yy, ww // 2, 13, (250, 238, 214), 0.95, rot=-0.5)
line(700, 748, 700, 682, 9, (250, 238, 214), 0.95)
ellipse(684, 678, 17, 14, (250, 238, 214))
ellipse(716, 678, 17, 14, (250, 238, 214))
poly([(668, 682), (732, 682), (700, 716)], (250, 238, 214))
# milk stream again, over the coffee surface so the pour reads clearly
curve(bez((850, 540), (856, 620), (812, 684), (752, 714)), 13,
      (255, 248, 232))
curve(bez((850, 540), (856, 620), (812, 684), (752, 714)), 6,
      (255, 255, 255))
ellipse(748, 716, 30, 11, (255, 248, 232), 0.95)
# steam curls
for sx, ph in ((584, 0.0),):
    pts = [(sx + math.sin(ph + t * 4.2) * 18, 664 - t * 120)
           for t in [i / 40 for i in range(41)]]
    curve(pts, 9, (255, 250, 240), 0.28)
# scattered beans and a croissant plate
for _ in range(26):
    x, y = 60 + rnd() * 900, 852 + rnd() * 140
    if 480 < x < 930 and y < 950:
        continue
    ellipse(x, y, 17, 11, (86, 52, 30), 1.0, rot=rnd() * 3)
    line(x - 12, y, x + 12, y, 4, (52, 32, 18), 0.8)
ellipse(180, 902, 130, 34, (238, 230, 214))
for i in range(5):
    ellipse(118 + i * 32, 884 - abs(i - 2) * -6, 30, 24,
            mix((226, 160, 84), (188, 116, 52), abs(i - 2) / 3), 1.0,
            rot=(i - 2) * 0.3)
# second paw resting on the counter
ellipse(300, 812, 74, 34, cream)
for i in range(3):
    line(262 + i * 34, 792, 258 + i * 34, 826, 6, fur_dark, 0.55)

# ---------- grain and vignette for a rich render ----------
for _ in range(26000):
    x, y = int(rnd() * W), int(rnd() * H)
    d = int((rnd() - 0.5) * 26)
    i = (y * W + x) * 3
    for k in range(3):
        px[i + k] = max(0, min(255, px[i + k] + d))
for y in range(H):
    for x in range(W):
        d = math.hypot(x - 512, y - 470) / 760
        if d > 0.72:
            f = 1 - (d - 0.72) * 0.55
            i = (y * W + x) * 3
            px[i] = int(px[i] * f)
            px[i + 1] = int(px[i + 1] * f)
            px[i + 2] = int(px[i + 2] * f)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    write_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
