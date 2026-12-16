import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2
CW = W * SS
CH = H * SS
px = bytearray(CW * CH * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(x, y, col, a=1.0):
    if x < 0 or y < 0 or x >= CW or y >= CH or a <= 0:
        return
    if a > 1:
        a = 1.0
    i = (y * CW + x) * 3
    px[i] = clamp(px[i] * (1 - a) + col[0] * a)
    px[i + 1] = clamp(px[i + 1] * (1 - a) + col[1] * a)
    px[i + 2] = clamp(px[i + 2] * (1 - a) + col[2] * a)


def rect(x0, y0, x1, y1, col, a=1.0):
    for y in range(int(y0 * SS), int(y1 * SS)):
        for x in range(int(x0 * SS), int(x1 * SS)):
            blend(x, y, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    cr = math.cos(rot)
    sr = math.sin(rot)
    ext = max(rx, ry) + 2
    r0, g0, b0 = col
    buf = px
    for y in range(max(0, int((cy - ext) * SS)), min(CH, int((cy + ext) * SS))):
        dy = y / SS - cy
        row = y * CW * 3
        for x in range(max(0, int((cx - ext) * SS)), min(CW, int((cx + ext) * SS))):
            dx = x / SS - cx
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            d = u * u + v * v
            if d < 1.0:
                aa = a if d < 0.93 else a * (1.0 - d) * 14
                if aa > 1:
                    aa = 1.0
                i = row + x * 3
                ia = 1 - aa
                buf[i] = int(buf[i] * ia + r0 * aa)
                buf[i + 1] = int(buf[i + 1] * ia + g0 * aa)
                buf[i + 2] = int(buf[i + 2] * ia + b0 * aa)


def ring(cx, cy, rx, ry, thick, col, a=1.0, rot=0.0, a0=0.0, a1=6.2832):
    steps = 220
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        lx = rx * math.cos(t)
        ly = ry * math.sin(t)
        x = cx + lx * math.cos(rot) - ly * math.sin(rot)
        y = cy + lx * math.sin(rot) + ly * math.cos(rot)
        ellipse(x, y, thick, thick, col, a)


def polygon(points, col, a=1.0):
    ys = [p[1] for p in points]
    y0 = int(min(ys) * SS)
    y1 = int(max(ys) * SS)
    n = len(points)
    for y in range(y0, y1):
        fy = y / SS
        nodes = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= fy < yy2) or (yy2 <= fy < yy1):
                nodes.append(x1 + (fy - yy1) * (x2 - x1) / (yy2 - yy1))
        nodes.sort()
        for j in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[j] * SS), int(nodes[j + 1] * SS)):
                blend(x, y, col, a)


def line(x1, y1, x2, y2, thick, col, a=1.0):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick, thick, col, a)


def curve(p0, p1, p2, p3, thick, col, a=1.0, taper=0.0):
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        r = thick * (1 - taper * t)
        ellipse(x, y, r, r, col, a)


def heart(cx, cy, scale, col, a=1.0, rot=0.0, squash=1.0):
    pts = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        hx = 16 * math.sin(t) ** 3
        hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        hx = hx * (1.22 if hx > 0 else 0.78)
        ly = -hy * squash
        pts.append((cx + (hx * math.cos(rot) - ly * math.sin(rot)) * scale / 16,
                    cy + (hx * math.sin(rot) + ly * math.cos(rot)) * scale / 16))
    polygon(pts, col, a)


CREAM = (255, 243, 214)
INK = (74, 44, 32)


def background():
    for y in range(CH):
        t = y / CH
        col = (int(255 - 38 * t), int(226 - 52 * t), int(178 - 58 * t))
        for x in range(CW):
            i = (y * CW + x) * 3
            px[i], px[i + 1], px[i + 2] = col
    ellipse(512, 300, 560, 330, (255, 238, 196), 0.55)
    # arched morning window, left
    polygon([(70, 560), (70, 250), (120, 130), (235, 90), (330, 150), (355, 260), (355, 560)], (255, 214, 150))
    polygon([(92, 545), (92, 260), (135, 155), (232, 118), (312, 168), (333, 268), (333, 545)], (188, 224, 232))
    ellipse(258, 205, 52, 52, (255, 226, 130))
    ellipse(258, 205, 72, 72, (255, 226, 130), 0.28)
    for cx, cy, s in [(150, 300, 1.0), (285, 350, 0.75), (175, 430, 0.6)]:
        ellipse(cx, cy, 58 * s, 24 * s, (255, 250, 238), 0.92)
        ellipse(cx + 34 * s, cy - 14 * s, 38 * s, 22 * s, (255, 250, 238), 0.92)
    line(212, 112, 212, 545, 7, (196, 128, 84))
    line(92, 345, 333, 345, 7, (196, 128, 84))
    # menu board, right
    rect(742, 92, 962, 330, (84, 62, 52))
    rect(758, 108, 946, 314, (66, 84, 78))
    line(790, 150, 915, 150, 5, (255, 240, 200), 0.9)
    for i, wd in enumerate([96, 70, 112, 58]):
        line(790, 195 + i * 34, 790 + wd, 195 + i * 34, 4, (240, 235, 210), 0.75)
    heart(905, 262, 26, (255, 170, 150), 0.95, rot=0.35)
    # bunting
    curve((360, 60), (520, 130), (700, 130), (760, 70), 3, (150, 96, 64))
    cols = [(232, 116, 98), (244, 183, 97), (120, 178, 160), (240, 150, 170), (150, 180, 220)]
    for i in range(7):
        t = i / 6
        x = 390 + t * 340
        y = 78 + math.sin(t * math.pi) * 42
        polygon([(x - 24, y), (x + 24, y), (x, y + 52)], cols[i % 5])
    # hanging lamps
    for lx in (470, 665):
        line(lx, 0, lx, 105, 4, (120, 80, 58))
        polygon([(lx - 52, 160), (lx + 52, 160), (lx + 24, 102), (lx - 24, 102)], (214, 120, 84))
        ellipse(lx, 168, 34, 18, (255, 224, 140))
        ellipse(lx, 190, 95, 55, (255, 220, 140), 0.20)
    # counter
    rect(0, 790, 1024, 1024, (166, 104, 70))
    rect(0, 790, 1024, 826, (196, 132, 88))
    for i in range(9):
        line(30 + i * 120, 880, 110 + i * 120, 880, 5, (140, 84, 54), 0.55)
        line(0, 950 + (i % 2) * 26, 1024, 950 + (i % 2) * 26, 4, (140, 84, 54), 0.35)


def owl():
    # soft shadow
    ellipse(400, 812, 235, 34, (120, 66, 40), 0.30)
    # tail feathers peeking left
    for i, ang in enumerate([-0.5, -0.15, 0.2]):
        ellipse(196, 700 + i * 38, 78, 26, (128, 84, 56), 1.0, rot=ang)
    # body
    ellipse(400, 560, 205, 258, (156, 102, 66))
    ellipse(400, 560, 205, 258, (176, 118, 78), 0.45, rot=0.2)
    # ruffled feather spikes around the head
    for i in range(14):
        t = math.pi * (0.95 + i * 0.085)
        bx = 400 + 178 * math.cos(t)
        by = 400 + 168 * math.sin(t)
        tx = 400 + 208 * math.cos(t + 0.06)
        ty = 400 + 194 * math.sin(t + 0.06)
        polygon([(bx - 16, by + 10), (bx + 16, by + 10), (tx, ty)], (140, 90, 58))
    # ear tufts, one drooping sleepily
    polygon([(262, 300), (300, 168), (356, 268)], (140, 90, 58))
    polygon([(470, 262), (565, 215), (522, 330)], (140, 90, 58))
    polygon([(282, 282), (304, 205), (338, 264)], (214, 150, 104))
    # face disc
    ellipse(400, 405, 158, 142, (255, 236, 198))
    ellipse(335, 398, 82, 88, (255, 244, 214))
    ellipse(468, 398, 82, 88, (255, 244, 214))
    # speckles on forehead
    for sx, sy in [(360, 300), (405, 288), (448, 302), (382, 322), (428, 320)]:
        ellipse(sx, sy, 9, 6, (196, 140, 92), 0.8, rot=0.4)
    # left eye wide and earnest
    ellipse(335, 405, 47, 52, (255, 255, 250))
    ellipse(342, 410, 27, 31, (52, 34, 28))
    ellipse(352, 396, 10, 12, (255, 255, 255))
    ellipse(330, 424, 5, 6, (255, 255, 255), 0.9)
    ring(335, 405, 47, 52, 5, INK, 0.85)
    # right eye half shut, heavy lid
    ellipse(468, 405, 47, 52, (255, 255, 250))
    ellipse(461, 418, 24, 27, (52, 34, 28))
    ellipse(452, 408, 8, 9, (255, 255, 255))
    polygon([(418, 372), (518, 360), (520, 414), (470, 428), (420, 416)], (214, 158, 106))
    curve((420, 414), (455, 432), (490, 430), (518, 408), 6, INK)
    for i in range(3):
        line(492 + i * 13, 420 + i * 2, 506 + i * 14, 438 + i * 3, 4, INK, 0.8)
    # raised worried brow over open eye, flat brow over sleepy eye
    curve((292, 338), (322, 318), (356, 318), (380, 334), 7, INK, 0.9)
    curve((428, 344), (462, 336), (496, 338), (516, 350), 7, INK, 0.9)
    # blush and tiny beak, tongue tip of concentration
    ellipse(292, 472, 34, 18, (248, 158, 140), 0.65, rot=-0.2)
    ellipse(512, 472, 34, 18, (248, 158, 140), 0.65, rot=0.2)
    polygon([(378, 452), (426, 452), (402, 492)], (244, 164, 66))
    polygon([(388, 452), (416, 452), (402, 478)], (255, 190, 92))
    ellipse(402, 496, 13, 9, (244, 130, 140))
    # sleepy Zzz drifting up
    for zx, zy, s in [(590, 300, 0.7), (640, 238, 1.0), (702, 162, 1.35)]:
        line(zx - 18 * s, zy - 16 * s, zx + 18 * s, zy - 16 * s, 6 * s, (110, 130, 180), 0.9)
        line(zx + 18 * s, zy - 16 * s, zx - 18 * s, zy + 16 * s, 6 * s, (110, 130, 180), 0.9)
        line(zx - 18 * s, zy + 16 * s, zx + 18 * s, zy + 16 * s, 6 * s, (110, 130, 180), 0.9)


def apron_and_wings():
    # belly
    ellipse(400, 660, 140, 150, (255, 236, 198))
    for row in range(4):
        for col_i in range(4):
            sx = 330 + col_i * 46 + (row % 2) * 20
            sy = 590 + row * 52
            ring(sx, sy, 17, 12, 4, (214, 160, 108), 0.75, a0=0.15, a1=3.0)
    # apron: teal bib and skirt over the belly
    polygon([(322, 528), (478, 528), (520, 800), (282, 800)], (74, 150, 146))
    polygon([(322, 528), (478, 528), (492, 640), (310, 640)], (88, 166, 160))
    line(330, 528, 318, 482, 10, (74, 150, 146))
    line(470, 528, 484, 482, 10, (74, 150, 146))
    curve((300, 652), (380, 676), (440, 676), (508, 650), 8, (52, 116, 112))
    # pocket with a tiny spoon and heart stitch
    polygon([(356, 692), (448, 692), (440, 772), (364, 772)], (62, 132, 128))
    line(356, 692, 448, 692, 6, (255, 240, 200), 0.85)
    heart(402, 734, 30, (255, 214, 150), 0.95, rot=0.3)
    line(452, 700, 486, 640, 7, (200, 205, 215))
    ellipse(490, 632, 13, 18, (215, 220, 228), 1.0, rot=0.5)
    # left wing tucked at its side, holding a cloth
    ellipse(232, 620, 62, 128, (140, 90, 58), 1.0, rot=0.35)
    ellipse(238, 640, 44, 96, (164, 110, 72), 1.0, rot=0.35)
    polygon([(196, 720), (268, 706), (282, 786), (214, 800)], (255, 248, 230))
    line(214, 742, 272, 732, 5, (232, 150, 130), 0.8)
    line(220, 766, 278, 756, 5, (232, 150, 130), 0.8)
    # feet on the counter
    for fx in (322, 478):
        for toe in (-26, 0, 26):
            ellipse(fx + toe, 812, 17, 11, (244, 164, 66))
    # right wing stretched out, gripping the pitcher handle
    ellipse(548, 560, 118, 52, (140, 90, 58), 1.0, rot=-0.42)
    ellipse(556, 556, 92, 38, (164, 110, 72), 1.0, rot=-0.42)
    for i in range(3):
        curve((520, 540 + i * 22), (570, 522 + i * 24), (610, 512 + i * 24), (642, 500 + i * 22),
              5, (120, 76, 48), 0.7)


def pitcher_and_mug():
    # milk stream first, behind pitcher lip and into the mug
    curve((742, 512), (760, 580), (748, 640), (758, 700), 9, (255, 252, 244), 0.95, taper=0.45)
    curve((742, 512), (752, 585), (744, 645), (754, 698), 4, (255, 255, 255), 0.9, taper=0.4)
    for dx, dy, r in [(736, 560, 6), (770, 610, 5), (740, 655, 5), (782, 688, 6)]:
        ellipse(dx, dy, r, r + 3, (255, 252, 244), 0.9)
    # tilted steel pitcher
    polygon([(640, 470), (748, 512), (716, 640), (618, 606)], (196, 204, 214))
    polygon([(640, 470), (700, 494), (682, 626), (618, 606)], (222, 228, 236))
    ellipse(694, 491, 58, 20, (238, 242, 248), 1.0, rot=0.38)
    ellipse(694, 491, 44, 13, (255, 252, 244), 1.0, rot=0.38)
    polygon([(716, 500), (762, 512), (730, 540)], (210, 218, 228))
    curve((626, 500), (566, 520), (566, 592), (624, 600), 13, (168, 178, 192))
    curve((640, 560), (672, 576), (700, 584), (722, 580), 5, (255, 255, 255), 0.65)
    # wing tips wrapped over the handle
    for i in range(3):
        ellipse(606 + i * 8, 522 + i * 26, 26, 15, (150, 98, 62), 1.0, rot=-0.5)
    # big ceramic mug in the foreground
    ellipse(790, 928, 185, 30, (120, 66, 40), 0.30)
    ellipse(790, 918, 178, 34, (255, 240, 216))
    ellipse(790, 912, 150, 26, (240, 216, 184))
    curve((918, 770), (1002, 790), (1006, 880), (920, 896), 26, (214, 96, 84))
    polygon([(640, 720), (940, 720), (916, 910), (664, 910)], (232, 110, 94))
    polygon([(640, 720), (730, 720), (716, 910), (664, 910)], (244, 134, 112))
    ellipse(790, 720, 150, 44, (250, 140, 118))
    ellipse(790, 720, 134, 36, (146, 88, 52))
    ellipse(790, 720, 134, 36, (168, 106, 64), 0.55)
    # the hilariously crooked heart: one fat lobe, one skinny, leaning hard
    heart(790, 722, 66, (255, 246, 226), 0.98, rot=0.42, squash=0.58)
    heart(798, 718, 38, (255, 252, 240), 0.9, rot=0.42, squash=0.58)
    ellipse(716, 706, 16, 7, (255, 246, 226), 0.85, rot=-0.4)
    ellipse(884, 742, 12, 6, (255, 246, 226), 0.8, rot=0.5)
    # foam splodge that missed, on the saucer
    ellipse(668, 916, 26, 9, (255, 246, 226), 0.95)
    ellipse(700, 926, 13, 6, (255, 246, 226), 0.9)
    # steam curls
    for sx, ph in [(716, 0.0), (800, 1.4), (876, 2.6)]:
        pts = []
        for i in range(41):
            t = i / 40
            pts.append((sx + 22 * math.sin(ph + t * 5.2), 668 - t * 118))
        for i in range(len(pts) - 1):
            line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 6, (255, 255, 255), 0.55)
    # croissant on a plate, far left of the counter
    ellipse(128, 918, 104, 24, (255, 240, 216))
    for i, (cx, cy, rx, ry, rot) in enumerate([
            (74, 892, 34, 22, 0.6), (112, 878, 40, 27, 0.25), (154, 876, 40, 27, -0.2),
            (190, 890, 32, 21, -0.55)]):
        ellipse(cx, cy, rx, ry, (222, 156, 84), 1.0, rot=rot)
        ellipse(cx - 6, cy - 8, rx * 0.55, ry * 0.5, (240, 186, 112), 0.9, rot=rot)
    # scattered coffee beans
    for bx, by, rot in [(560, 916, 0.4), (606, 940, -0.3), (520, 952, 0.9), (958, 952, 0.2)]:
        ellipse(bx, by, 17, 12, (110, 66, 42), 1.0, rot=rot)
        line(bx - 12 * math.cos(rot), by - 12 * math.sin(rot),
             bx + 12 * math.cos(rot), by + 12 * math.sin(rot), 3, (74, 42, 28), 0.9)


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]
                    g += px[i + 1]
                    b += px[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    owl()
    apron_and_wings()
    pitcher_and_mug()
    save_png("/output/entry.png")


if __name__ == "__main__":
    main()
