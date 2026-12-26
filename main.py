#!/usr/bin/env python3
"""The Wordless Rescue: a tiny hamster hauls a giant croissant.

Hand-written rasterizer, Python standard library only.
Writes /output/entry.png (falling back to ./entry.png).
No text is drawn in the picture itself.
"""
import math
import os
import random
import struct
import zlib

W, H = 1024, 768
rng = random.Random(38275)

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        elif alpha > 0.0:
            buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def lerp(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def vgrad(y0, y1, top, bottom):
    for y in range(max(0, y0), min(H, y1)):
        c = lerp(top, bottom, (y - y0) / max(1, y1 - y0))
        row = bytes(c) * W
        buf[y * W * 3:(y + 1) * W * 3] = row


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
            blend(x, y, color, alpha)


def rellipse(cx, cy, rx, ry, deg, color, alpha=1.0):
    """Rotated ellipse."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    R = int(math.hypot(rx, ry)) + 2
    for y in range(max(0, int(cy - R)), min(H, int(cy + R) + 1)):
        for x in range(max(0, int(cx - R)), min(W, int(cx + R) + 1)):
            px, py = x - cx, y - cy
            u = (px * ca + py * sa) / rx
            v = (-px * sa + py * ca) / ry
            if u * u + v * v <= 1.0:
                blend(x, y, color, alpha)


def thick_line(x0, y0, x1, y1, width, color, alpha=1.0):
    r = width / 2.0
    minx = int(min(x0, x1) - r - 1)
    maxx = int(max(x0, x1) + r + 1)
    miny = int(min(y0, y1) - r - 1)
    maxy = int(max(y0, y1) + r + 1)
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, miny), min(H, maxy + 1)):
        for x in range(max(0, minx), min(W, maxx + 1)):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                blend(x, y, color, alpha)


def polyline(points, width, color, alpha=1.0):
    for i in range(len(points) - 1):
        thick_line(points[i][0], points[i][1],
                   points[i + 1][0], points[i + 1][1], width, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, alpha)


def bezier(p0, p1, p2, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def outline_ellipse(cx, cy, rx, ry, width, color, alpha=1.0,
                    a0=0.0, a1=math.tau):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


# ---------------------------------------------------------------- palette
INK = (74, 48, 32)
CREAM = (255, 243, 219)
WALL_TOP = (253, 231, 196)
WALL_BOT = (246, 205, 158)
TILE = (196, 222, 205)
TILE_D = (164, 196, 180)
WOOD = (176, 116, 66)
WOOD_D = (140, 86, 46)
WOOD_L = (205, 150, 92)
CRUST_D = (154, 82, 26)
CRUST = (205, 125, 40)
CRUST_L = (238, 172, 82)
CRUST_XL = (252, 210, 132)
FUR = (232, 168, 96)
FUR_D = (196, 128, 64)
FUR_L = (250, 222, 178)
PINK = (244, 150, 150)
PINK_D = (226, 110, 118)
RED = (206, 62, 58)
RED_D = (168, 40, 42)
ROPE = (150, 104, 58)
SWEAT = (110, 190, 235)

# ---------------------------------------------------------------- room
vgrad(0, 560, WALL_TOP, WALL_BOT)
# backsplash tiles
rect(0, 372, W, 562, TILE)
for tx in range(0, W + 1, 86):
    rect(tx, 372, tx + 3, 562, TILE_D, 0.65)
for ty in range(372, 563, 48):
    rect(0, ty, W, ty + 3, TILE_D, 0.65)
for ty in range(396, 562, 96):
    for tx in range(43, W, 86):
        ellipse(tx, ty, 5, 5, TILE_D, 0.35)
rect(0, 366, W, 374, (222, 178, 124))

# window, top right, with warm light
rect(700, 42, 968, 300, (255, 250, 232))
rect(716, 58, 952, 284, (186, 224, 238))
ellipse(884, 116, 44, 44, (255, 222, 110))
ellipse(884, 116, 58, 58, (255, 222, 110), 0.25)
ellipse(782, 128, 52, 20, (255, 255, 255), 0.9)
ellipse(820, 112, 38, 18, (255, 255, 255), 0.9)
ellipse(768, 226, 44, 16, (255, 255, 255), 0.75)
rect(826, 58, 842, 284, (255, 250, 232))
rect(716, 162, 952, 176, (255, 250, 232))
rect(692, 292, 976, 308, (222, 178, 124))
# little plant on the sill, clear of the croissant
polygon([(912, 292), (948, 292), (942, 262), (918, 262)], (196, 96, 62))
for ang, ln in ((-50, 30), (-20, 38), (10, 40), (40, 30)):
    a = math.radians(ang - 90)
    rellipse(930 + math.cos(a) * ln * 0.55, 262 + math.sin(a) * ln * 0.55,
             ln * 0.55, 8, ang, (96, 168, 96))
# sunbeams
polygon([(716, 284), (952, 284), (760, 640), (420, 640)], (255, 238, 170), 0.16)
polygon([(842, 284), (952, 180), (880, 620), (700, 620)], (255, 238, 170), 0.12)

# hanging rail with two utensils, top left (kept sparse)
thick_line(56, 84, 330, 84, 7, (150, 104, 66))
thick_line(120, 84, 120, 150, 6, (120, 120, 128))
ellipse(120, 178, 26, 34, (178, 186, 194))
ellipse(120, 178, 17, 25, (150, 160, 170))
thick_line(226, 84, 226, 142, 6, (120, 120, 128))
for dx in (-16, 0, 16):
    polyline(bezier((226, 142), (226 + dx * 1.7, 196), (226 + dx * 0.4, 232), 16),
             4, (160, 168, 178))

# ---------------------------------------------------------------- counter
vgrad(562, H, WOOD_L, WOOD)
rect(0, 562, W, 574, (232, 182, 120))
for py in (626,):
    rect(0, py, W, py + 4, WOOD_D, 0.35)
# counter front face below the work surface
rect(0, 696, W, H, (146, 90, 50))
rect(0, 690, W, 698, (120, 70, 38))
rect(0, 698, W, 702, (196, 138, 84), 0.8)
for door_x in (70, 392, 714):
    rect(door_x, 712, door_x + 240, 712 + 3, WOOD_D, 0.7)
    rect(door_x, 712, door_x + 3, H - 8, WOOD_D, 0.7)
    rect(door_x + 237, 712, door_x + 240, H - 8, WOOD_D, 0.7)
    ellipse(door_x + 120, 726, 7, 7, (90, 58, 34))
for _ in range(46):
    gx, gy = rng.uniform(0, W), rng.uniform(580, 686)
    ln = rng.uniform(30, 110)
    thick_line(gx, gy, gx + ln, gy + rng.uniform(-3, 3), 2, WOOD_D, 0.22)

GROUND = 638

# checkered cloth under the plate, far right
for i in range(5):
    for j in range(2):
        c = (238, 120, 110) if (i + j) % 2 == 0 else (255, 246, 228)
        polygon([(812 + i * 42 + j * 14, 618 + j * 26),
                 (854 + i * 42 + j * 14, 618 + j * 26),
                 (868 + i * 42 + j * 14, 644 + j * 26),
                 (826 + i * 42 + j * 14, 644 + j * 26)], c, 0.9)

# the plate it escaped from
ellipse(918, 626, 96, 26, (90, 60, 40), 0.20)
ellipse(918, 618, 96, 27, (250, 250, 246))
ellipse(918, 618, 96, 27, (250, 250, 246))
outline_ellipse(918, 618, 88, 23, 4, (140, 180, 205))
ellipse(918, 619, 58, 15, (232, 240, 244))
for _ in range(14):
    ellipse(rng.uniform(872, 962), rng.uniform(610, 628),
            rng.uniform(2, 5), rng.uniform(1.5, 3), CRUST, 0.9)

# crumb trail: plate -> croissant -> hamster (progress!)
for i in range(26):
    t = i / 25
    cx = 880 - t * 520 + rng.uniform(-14, 14)
    cy = 640 - t * 6 + rng.uniform(-7, 12) + 10 * math.sin(t * 9)
    ellipse(cx, cy, rng.uniform(2, 6), rng.uniform(1.5, 4),
            CRUST if i % 3 else CRUST_D, 0.95)
# tiny footprints behind the hamster
for i in range(5):
    fx, fy = 128 - i * 26, 652 + (10 if i % 2 else -4)
    rellipse(fx, fy, 9, 5, -18, WOOD_D, 0.45)
    for toe in (-6, 0, 6):
        ellipse(fx - 9, fy + toe * 0.7, 3, 2.4, WOOD_D, 0.45)

# scuff streaks trailing behind the sliding feet
for i in range(3):
    thick_line(196, 662 + i * 8, 104 - i * 14, 666 + i * 8, 3.5,
               (110, 72, 40), 0.45)
    thick_line(330, 658 + i * 7, 262, 662 + i * 7, 3, (110, 72, 40), 0.35)

# ---------------------------------------------------------------- croissant
# Spine: a fat crescent arc. Left tip is being hauled, right tip curls down.
P0, P1, P2 = (448, 566), (682, 252), (888, 542)
spine = bezier(P0, P1, P2, 90)


def radius_at(t):
    # pointed tips, fat middle slightly left of centre
    return 7 + 126 * (math.sin(math.pi * (0.03 + 0.94 * t)) ** 1.35)


# soft shadow hugging the counter under the pastry
for i, (sx, sy) in enumerate(spine[::3]):
    t = i * 3 / 90
    ellipse(sx + 10, 602, radius_at(t) * 0.82, 11, (90, 55, 30), 0.12)

# body: overlapping oriented segments, dark base first
seg_ts = [i / 26 for i in range(27)]
for pass_i, (scale, col, off) in enumerate([
        (1.0, CRUST_D, (0, 7)),
        (0.97, CRUST, (0, 0)),
        (0.80, CRUST_L, (-6, -16)),
        (0.55, CRUST_XL, (-12, -30))]):
    for t in seg_ts:
        idx = min(90, int(t * 90))
        sx, sy = spine[idx]
        # tangent
        j = min(90, idx + 2)
        ang = math.degrees(math.atan2(spine[j][1] - sy, spine[j][0] - sx))
        r = radius_at(t) * scale
        rellipse(sx + off[0], sy + off[1], r * 0.82, r, ang, col)

# segment ridges: curved dark seams across the body
for t in (0.10, 0.22, 0.35, 0.48, 0.61, 0.74, 0.86):
    idx = int(t * 90)
    sx, sy = spine[idx]
    j = min(90, idx + 2)
    tang = math.atan2(spine[j][1] - sy, spine[j][0] - sx)
    nx, ny = -math.sin(tang), math.cos(tang)   # normal (toward belly)
    r = radius_at(t)
    pts = []
    for s in range(49):
        u = -1 + 2 * s / 48            # -1 top .. 1 belly
        bow = 20 * (1 - u * u)         # seam bows toward the tip direction
        pts.append((sx + nx * u * r * 0.96 + math.cos(tang) * bow,
                    sy + ny * u * r * 0.96 + math.sin(tang) * bow))
    polyline(pts, 9, CRUST_D, 0.62)
    pts_hi = [(x + math.cos(tang) * 10, y + math.sin(tang) * 10) for x, y in pts]
    polyline(pts_hi, 4, CRUST_XL, 0.45)

# glossy highlights + baked speckles
for t in (0.3, 0.45, 0.6, 0.75):
    idx = int(t * 90)
    sx, sy = spine[idx]
    rellipse(sx - 16, sy - radius_at(t) * 0.55, 34, 10, -24,
             (255, 238, 196), 0.38)
for _ in range(70):
    t = rng.uniform(0.05, 0.95)
    idx = int(t * 90)
    sx, sy = spine[idx]
    r = radius_at(t)
    a = rng.uniform(0, math.tau)
    d = rng.uniform(0, 0.8)
    ellipse(sx + math.cos(a) * r * d, sy + math.sin(a) * r * d - 6,
            rng.uniform(2, 5), rng.uniform(1.5, 3.5), CRUST_D, 0.35)

# ---------------------------------------------------------------- rope
grip = (366, 528)
tip = (452, 562)
# loop tied around the croissant's left tip
outline_ellipse(tip[0] + 8, tip[1], 26, 40, 9, ROPE)
outline_ellipse(tip[0] + 8, tip[1], 26, 40, 3, (196, 150, 96))
# taut rope, slight sag-free straight pull with twist marks
thick_line(grip[0], grip[1], tip[0] - 18, tip[1] - 6, 11, ROPE)
thick_line(grip[0], grip[1] - 3, tip[0] - 18, tip[1] - 9, 4, (196, 150, 96))
for i in range(1, 6):
    t = i / 6
    rx = grip[0] + (tip[0] - 18 - grip[0]) * t
    ry = grip[1] + (tip[1] - 6 - grip[1]) * t
    thick_line(rx - 3, ry - 6, rx + 4, ry + 6, 3, (110, 74, 40), 0.8)
# strain lines along the rope
for dy in (-26, 24):
    thick_line(grip[0] + 18, grip[1] + dy, tip[0] - 44, tip[1] + dy - 4,
               3, INK, 0.35)

# ---------------------------------------------------------------- hamster
ellipse(238, GROUND + 24, 118, 20, (90, 55, 30), 0.22)

# tail
ellipse(124, 592, 20, 17, FUR_L)
outline_ellipse(124, 592, 20, 17, 3, FUR_D, 0.6)

# braced legs / feet (drawn before body so hips tuck in)
rellipse(286, 618, 50, 21, 26, FUR_D)          # front leg stretched, braced
rellipse(192, 626, 44, 20, -16, FUR_D)         # back leg
rellipse(332, 646, 35, 15, 8, PINK)            # front foot, toes dug in
rellipse(152, 654, 35, 15, -6, PINK)           # back foot sliding
for fx, fy in ((360, 638), (364, 650), (180, 646), (182, 658)):
    ellipse(fx, fy, 7, 6, PINK_D)

# body leaning back hard (top tipped away from the croissant)
rellipse(222, 542, 104, 88, -34, FUR_D)
rellipse(218, 536, 100, 84, -34, FUR)
rellipse(244, 566, 64, 54, -34, FUR_L)         # belly
# back stripe
rellipse(162, 502, 58, 34, -44, FUR_D, 0.55)

# far arm reaching to the rope
thick_line(284, 548, grip[0] - 4, grip[1] + 16, 26, FUR_D)
ellipse(grip[0] - 2, grip[1] + 16, 17, 15, PINK)

# ears
for ex, ey in ((176, 400), (268, 392)):
    ellipse(ex, ey, 30, 30, FUR_D)
    ellipse(ex, ey, 26, 26, FUR)
    ellipse(ex, ey + 2, 15, 15, PINK)

# head tipped back with the lean, huge puffed cheeks
ellipse(224, 462, 76, 68, FUR)
ellipse(176, 492, 42, 38, FUR_L)               # left cheek pouch
ellipse(276, 488, 44, 40, FUR_L)               # right cheek pouch
ellipse(226, 500, 40, 30, CREAM)               # muzzle
# blush from effort
ellipse(176, 496, 17, 11, PINK, 0.65)
ellipse(280, 492, 17, 11, PINK, 0.65)

# red headband, tails fluttering behind
polyline(bezier((166, 428), (220, 398), (286, 420), 24), 20, RED)
polyline(bezier((166, 424), (220, 394), (286, 416), 24), 5, RED_D, 0.7)
ellipse(228, 408, 11, 9, (255, 255, 255), 0.9)
polygon([(170, 430), (106, 452), (128, 472), (176, 448)], RED)
polygon([(172, 446), (118, 492), (146, 500), (180, 462)], RED_D)

# squeezed-shut determined eyes  >  <
polyline([(186, 452), (206, 464), (186, 476)], 7, INK)
polyline([(272, 448), (252, 460), (272, 472)], 7, INK)
# angry effort brows
thick_line(180, 440, 212, 452, 8, INK)
thick_line(278, 436, 246, 448, 8, INK)
# nose + grimacing mouth with one tooth
ellipse(230, 486, 11, 8, PINK_D)
polyline(bezier((208, 512), (226, 502), (244, 512), 14), 5, INK)
rect(223, 507, 236, 522, (255, 255, 255))
rect(223, 507, 236, 510, INK, 0.25)
# whiskers, strained flat
for wy, dy in ((492, -6), (502, 2), (512, 10)):
    thick_line(186, wy, 128, wy + dy, 3, INK, 0.55)
    thick_line(272, wy - 4, 330, wy + dy - 8, 3, INK, 0.55)

# near arm hauling in a straight strained line to the grip
thick_line(282, 528, grip[0], grip[1], 30, FUR)
ellipse(grip[0], grip[1], 19, 17, PINK)
for fx, fy in ((354, 514), (368, 512), (380, 520)):
    ellipse(fx, fy, 7, 8, PINK_D)

# sweat drops flying off
for sx, sy, s, ang in ((132, 408, 15, -40), (98, 452, 12, -65),
                       (152, 354, 12, -25), (312, 370, 11, 30),
                       (82, 512, 10, -80)):
    rellipse(sx, sy, s * 0.62, s, ang, SWEAT, 0.92)
    rellipse(sx - s * 0.2, sy - s * 0.35, s * 0.22, s * 0.34, ang,
             (255, 255, 255), 0.85)
    a = math.radians(ang - 90)
    polygon([(sx + math.cos(a) * s * 1.5, sy + math.sin(a) * s * 1.5),
             (sx - s * 0.5, sy + s * 0.4), (sx + s * 0.5, sy + s * 0.4)],
            SWEAT, 0.92)

# effort puffs at the sliding feet
for px, py, pr in ((126, 640, 13), (100, 654, 10), (344, 626, 10)):
    ellipse(px, py, pr, pr * 0.58, (246, 230, 200), 0.55)
    ellipse(px + pr * 0.7, py + 4, pr * 0.7, pr * 0.42, (246, 230, 200), 0.45)

# a few crumbs bouncing off the croissant tip
for cx, cy, cr in ((420, 492, 6), (398, 522, 5), (440, 612, 6), (492, 632, 5)):
    ellipse(cx, cy, cr, cr * 0.75, CRUST_L)
    ellipse(cx - 2, cy - 2, cr * 0.45, cr * 0.35, CRUST_XL)

# warm vignette corners
for i in range(26):
    a = 0.012
    rect(0, 0, i * 3, H, (120, 70, 30), a)
    rect(W - i * 3, 0, W, H, (120, 70, 30), a)
    rect(0, 0, W, i * 2, (120, 70, 30), a)
    rect(0, H - i * 2, W, H, (120, 70, 30), a)

# ---------------------------------------------------------------- PNG out
def write_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png("/output/entry.png")
        print(f"wrote /output/entry.png ({size} bytes, {W}x{H})")
    except OSError:
        size = write_png("entry.png")
        print(f"wrote ./entry.png ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
