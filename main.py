#!/usr/bin/env python3
"""One image: a snowman patiently queuing for hot coffee.

Gag chosen from three drafted in-session:
  1. CHOSEN - He is already melting in line: a puddle trail behind him,
     a drooping carrot, coins ready in his twig hand, eyes locked on the
     giant steaming mug at the counter, while a penguin ahead of him
     waits completely unfazed.
  2. Rejected - pointing at an extra-hot size chart (needs lettering).
  3. Rejected - wearing sunglasses indoors (queue reads too slowly).
Pure standard library. Draws at 2x and box-downsamples for clean edges,
then writes a 1024x1024 PNG by hand to /output/entry.png.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
px = bytearray(SW * SH * 3)


def blend(i, r, g, b, a):
    if a >= 255:
        px[i], px[i + 1], px[i + 2] = r, g, b
    elif a > 0:
        ia = 255 - a
        px[i] = (r * a + px[i] * ia) // 255
        px[i + 1] = (g * a + px[i + 1] * ia) // 255
        px[i + 2] = (b * a + px[i + 2] * ia) // 255


def fill_rows(y0, y1, top, bottom):
    for y in range(max(0, y0), min(SH, y1)):
        t = (y - y0) / max(1, y1 - y0)
        r = int(top[0] + (bottom[0] - top[0]) * t)
        g = int(top[1] + (bottom[1] - top[1]) * t)
        b = int(top[2] + (bottom[2] - top[2]) * t)
        row = bytes((r, g, b)) * SW
        px[y * SW * 3:(y + 1) * SW * 3] = row


def shape(x0, y0, x1, y1, test, color, alpha=255):
    xa, xb = max(0, int(x0 * SS)), min(SW, int(x1 * SS) + 1)
    ya, yb = max(0, int(y0 * SS)), min(SH, int(y1 * SS) + 1)
    r, g, b = color
    for yy in range(ya, yb):
        fy = (yy + 0.5) / SS
        base = yy * SW * 3
        for xx in range(xa, xb):
            if test((xx + 0.5) / SS, fy):
                blend(base + xx * 3, r, g, b, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    shape(cx - rx, cy - ry, cx + rx, cy + ry,
          lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1,
          color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def rect(x0, y0, x1, y1, color, alpha=255):
    shape(x0, y0, x1, y1, lambda x, y: True, color, alpha)


def rrect(x0, y0, x1, y1, rad, color, alpha=255):
    def test(x, y):
        qx = min(max(x, x0 + rad), x1 - rad)
        qy = min(max(y, y0 + rad), y1 - rad)
        return (x - qx) ** 2 + (y - qy) ** 2 <= rad * rad
    shape(x0, y0, x1, y1, test, color, alpha)


def poly(points, color, alpha=255):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    edges = list(zip(points, points[1:] + points[:1]))

    def test(x, y):
        inside = False
        for (ax, ay), (bx, by) in edges:
            if (ay > y) != (by > y):
                if x < (bx - ax) * (y - ay) / (by - ay) + ax:
                    inside = not inside
        return inside
    shape(min(xs), min(ys), max(xs), max(ys), test, color, alpha)


def seg(ax, ay, bx, by, width, color, alpha=255):
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy or 1.0
    hw = width / 2

    def test(x, y):
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / length2))
        return (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 <= hw * hw
    shape(min(ax, bx) - hw, min(ay, by) - hw,
          max(ax, bx) + hw, max(ay, by) + hw, test, color, alpha)


def curve(points, width, color, alpha=255):
    for a, b in zip(points, points[1:]):
        seg(a[0], a[1], b[0], b[1], width, color, alpha)
    for p in points:
        circle(p[0], p[1], width / 2, color, alpha)


def ring(cx, cy, r, width, color, alpha=255, a0=0, a1=360):
    def test(x, y):
        d = math.hypot(x - cx, y - cy)
        if abs(d - r) > width / 2:
            return False
        ang = math.degrees(math.atan2(y - cy, x - cx)) % 360
        return a0 <= ang <= a1 if a0 <= a1 else ang >= a0 or ang <= a1
    shape(cx - r - width, cy - r - width, cx + r + width, cy + r + width,
          test, color, alpha)


# Palette
TEAL_D, TEAL = (24, 74, 82), (52, 128, 133)
CREAM, PAPER = (255, 243, 214), (255, 250, 238)
WOOD_D, WOOD, WOOD_L = (92, 52, 32), (146, 86, 48), (196, 128, 74)
RED, RED_D = (205, 52, 48), (154, 34, 38)
SNOW, SNOW_SH, ICE = (252, 254, 255), (196, 224, 238), (140, 205, 232)
INK, BROWN = (38, 34, 40), (84, 52, 36)
GOLD, ORANGE = (246, 190, 64), (240, 116, 32)
SKIN, HAIR = (244, 190, 148), (70, 42, 34)


def background():
    fill_rows(0, 730 * SS, TEAL_D, TEAL)
    fill_rows(730 * SS, SH, (168, 104, 62), (116, 68, 40))
    # warm glow behind the counter
    ellipse(850, 330, 330, 330, (255, 214, 140), 42)
    ellipse(850, 330, 210, 210, (255, 224, 160), 42)
    # floor boards
    for i in range(7):
        y = 762 + i * 40
        seg(0, y, 1024, y - 18, 5, (96, 56, 34), 120)
    # hanging lamps
    for lx in (150, 430, 710):
        seg(lx, 0, lx, 86, 7, INK)
        poly([(lx - 58, 140), (lx + 58, 140), (lx + 26, 82), (lx - 26, 82)], RED_D)
        circle(lx, 146, 24, (255, 224, 150))
        ellipse(lx, 158, 70, 34, (255, 220, 140), 26)
    # menu board (cup pictogram only, no lettering)
    rrect(742, 92, 992, 300, 18, (30, 46, 52))
    rrect(742, 92, 992, 300, 18, (30, 46, 52))
    ring(867, 92, 0, 1, INK)  # no-op keeps board edge crisp in downsample
    for i, yy in enumerate((128, 168, 208)):
        circle(782, yy, 9, GOLD)
        rrect(806, yy - 7, 806 + 120 - i * 26, yy + 7, 7, (210, 226, 224), 170)
    # little cup icon on the board
    poly([(852, 238), (918, 238), (906, 282), (864, 282)], CREAM)
    ring(914, 258, 16, 9, CREAM, 255, 270, 90)
    curve([(872, 232), (865, 222), (865, 212), (872, 202), (878, 194)], 7, ICE)
    curve([(898, 232), (891, 222), (891, 212), (898, 202), (904, 194)], 7, ICE)
    # window with falling snow, far left
    rrect(34, 190, 238, 500, 16, (170, 216, 235))
    rrect(34, 190, 238, 500, 16, (170, 216, 235))
    rect(126, 190, 146, 500, WOOD_D)
    rect(34, 336, 238, 354, WOOD_D)
    for sx, sy, sr in [(70, 240, 9), (105, 300, 7), (185, 255, 10),
                       (205, 420, 8), (80, 440, 10), (180, 320, 6),
                       (60, 380, 6), (215, 470, 7)]:
        circle(sx, sy, sr, (255, 255, 255), 220)
    rrect(28, 496, 244, 518, 10, SNOW)
    # shelf with cups behind counter
    rect(700, 392, 1000, 410, WOOD_D)
    for i, cx in enumerate((740, 800, 860, 920, 972)):
        col = [RED, GOLD, TEAL, CREAM, RED][i]
        poly([(cx - 20, 356), (cx + 20, 356), (cx + 15, 392), (cx - 15, 392)], col)


def counter_and_barista():
    # barista behind counter, leaning forward with the giant mug
    ellipse(884, 560, 86, 118, (46, 96, 104))          # torso / apron base
    poly([(838, 500), (930, 500), (946, 660), (822, 660)], CREAM)  # apron
    seg(852, 500, 884, 560, 10, RED)
    seg(916, 500, 884, 560, 10, RED)
    circle(884, 428, 62, SKIN)                          # head
    ellipse(884, 382, 66, 40, HAIR)                     # hair cap
    circle(884, 348, 26, HAIR)                          # bun
    circle(862, 430, 7, INK)
    circle(906, 430, 7, INK)
    ring(884, 448, 20, 7, (170, 84, 60), 255, 20, 160)  # smile
    ellipse(840, 452, 14, 9, (244, 150, 130), 160)
    ellipse(928, 452, 14, 9, (244, 150, 130), 160)
    # arm reaching to the mug
    curve([(830, 545), (782, 585), (748, 600)], 34, (46, 96, 104))
    circle(742, 602, 20, SKIN)
    # counter block
    rect(668, 648, 1024, 912, WOOD)
    rect(648, 622, 1024, 656, WOOD_L)
    rect(648, 622, 1024, 634, (226, 164, 102))
    for x in range(716, 1024, 76):
        seg(x, 680, x, 890, 7, WOOD_D, 140)
    rect(668, 884, 1024, 912, WOOD_D)
    # pastry dome on the counter (far right)
    ellipse(958, 622, 58, 14, WOOD_D)
    ring(958, 622, 52, 6, ICE, 150, 180, 360)
    circle(940, 606, 17, (232, 164, 84))
    circle(972, 600, 20, (214, 128, 62))
    circle(958, 566, 8, GOLD)


def giant_mug():
    # the prize: an oversized steaming mug on the counter edge
    ellipse(742, 640, 92, 16, (70, 40, 26), 130)
    poly([(668, 512), (800, 512), (786, 638), (682, 638)], RED)
    poly([(668, 512), (716, 512), (710, 638), (682, 638)], RED_D)
    ellipse(734, 512, 66, 20, (255, 226, 190))
    ellipse(734, 512, 54, 15, (96, 52, 30))             # coffee surface
    ellipse(716, 508, 20, 6, (150, 96, 58))             # crema swirl
    ring(798, 574, 38, 20, RED, 255, 270, 90)           # handle
    # heart-free white band so the mug pops at thumbnail size
    poly([(676, 566), (792, 566), (788, 600), (680, 600)], CREAM)
    # steam: three separate soft curls, each waving in its own column
    # (kept apart so they never cross into an antler shape)
    for base_x, phase in [(706, 0.0), (758, 3.14)]:
        pts = []
        for i in range(17):
            t = i / 16
            pts.append((base_x + 12 * math.sin(phase + t * 5.4) - 8 * t,
                        494 - t * 178))
        curve(pts, 21, (255, 255, 255), 200)
        curve(pts, 10, (255, 255, 255), 230)


def person_behind():
    # bundled customer behind the snowman, checking a watch: queue depth
    ellipse(112, 918, 92, 20, (70, 40, 26), 120)
    poly([(58, 640), (168, 640), (188, 912), (38, 912)], (74, 88, 150))
    poly([(58, 640), (96, 640), (92, 912), (38, 912)], (56, 68, 122))
    circle(113, 566, 54, SKIN)
    ellipse(113, 524, 58, 36, RED_D)                    # woolly hat
    rrect(52, 530, 174, 556, 12, (255, 240, 220))       # fur brim
    circle(113, 492, 17, (255, 240, 220))               # pom-pom
    for by in (700, 760, 820):                          # coat buttons
        circle(118, by, 8, GOLD)
    circle(94, 570, 6, INK)
    circle(132, 570, 6, INK)
    seg(96, 596, 130, 592, 7, (150, 84, 60))            # flat mouth
    # arm bent up to look at a watch
    curve([(160, 690), (216, 726), (206, 668)], 32, (74, 88, 150))
    circle(204, 656, 19, SKIN)
    circle(196, 692, 17, GOLD)
    circle(196, 692, 12, PAPER)
    seg(196, 692, 196, 682, 4, INK)
    seg(196, 692, 204, 696, 4, INK)
    # scarf
    rrect(66, 606, 162, 640, 16, GOLD)


def penguin():
    # next in line: totally unfazed, coin ready, facing the counter
    ellipse(618, 918, 78, 17, (70, 40, 26), 120)
    ellipse(612, 782, 72, 118, (40, 46, 62))            # body
    ellipse(632, 806, 46, 88, PAPER)                    # belly toward counter
    circle(618, 664, 52, (40, 46, 62))                  # head
    ellipse(644, 676, 30, 34, PAPER)                    # face patch
    circle(646, 660, 7, INK)
    poly([(664, 678), (700, 690), (664, 702)], ORANGE)  # beak
    ellipse(566, 792, 20, 62, (40, 46, 62))             # flipper
    curve([(648, 760), (700, 742)], 26, (40, 46, 62))   # flipper out with coin
    circle(712, 738, 17, GOLD)
    circle(712, 738, 11, (255, 216, 110))
    ellipse(584, 904, 30, 13, ORANGE)                   # feet
    ellipse(648, 904, 30, 13, ORANGE)
    rrect(574, 700, 664, 730, 14, TEAL)                 # little scarf


def snowman():
    cx = 372
    # puddle trail: he has been melting all the way up the queue
    for px_, py_, rx, ry in [(150, 946, 66, 15), (232, 930, 54, 13),
                              (300, 950, 62, 14), (368, 928, 120, 24)]:
        ellipse(px_, py_, rx, ry, ICE, 190)
        ellipse(px_ - rx // 3, py_ - 4, rx // 3, ry // 2, (225, 244, 252), 200)
    # slumping body: each ball sagging a little further right
    ellipse(cx + 6, 812, 138, 112, SNOW_SH)
    ellipse(cx, 802, 138, 112, SNOW)
    ellipse(cx + 26, 646, 104, 92, SNOW_SH)
    ellipse(cx + 18, 636, 104, 92, SNOW)
    # melt drips running down the belly
    for dx, ln in [(-70, 66), (-18, 92), (44, 58)]:
        curve([(cx + dx, 716), (cx + dx + 4, 716 + ln)], 13, ICE, 200)
        circle(cx + dx + 4, 722 + ln, 10, ICE, 210)
    # coal buttons, slightly askew
    circle(cx + 30, 612, 11, INK)
    circle(cx + 22, 664, 11, INK)
    circle(cx + 34, 716, 11, INK)
    # twig arm reaching hopefully toward the counter
    curve([(cx + 96, 612), (cx + 168, 566), (cx + 214, 578)], 15, BROWN)
    seg(cx + 196, 572, cx + 228, 540, 10, BROWN)
    seg(cx + 202, 574, cx + 240, 566, 10, BROWN)
    seg(cx + 198, 578, cx + 230, 602, 10, BROWN)
    # twig arm down, clutching his coins
    curve([(cx - 88, 624), (cx - 152, 690), (cx - 160, 748)], 15, BROWN)
    seg(cx - 160, 748, cx - 192, 776, 10, BROWN)
    seg(cx - 158, 750, cx - 150, 788, 10, BROWN)
    seg(cx - 154, 748, cx - 120, 774, 10, BROWN)
    for gx, gy in [(cx - 168, 762), (cx - 140, 780), (cx - 154, 738)]:
        circle(gx, gy, 19, GOLD)
        circle(gx, gy, 12, (255, 216, 110))
    # head, tilted toward the coffee
    hx, hy = cx + 44, 452
    circle(hx + 8, hy + 8, 96, SNOW_SH)
    circle(hx, hy, 96, SNOW)
    # scarf: fat red wrap + tail fluttering back
    poly([(hx - 92, hy + 66), (hx - 196, hy + 108), (hx - 182, hy + 158),
          (hx - 84, hy + 112)], RED_D)
    for i in range(4):
        seg(hx - 190 + i * 4, hy + 112 + i * 12, hx - 214 + i * 4,
            hy + 128 + i * 12, 8, RED_D)
    rrect(hx - 96, hy + 62, hx + 98, hy + 116, 26, RED)
    rrect(hx - 96, hy + 62, hx + 98, hy + 84, 20, (228, 84, 74))
    # tilted top hat, sliding as he melts
    poly([(hx - 66, hy - 78), (hx + 38, hy - 112), (hx + 66, hy - 196),
          (hx - 34, hy - 164)], INK)
    poly([(hx - 58, hy - 96), (hx + 44, hy - 128), (hx + 50, hy - 108),
          (hx - 50, hy - 78)], RED)
    ellipse(hx - 14, hy - 80, 104, 24, INK)
    # eyes locked up-right on the steam, brows raised in longing
    circle(hx + 26, hy - 22, 11, INK)
    circle(hx + 72, hy - 30, 11, INK)
    circle(hx + 30, hy - 26, 4, (255, 255, 255))
    circle(hx + 76, hy - 34, 4, (255, 255, 255))
    curve([(hx + 8, hy - 44), (hx + 28, hy - 53), (hx + 46, hy - 46)], 9, INK)
    curve([(hx + 56, hy - 52), (hx + 76, hy - 60), (hx + 92, hy - 51)], 9, INK)
    # drooping carrot: heat has bent it downward, drip at the tip
    curve([(hx + 40, hy + 6), (hx + 104, hy + 2), (hx + 152, hy + 26),
           (hx + 172, hy + 58)], 30, ORANGE)
    curve([(hx + 40, hy + 6), (hx + 104, hy + 2), (hx + 152, hy + 26),
           (hx + 172, hy + 58)], 15, (248, 140, 52))
    seg(hx + 84, hy - 8, hx + 88, hy + 14, 7, (204, 88, 24))
    seg(hx + 126, hy + 4, hx + 134, hy + 28, 7, (204, 88, 24))
    circle(hx + 174, hy + 78, 10, ICE, 230)
    curve([(hx + 172, hy + 60), (hx + 174, hy + 74)], 8, ICE, 230)
    # small wavy mouth: holding it together, barely
    pts = [(hx + 6 + i * 13, hy + 48 + (7 if i % 2 else -7)) for i in range(5)]
    curve(pts, 8, INK)
    # melt drip off the chin + rosy cold cheeks
    curve([(hx - 44, hy + 66), (hx - 46, hy + 96)], 11, ICE, 210)
    circle(hx - 46, hy + 104, 9, ICE, 220)
    ellipse(hx - 58, hy + 30, 18, 12, (248, 170, 170), 170)
    # a bead of melt sliding from under the hat
    curve([(hx - 74, hy - 52), (hx - 80, hy - 6)], 10, ICE, 200)
    circle(hx - 80, hy + 4, 9, ICE, 215)


def foreground():
    # queue rope guiding the line to the counter
    for rx in (196, 512):
        ellipse(rx, 976, 42, 11, (70, 40, 26), 110)
        rect(rx - 7, 888, rx + 7, 972, GOLD)
        circle(rx, 882, 15, GOLD)
    pts = [(196 + i * 16, 894 + 30 * math.sin(math.pi * i / 20))
           for i in range(21)]
    curve(pts, 13, RED_D)
    pts = [(512 + i * 8, 894 + 20 * math.sin(math.pi * i / 20))
           for i in range(21)]
    curve(pts, 13, RED_D)
    # a few soft snow dots drifting in from the door side
    for sx, sy, sr in [(268, 250, 7), (520, 180, 6), (610, 300, 7),
                       (330, 140, 5), (560, 430, 5)]:
        circle(sx, sy, sr, (255, 255, 255), 170)


def render():
    background()
    counter_and_barista()
    giant_mug()
    person_behind()
    penguin()
    snowman()
    foreground()


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * SW * 3
        row1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = row0 + 2 * x * 3
            i1 = row1 + 2 * x * 3
            for c in range(3):
                raw.append((px[i0 + c] + px[i0 + 3 + c] +
                            px[i1 + c] + px[i1 + 3 + c]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    render()
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
