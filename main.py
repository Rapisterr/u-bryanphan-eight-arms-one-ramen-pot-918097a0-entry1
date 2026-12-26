#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot - procedural illustration, pure stdlib.

Draws a focused octopus chef (headband, eight tentacles each on a job)
running a warm lantern-lit ramen counter, and writes /output/entry.png.
Supersampled 2x then box-downscaled for clean edges. Deterministic.
"""
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = H = 1024          # final size
CW = W * S
buf = bytearray(CW * CW * 3)


def C(hexstr):
    return bytes((int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16)))


def span(y, x0, x1, col):
    if y < 0 or y >= CW:
        return
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
    for yy in range(max(0, y0), min(CW, y1 + 1)):
        span(yy, x0, x1, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(max(0, y0), min(CW, y1 + 1)):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int(cx - dx), int(cx + dx), col)


def polygon(pts, col):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(max(0, int(min(ys))), min(CW, int(max(ys)) + 1)):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i]), int(xs[i + 1]), col)


def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def stroke(pts, w0, w1, col):
    """Tapered thick polyline with round stamps (segments interpolated)."""
    dense = []
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]; x2, y2 = pts[i + 1]
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 4))
        for j in range(steps):
            dense.append((x1 + (x2 - x1) * j / steps, y1 + (y2 - y1) * j / steps))
    dense.append(pts[-1])
    total = len(dense) - 1
    for i, (x, y) in enumerate(dense):
        r = (w0 + (w1 - w0) * (i / max(1, total))) / 2
        ellipse(x, y, r, r, col)


def curve(p0, p1, p2, p3, w0, w1, col):
    stroke(bez(p0, p1, p2, p3, 48), w0, w1, col)


def arc(cx, cy, rx, ry, a0, a1, w, col, n=36):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
            cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    stroke(pts, w, w, col)


# ---------- palette ----------
INK = C("3a1f1a"); WALL_T = C("38605a"); WALL_B = C("6e3f26")
WOOD = C("8a5a33"); WOOD_D = C("6b4023"); WOOD_L = C("a9743f")
OCTO = C("f2705c"); OCTO_D = C("d94f3d"); OCTO_L = C("ffa08a"); CREAM = C("ffe8d6")
RED = C("c93b2e"); WHITE = C("fff6ea"); TEAL = C("1f6f6b"); TEAL_D = C("17514f")
GOLD = C("ffb84d"); BROTH = C("f7b733"); NOODLE = C("ffd98a")
STEAM = C("fff3e0"); STEAM2 = C("f5d9b8"); GREEN = C("57a773"); PINK = C("ff9d9d")


def background():
    for y in range(H):
        t = y / H
        col = bytes(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        rect(0, y, W, 1, col)
    # wooden wall slats
    for x in range(0, W, 86):
        rect(x, 0, 5, 700, C("24403e"))
    # warm glow pools behind lanterns (subtle layered rings over the wall)
    for cx, cy, r in ((150, 170, 190), (512, 130, 210), (874, 170, 190)):
        for k in range(10, 0, -1):
            f = k / 10
            base = (62, 66, 58)
            col = bytes(int(base[i] + ((255, 176, 92)[i] - base[i]) * 0.16 * (1 - f))
                        for i in range(3))
            ellipse(cx, cy, r * f, r * 0.82 * f, col)
    # shelf with jars / bowls, upper sides
    for sx in (36, 800):
        rect(sx, 300, 188, 14, WOOD_D); rect(sx, 306, 188, 5, WOOD_L)
        for i, jc in enumerate((C("e8e3d5"), TEAL, C("e0a458"), RED)):
            jx = sx + 14 + i * 46
            rect(jx, 252, 34, 48, jc); rect(jx - 2, 244, 38, 10, WOOD_D)
            ellipse(jx + 17, 276, 9, 12, C("ffffff") if i % 2 else GOLD)
    # noren curtain strips top
    for i in range(6):
        x = 212 + i * 100
        polygon([(x, 0), (x + 88, 0), (x + 88, 96), (x + 44, 78), (x, 96)],
                TEAL if i % 2 == 0 else TEAL_D)
        ellipse(x + 44, 44, 17, 17, WHITE)
        ellipse(x + 44, 44, 10, 10, RED if i % 2 == 0 else GOLD)


def lantern(cx, cy, r, body, rib):
    rect(cx - 3, 0, 6, cy - r, INK)
    for k in range(6, 0, -1):  # halo
        f = k / 6
        base = (86, 74, 56)
        ellipse(cx, cy, r * (1 + 0.5 * f), r * 0.88 * (1 + 0.5 * f),
                bytes(int(base[i] + ((255, 190, 110)[i] - base[i]) * 0.20 * (1 - f))
                      for i in range(3)))
    ellipse(cx, cy, r, r * 0.86, body)
    ellipse(cx - r * 0.3, cy - r * 0.32, r * 0.42, r * 0.3, C("ffd98a"))
    for f in (-0.66, -0.33, 0, 0.33, 0.66):
        arc(cx, cy, r * abs(f) if f else 2, r * 0.86, -math.pi / 2, math.pi / 2, 3, rib) if f >= 0 else \
            arc(cx, cy, r * abs(f), r * 0.86, math.pi / 2, 3 * math.pi / 2, 3, rib)
    rect(cx - r * 0.34, cy - r * 0.95, r * 0.68, 12, INK)
    rect(cx - r * 0.34, cy + r * 0.83, r * 0.68, 12, INK)
    for dx in (-14, 0, 14):
        rect(cx + dx - 2, cy + r * 0.95, 4, 34, GOLD)


def steam_curl(x, y, h, w, col=STEAM, sway=26):
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((x + sway * math.sin(t * 5.2), y - h * t))
    stroke(pts, w, w * 0.35, col)


def bowl(cx, cy, r, body=TEAL, rim=WHITE):
    """Ramen bowl seen slightly from above; cy = broth centre."""
    ellipse(cx, cy + r * 0.52, r * 0.42, r * 0.16, INK)          # foot shadow base
    polygon([(cx - r, cy), (cx + r, cy), (cx + r * 0.62, cy + r * 0.78),
             (cx - r * 0.62, cy + r * 0.78)], body)
    arc(cx, cy + r * 0.1, r * 0.86, r * 0.62, 0.15, math.pi - 0.15, 7, C("ffffff"))
    ellipse(cx, cy, r, r * 0.34, rim)
    ellipse(cx, cy, r * 0.9, r * 0.29, BROTH)
    ellipse(cx - r * 0.25, cy - r * 0.05, r * 0.4, r * 0.13, C("ffd166"))
    # noodle swirls
    for dx, dy, rr in ((-0.35, 0.02, 0.2), (0.05, 0.08, 0.24), (0.42, -0.02, 0.17)):
        arc(cx + dx * r, cy + dy * r, rr * r, rr * r * 0.45, 0, 5.6, 6, NOODLE)
    # egg half + narutomaki + greens
    ellipse(cx + r * 0.52, cy + r * 0.1, r * 0.17, r * 0.11, WHITE)
    ellipse(cx + r * 0.52, cy + r * 0.1, r * 0.09, r * 0.06, C("ff9f1c"))
    ellipse(cx - r * 0.58, cy + r * 0.08, r * 0.14, r * 0.1, WHITE)
    arc(cx - r * 0.58, cy + r * 0.08, r * 0.07, r * 0.05, 0, 6.0, 5, PINK)
    for dx in (-0.1, 0.18, 0.3):
        ellipse(cx + dx * r, cy - r * 0.14, 7, 5, GREEN)


def tentacle(p0, p1, p2, p3, w=54):
    curve(p0, p1, p2, p3, w + 14, 30, INK)       # outline pass
    curve(p0, p1, p2, p3, w, 20, OCTO)
    # suckers along underside
    pts = bez(p0, p1, p2, p3, 48)
    for i in range(10, 46, 6):
        x, y = pts[i]
        ellipse(x, y + 8, 7, 5, CREAM)


def scene():
    background()
    lantern(150, 168, 74, C("e85447"), C("b93327"))
    lantern(874, 168, 74, C("f2a03d"), C("c97a24"))
    lantern(512, 128, 58, C("e85447"), C("b93327"))

    # ---- back tentacles (behind head / counter) ----
    tentacle((430, 560), (300, 470), (210, 380), (168, 300))          # to ladle, upper left
    tentacle((600, 560), (730, 460), (820, 380), (856, 292))          # to seasoning, upper right
    tentacle((410, 600), (250, 600), (150, 640), (104, 700))          # tray, left
    tentacle((620, 600), (780, 590), (880, 620), (922, 676))          # bell / timer, right

    # ---- counter ----
    rect(0, 706, W, 318, WOOD)
    rect(0, 706, W, 26, WOOD_L)
    rect(0, 732, W, 8, WOOD_D)
    for x in range(30, W, 128):
        rect(x, 760, 6, 240, WOOD_D)
    rect(0, 966, W, 58, C("4e2c17"))
    # counter glow strip
    rect(0, 706, W, 6, GOLD)

    # ---- octopus body / apron behind counter ----
    ellipse(512, 640, 190, 150, OCTO_D)
    polygon([(420, 560), (604, 560), (640, 730), (384, 730)], TEAL)   # apron
    polygon([(420, 560), (604, 560), (616, 640), (408, 640)], TEAL_D)
    rect(452, 656, 120, 54, WHITE)                                     # apron pocket
    stroke([(512, 700), (512, 668)], 9, 9, WOOD_D)                     # spoon in pocket
    ellipse(512, 660, 14, 11, C("c8ccd2"))

    # ---- head ----
    ellipse(512, 408, 216, 202, INK)
    ellipse(512, 402, 206, 193, OCTO)
    ellipse(438, 300, 96, 66, OCTO_L)                                  # top light
    for dx, dy, r in ((-150, -70, 16), (150, -86, 13), (-172, 30, 12), (172, 16, 15), (96, -140, 11)):
        ellipse(512 + dx, 402 + dy, r, r * 0.8, OCTO_D)                # spots
    ellipse(378, 472, 44, 28, PINK)                                    # cheeks
    ellipse(646, 472, 44, 28, PINK)
    # eyes: focused, glancing right toward the rush
    for ex in (440, 584):
        ellipse(ex, 428, 37, 44, WHITE)
        ellipse(ex + 13, 434, 19, 24, INK)
        ellipse(ex + 20, 424, 7, 9, WHITE)
    # determined brows
    stroke([(398, 378), (440, 392), (480, 386)], 15, 15, INK)
    stroke([(626, 378), (584, 392), (544, 386)], 15, 15, INK)
    # small open "order up!" mouth + sweat drop (humour)
    ellipse(512, 512, 30, 36, INK)
    ellipse(512, 528, 20, 16, C("e56b6b"))
    polygon([(724, 300), (748, 344), (700, 344)], C("9fd8e8"))
    ellipse(724, 348, 24, 20, C("9fd8e8"))
    ellipse(716, 340, 7, 10, WHITE)

    # headband (hachimaki) with flying tails
    curve((706, 308), (772, 272), (812, 282), (828, 322), 40, 30, INK)
    curve((706, 308), (772, 272), (812, 282), (828, 322), 30, 20, WHITE)
    curve((710, 344), (776, 340), (812, 362), (818, 398), 38, 28, INK)
    curve((710, 344), (776, 340), (812, 362), (818, 398), 28, 18, C("f0e2cc"))
    arc(512, 410, 210, 196, math.pi * 1.12, math.pi * 1.88, 44, INK)
    arc(512, 410, 210, 196, math.pi * 1.12, math.pi * 1.88, 34, WHITE)
    ellipse(512, 232, 27, 24, RED)
    arc(512, 232, 27, 24, 0, 6.29, 4, C("a52a20"))

    # ---- front tentacles with jobs ----
    # 1) ladle over the big pot (upper left tip)
    stroke([(168, 300), (150, 392)], 13, 13, WOOD_D)
    ellipse(146, 414, 42, 30, C("c8ccd2")); ellipse(146, 406, 34, 20, BROTH)
    curve((146, 430), (146, 470), (160, 500), (176, 528), 9, 5, BROTH)  # pouring stream
    # 2) seasoning shaker (upper right) + falling specks
    polygon([(826, 240), (888, 240), (896, 304), (818, 304)], INK)
    polygon([(832, 246), (882, 246), (889, 298), (825, 298)], RED)
    rect(828, 224, 58, 20, WHITE)
    ellipse(857, 272, 17, 17, WHITE); ellipse(857, 272, 9, 9, GOLD)
    for dx, dy in ((-30, 40), (-8, 66), (16, 48), (-20, 96), (6, 110), (28, 88)):
        ellipse(856 + dx, 300 + dy, 5, 7, RED)
    # 3) tray with bowl, left
    ellipse(104, 712, 96, 20, WOOD_D); ellipse(104, 706, 96, 18, WOOD_L)
    bowl(104, 664, 62)
    steam_curl(84, 640, 74, 13); steam_curl(126, 642, 88, 11, STEAM2)
    # 4) service bell, right
    ellipse(922, 702, 58, 16, INK)
    polygon([(874, 700), (880, 664), (900, 644), (944, 644), (964, 664), (970, 700)], GOLD)
    ellipse(908, 668, 16, 22, C("ffe1a1"))
    ellipse(922, 640, 12, 12, INK)
    for a in (-0.7, 0, 0.7):  # ring marks
        arc(922, 668, 74, 58, -math.pi / 2 + a - 0.22, -math.pi / 2 + a + 0.22, 7, GOLD)

    # 5) chopsticks lifting noodles from the pot (tip at the sticks)
    tentacle((452, 630), (370, 660), (318, 690), (292, 726), 48)
    # 6) towel wiping counter, lower left (towel first, tip presses on it)
    polygon([(96, 884), (258, 864), (278, 936), (112, 956)], WHITE)
    polygon([(96, 884), (258, 864), (264, 894), (102, 914)], TEAL)
    tentacle((460, 680), (340, 790), (238, 862), (182, 892), 46)
    # 7) serving toward the cat, lower right (curls along the counter)
    tentacle((566, 680), (668, 782), (700, 856), (742, 884), 46)
    # 8) catching a falling egg, mid right (extra story beat)
    tentacle((648, 560), (756, 560), (824, 596), (830, 652), 44)
    ellipse(830, 612, 24, 30, WHITE); ellipse(822, 602, 8, 11, C("fffdf5"))
    curve((830, 540), (818, 566), (824, 578), (830, 574), 5, 5, STEAM2)

    # ---- big steaming pot, left-centre foreground ----
    ellipse(300, 858, 150, 34, INK)
    polygon([(158, 760), (442, 760), (420, 884), (180, 884)], C("4a4f57"))
    polygon([(158, 760), (250, 760), (238, 884), (180, 884)], C("666d78"))
    ellipse(300, 760, 142, 40, C("2f333a"))
    ellipse(300, 758, 128, 34, BROTH)
    ellipse(262, 750, 56, 15, C("ffd166"))
    for dx, dy in ((-70, 0), (-20, 8), (36, -4), (78, 6)):
        arc(300 + dx, 758 + dy, 26, 10, 0, 5.8, 7, NOODLE)
    rect(140, 796, 26, 14, INK); rect(434, 796, 26, 14, INK)
    steam_curl(238, 724, 150, 20); steam_curl(308, 716, 190, 24)
    steam_curl(372, 726, 140, 17, STEAM2)

    # chopsticks + noodle lift over pot
    stroke([(286, 730), (336, 692)], 11, 7, WOOD_D)
    stroke([(300, 742), (354, 700)], 11, 7, C("5a3a1e"))
    for i, dx in enumerate((-16, -6, 4, 14)):
        pts = [(338 + dx, 700 + i * 3), (330 + dx, 748), (344 + dx, 792), (334 + dx, 838)]
        stroke(pts, 8, 8, NOODLE)

    # ---- bowls on the counter ----
    bowl(560, 838, 104)
    steam_curl(528, 800, 96, 15); steam_curl(592, 802, 116, 13, STEAM2)
    bowl(772, 852, 82, RED)
    steam_curl(772, 818, 84, 13)
    # small side dishes
    ellipse(452, 942, 52, 18, WHITE); ellipse(452, 938, 40, 13, GREEN)
    ellipse(668, 952, 46, 16, WHITE); ellipse(668, 948, 34, 11, PINK)

    # ---- cat customer, bottom right (humour, waiting patiently) ----
    ellipse(918, 946, 66, 58, C("f2a65a"))
    polygon([(872, 908), (884, 856), (912, 896)], C("f2a65a"))
    polygon([(964, 908), (952, 856), (924, 896)], C("f2a65a"))
    polygon([(880, 900), (888, 872), (902, 894)], PINK)
    polygon([(956, 900), (948, 872), (934, 894)], PINK)
    for ex in (894, 942):
        ellipse(ex, 938, 10, 13, INK); ellipse(ex + 3, 933, 3, 4, WHITE)
    polygon([(912, 958), (924, 958), (918, 966)], RED)
    arc(918, 962, 16, 12, 0.2, math.pi - 0.2, 5, INK)
    for sgn in (-1, 1):
        stroke([(918 + sgn * 34, 956), (918 + sgn * 66, 950)], 4, 4, WHITE)
        stroke([(918 + sgn * 34, 966), (918 + sgn * 64, 970)], 4, 4, WHITE)
    ellipse(866, 986, 26, 16, C("f2a65a"))  # paw on counter

    # thin warm frame to finish the square
    for i, col in enumerate((INK, GOLD, INK)):
        t = 4 + i * 5
        rect(0, t, W, 3, col); rect(0, H - t - 3, W, 3, col)
        rect(t, 0, 3, H, col); rect(W - t - 3, 0, 3, H, col)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * CW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += buf[i]; acc[1] += buf[i + 1]; acc[2] += buf[i + 2]
            n = S * S
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    scene()
    write_png("/output/entry.png")
    print("wrote /output/entry.png")
