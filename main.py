#!/usr/bin/env python3
"""Santa's reindeer caught napping: a wordless picture drawn in pure Python.

The reindeer has curled up asleep on the gift pile inside the sleigh,
harness half buckled, one loose strap trailing into the snow, while Santa
stands beside the waiting sleigh holding a ringing alarm clock to its ear.
Rendered at 2x with a tiny scanline rasteriser (stdlib only), then
box-downscaled to 1024x1024 and written as a PNG.
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
CW, CH = W * S, H * S
px = bytearray(CW * CH * 3)


def C(hexs):
    return bytes((int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16)))


INK = C("#1d2440")
SKY_T, SKY_B = (16, 27, 66), (64, 105, 158)
MOON, MOON_D = C("#ffe9a8"), C("#f2cf7e")
SNOW, SNOW_SH, SNOW_DP = C("#f2f7ff"), C("#c3d9f4"), C("#9dbfe6")
PINE, PINE_D = C("#1f5c46"), C("#143d30")
RED, RED_D = C("#c1272d"), C("#8c1c21")
GOLD, GOLD_D = C("#f2b544"), C("#c9852a")
BROWN, BROWN_D, TAN, CREAM = C("#a56a3c"), C("#6f4525"), C("#d9a066"), C("#eed3ae")
NOSE = C("#e23b3b")
SKIN, BEARD = C("#f2c09a"), C("#ffffff")
TEAL, PURPLE, GREEN = C("#2a9d8f"), C("#7b5ea7"), C("#3f9142")
PALE = C("#dbeafe")


def span(y, x0, x1, col):
    y = int(y)
    if y < 0 or y >= CH:
        return
    x0, x1 = max(0, int(x0)), min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, (cx - dx) * S, (cx + dx) * S, col)


def rot_ellipse(cx, cy, rx, ry, deg, col):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.hypot(rx, ry)
    for yy in range(int((cy - ext) * S), int((cy + ext) * S)):
        y = yy / S - cy
        # solve ((x ca + y sa)/rx)^2 + ((-x sa + y ca)/ry)^2 = 1 for x
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2 * y * sa * ca * (1 / rx ** 2 - 1 / ry ** 2)
        Cc = (y * sa / rx) ** 2 + (y * ca / ry) ** 2 - 1
        disc = B * B - 4 * A * Cc
        if disc < 0:
            continue
        r = math.sqrt(disc)
        span(yy, (cx + (-B - r) / (2 * A)) * S, (cx + (-B + r) / (2 * A)) * S, col)


def polygon(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * S, xs[i + 1] * S, col)


def disc(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def line(p, q, w, col):
    n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 2))
    for i in range(n + 1):
        t = i / n
        disc(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, w / 2, col)


def polyline(pts, w, col, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for a, b in zip(seq, seq[1:]):
        line(a, b, w, col)


def bez(p0, p1, p2, p3, w, col, n=48):
    prev = p0
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        pt = (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
              u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])
        line(prev, pt, w, col)
        prev = pt


def arc(cx, cy, rx, ry, a0, a1, w, col):
    n = max(8, int(abs(a1 - a0) / 4))
    prev = None
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pt = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev, pt, w, col)
        prev = pt


def outlined_ellipse(cx, cy, rx, ry, col, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, col)


def outlined_poly(pts, col, ow=5):
    polygon(pts, col)
    polyline(pts, ow, INK, close=True)


def gift(x, y, w, h, col, ribbon):
    outlined_poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], col)
    rect(x + w / 2 - 7, y, 14, h, ribbon)
    rect(x, y + h / 2 - 6, w, 12, ribbon)
    ellipse(x + w / 2 - 16, y - 8, 18, 10, ribbon)
    ellipse(x + w / 2 + 16, y - 8, 18, 10, ribbon)


def pine(x, base, h, col):
    rect(x - 7, base - 26, 14, 30, BROWN_D)
    for i, (ww, yy) in enumerate(((0.52, 0), (0.40, 0.30), (0.27, 0.58))):
        top = base - h * (0.34 + 0.30 * i)
        bot = base - h * yy
        polygon([(x - h * ww / 2, bot), (x + h * ww / 2, bot), (x, top)], col)
    ellipse(x, base - h * 0.86, h * 0.10, h * 0.05, SNOW)


def star(cx, cy, r, col):
    polygon([(cx, cy - r), (cx + r * .28, cy - r * .28), (cx + r, cy),
             (cx + r * .28, cy + r * .28), (cx, cy + r), (cx - r * .28, cy + r * .28),
             (cx - r, cy), (cx - r * .28, cy - r * .28)], col)


def draw():
    rnd = random.Random(20261220)
    # sky gradient
    for yy in range(CH):
        t = yy / CH
        col = bytes(int(SKY_T[i] + (SKY_B[i] - SKY_T[i]) * t) for i in range(3))
        span(yy, 0, CW - 1, col)
    for _ in range(130):
        x, y = rnd.uniform(8, 1016), rnd.uniform(8, 600)
        r = rnd.uniform(1.2, 3.2)
        disc(x, y, r, PALE if rnd.random() < .7 else MOON)
    for x, y, r in ((120, 110, 13), (330, 70, 10), (560, 130, 12), (700, 60, 9)):
        star(x, y, r, MOON)
    # sleepy moon, top right
    ellipse(852, 148, 92, 92, C("#f7d98b"))
    ellipse(852, 148, 84, 84, MOON)
    ellipse(820, 120, 16, 13, MOON_D)
    ellipse(886, 196, 12, 10, MOON_D)
    arc(818, 150, 17, 12, 15, 165, 6, INK)          # closed eye
    arc(884, 150, 17, 12, 15, 165, 6, INK)
    ellipse(852, 196, 13, 16, INK)                   # yawning mouth
    ellipse(852, 202, 8, 9, C("#b3546e"))
    ellipse(792, 184, 16, 10, C("#f6b8a0"))
    ellipse(912, 184, 16, 10, C("#f6b8a0"))
    # distant pines + snow ground
    for x, h in ((40, 250), (120, 190), (940, 270), (1010, 200), (700, 150)):
        pine(x, 726, h, PINE_D)
    ellipse(512, 1010, 760, 360, SNOW)
    ellipse(180, 900, 330, 90, SNOW_SH)
    ellipse(880, 930, 300, 80, SNOW_SH)
    ellipse(512, 1040, 760, 330, SNOW)
    for x, h in ((66, 300), (972, 330)):
        pine(x, 800, h, PINE)
        for dx, dy, col in ((-30, -150, NOSE), (24, -205, GOLD), (-8, -96, TEAL)):
            disc(x + dx, 800 + dy, 9, col)
    # soft shadows
    ellipse(680, 888, 300, 34, SNOW_DP)
    ellipse(215, 902, 130, 26, SNOW_DP)

    # ---- sleigh (behind reindeer) ----
    # runner
    bez((420, 852), (620, 884), (820, 884), (922, 852), 13, GOLD_D)
    arc(922, 812, 42, 42, -90, 190, 13, GOLD_D)
    line((520, 838), (540, 782), 12, GOLD_D)
    line((800, 838), (786, 782), 12, GOLD_D)
    # gift pile in the back of the sleigh
    gift(756, 452, 150, 118, TEAL, GOLD)
    gift(826, 368, 128, 108, PURPLE, PALE)
    gift(676, 398, 118, 96, GREEN, NOSE)
    # sleigh body
    body = [(408, 612), (452, 748), (520, 796), (800, 796), (902, 736),
            (946, 596), (884, 640), (700, 676), (520, 664), (448, 628)]
    outlined_poly(body, RED, 6)
    bez((448, 700), (620, 742), (800, 742), (916, 668), 10, GOLD)
    bez((470, 748), (640, 782), (790, 778), (880, 722), 7, RED_D)
    for x in (540, 660, 780):
        star(x, 716, 15, GOLD)
    # string of warm lights along the sleigh's top edge
    for i, x in enumerate(range(462, 920, 46)):
        y = 652 + 26 * math.sin((x - 462) / 458 * math.pi)
        disc(x, y, 8, (NOSE, GOLD, TEAL, PALE)[i % 4])
    # front curl of the sleigh
    arc(946, 596, 40, 40, 90, 330, 15, RED)
    arc(946, 596, 40, 40, 90, 330, 6, GOLD)
    disc(946, 556, 13, GOLD)

    # ---- reindeer curled asleep on the gifts ----
    # dangling legs over the sleigh side (drawn before body top edge)
    for x, sway in ((612, -8), (700, 10)):
        bez((x, 640), (x + sway, 700), (x - sway, 742), (x + sway, 772), 34, BROWN)
        bez((x, 640), (x + sway, 700), (x - sway, 742), (x + sway, 772), 38, INK) if False else None
        outlined_ellipse(x + sway, 788, 24, 17, BROWN_D, 4)   # hoof
    # tail
    ellipse(856, 512, 34, 24, CREAM)
    # curled body
    rot_ellipse(688, 540, 196, 104, -7, INK)
    rot_ellipse(688, 540, 188, 97, -7, BROWN)
    rot_ellipse(706, 572, 138, 62, -7, TAN)          # belly light
    # haunch curve + tucked front leg
    arc(796, 540, 74, 66, -60, 150, 7, BROWN_D)
    bez((566, 606), (620, 646), (676, 646), (716, 620), 30, BROWN)
    outlined_ellipse(728, 616, 23, 16, BROWN_D, 4)
    # half-on harness: one strap buckled across the belly...
    bez((640, 452), (668, 540), (692, 612), (716, 660), 30, RED)
    bez((640, 452), (668, 540), (692, 612), (716, 660), 30, RED)
    for t in (0.18, 0.42, 0.66, 0.88):
        disc(640 + 76 * t, 452 + 208 * t, 11, GOLD)  # bells on the strap
        disc(640 + 76 * t - 3, 448 + 208 * t, 4, C("#ffe1a0"))
    outlined_poly([(676, 548), (716, 548), (716, 584), (676, 584)], GOLD, 4)  # buckle
    rect(690, 560, 12, 12, RED_D)
    # ...and the other strap undone, trailing off into the snow
    bez((612, 470), (496, 574), (560, 716), (486, 838), 20, RED_D)
    bez((612, 470), (496, 574), (560, 716), (486, 838), 13, RED)
    for x, y in ((536, 552), (528, 664), (510, 770)):
        disc(x, y, 12, GOLD)
        disc(x - 4, y - 4, 4, C("#ffe1a0"))
    arc(500, 848, 46, 16, 0, 360, 12, RED)           # loose strap coil in snow
    # head resting on a gift used as a pillow
    gift(392, 596, 150, 104, PURPLE, GOLD)
    # antlers
    for bx, flip in ((520, -1), (574, 1)):
        bez((bx, 452), (bx + flip * 26, 392), (bx + flip * 58, 356), (bx + flip * 92, 330), 15, BROWN_D)
        line((bx + flip * 34, 388), (bx + flip * 30, 338), 11, BROWN_D)
        line((bx + flip * 62, 356), (bx + flip * 84, 316), 11, BROWN_D)
        line((bx + flip * 14, 420), (bx + flip * 52, 398), 10, BROWN_D)
    # ears, one flopped down
    rot_ellipse(512, 486, 42, 20, -38, BROWN_D)
    rot_ellipse(512, 486, 30, 12, -38, C("#e8a7a7"))
    rot_ellipse(610, 470, 40, 19, 30, BROWN_D)
    rot_ellipse(610, 470, 28, 11, 30, C("#e8a7a7"))
    # head
    rot_ellipse(548, 548, 104, 80, 14, INK)
    rot_ellipse(548, 548, 97, 74, 14, BROWN)
    rot_ellipse(478, 592, 58, 42, 14, CREAM)         # muzzle
    ellipse(438, 578, 24, 20, NOSE)                  # glowing nose, dimmed
    ellipse(430, 570, 8, 6, C("#ffb3b3"))
    arc(474, 600, 20, 13, 20, 160, 6, INK)           # contented smile
    arc(548, 540, 26, 18, 15, 165, 8, INK)           # closed eye
    ellipse(592, 578, 20, 13, C("#e8a7a7"))          # cheek
    # sleep mask pushed up on the forehead
    bez((492, 492), (548, 462), (606, 470), (632, 500), 26, TEAL)
    star(548, 474, 11, MOON)
    star(596, 482, 8, MOON)
    # unbuckled neck collar: strap end flapping loose with its buckle
    bez((612, 500), (640, 560), (636, 620), (612, 664), 22, RED_D)
    bez((612, 500), (640, 560), (636, 620), (612, 664), 14, RED)
    outlined_poly([(592, 656), (632, 656), (632, 688), (592, 688)], GOLD, 4)
    rect(604, 666, 16, 12, RED_D)
    # Zzz drifting up over the antlers, clear of Santa's clock
    for cx, cy, s in ((512, 388, 30), (472, 312, 42), (420, 222, 58)):
        polyline([(cx - s / 2, cy - s / 2), (cx + s / 2, cy - s / 2),
                  (cx - s / 2, cy + s / 2), (cx + s / 2, cy + s / 2)], 12, PALE)
    # dream bubble high above: a carrot, what the nap is about
    for x, y, r in ((560, 300, 11), (592, 262, 17), (640, 196, 64)):
        ellipse(x, y, r, r * 0.86, C("#ffffff"))
    polygon([(612, 176), (668, 176), (640, 240)], C("#f08a24"))
    line((640, 176), (620, 146), 10, GREEN)
    line((640, 176), (642, 140), 10, GREEN)
    line((640, 176), (662, 148), 10, GREEN)
    line((626, 196), (650, 196), 6, C("#c96a12"))
    line((632, 214), (650, 214), 6, C("#c96a12"))

    # ---- Santa, awake and not amused ----
    # legs + boots, one foot tapping
    rect(168, 756, 44, 104, RED_D)
    rect(238, 756, 44, 84, RED_D)
    outlined_poly([(152, 852), (224, 852), (224, 884), (140, 884), (140, 864)], INK, 4)
    outlined_poly([(230, 832), (300, 820), (306, 850), (238, 862), (230, 848)], INK, 4)
    for dx in (322, 348, 322):
        pass
    arc(330, 806, 26, 26, -50, 60, 6, PALE)          # foot-tap motion
    arc(348, 800, 40, 40, -50, 60, 6, PALE)
    # coat body
    rot_ellipse(222, 640, 108, 138, 0, INK)
    rot_ellipse(222, 640, 100, 130, 0, RED)
    rect(150, 730, 144, 26, BEARD)                   # coat hem trim
    rect(128, 646, 188, 34, INK)                     # belt
    outlined_poly([(198, 648), (248, 648), (248, 678), (198, 678)], GOLD, 4)
    rect(214, 656, 18, 14, INK)
    rect(210, 520, 24, 126, BEARD)                   # centre trim
    # arm on hip (left)
    bez((140, 574), (96, 640), (104, 700), (152, 716), 42, RED)
    disc(158, 714, 22, SKIN)
    # arm raised holding the alarm clock to the reindeer's ear (right)
    bez((306, 576), (366, 540), (398, 500), (404, 452), 42, RED)
    disc(404, 448, 22, SKIN)
    # ringing alarm clock
    line((382, 404), (364, 376), 9, GOLD_D)
    line((428, 404), (446, 376), 9, GOLD_D)
    ellipse(360, 372, 20, 14, GOLD)
    ellipse(450, 372, 20, 14, GOLD)
    outlined_ellipse(405, 414, 46, 46, C("#ffffff"), 6)
    line((405, 414), (405, 384), 8, INK)
    line((405, 414), (428, 426), 8, INK)
    disc(405, 414, 7, NOSE)
    for a0 in (-140, -40):
        arc(405, 414, 66, 66, a0, a0 + 46, 7, MOON)  # ring motion
        arc(405, 414, 84, 84, a0, a0 + 46, 7, MOON)
    # head, beard, hat
    ellipse(222, 470, 74, 66, SKIN)
    bez((158, 486), (170, 580), (222, 624), (274, 580), 30, BEARD)
    polygon([(156, 478), (288, 478), (262, 596), (222, 640), (182, 596)], BEARD)
    ellipse(222, 492, 30, 20, BEARD)                 # moustache
    ellipse(222, 478, 15, 12, C("#e89a7a"))          # nose
    disc(192, 452, 8, INK)
    disc(254, 452, 8, INK)
    line((168, 424), (206, 438), 8, INK)             # cross brows
    line((276, 424), (240, 438), 8, INK)
    ellipse(168, 478, 15, 10, C("#f0a58e"))
    ellipse(278, 478, 15, 10, C("#f0a58e"))
    polygon([(146, 428), (300, 428), (252, 322), (196, 322)], RED)
    bez((252, 322), (316, 330), (336, 386), (322, 430), 34, RED)
    rect(140, 414, 166, 30, BEARD)
    disc(320, 446, 24, BEARD)
    # pocket-watch chain of patience, and footprints in the snow
    for x, y in ((120, 912), (176, 930), (96, 946), (300, 920)):
        rot_ellipse(x, y, 20, 9, 18, SNOW_DP)
    # falling snow
    for _ in range(170):
        disc(rnd.uniform(4, 1020), rnd.uniform(4, 1010), rnd.uniform(2, 5.5), C("#ffffff"))


def write_png(path):
    # box downscale 2x -> 1x
    out = bytearray(W * H * 3)
    stride = CW * 3
    for y in range(H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * W * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = o + x * 3
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += out[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    n = write_png(out)
    print(f"wrote {out} {n} bytes {W}x{H}")


if __name__ == "__main__":
    main()
