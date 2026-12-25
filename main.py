#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

make.fun program/v1 entry. Draws one square picture (1024x1024) of an
orange tabby house cat sitting upright and calm on a kitchen table beside
a freshly tipped-over coffee mug, wearing its most convincing innocent
face, with the caption "IT WAS LIKE THAT WHEN I GOT HERE." underneath.
Writes the picture to /output/entry.png.

Pure Python standard library only (struct + zlib PNG encoder), so it runs
in the grader sandbox with no third-party packages and no network.
"""

import os
import struct
import sys
import zlib

SIZE = 1024
OUT_PATH = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")


class Picture:
    """An RGB raster with small shape-drawing helpers."""

    def __init__(self, size=SIZE):
        self.size = size
        self.buf = bytearray(size * size * 3)

    def put(self, x, y, rgb):
        if 0 <= x < self.size and 0 <= y < self.size:
            i = (y * self.size + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = rgb

    def blend(self, x, y, rgb, amount):
        """Mix rgb into the pixel by amount (0.0 keeps the old pixel)."""
        if 0 <= x < self.size and 0 <= y < self.size:
            i = (y * self.size + x) * 3
            for k in range(3):
                self.buf[i + k] = int(
                    self.buf[i + k] + (rgb[k] - self.buf[i + k]) * amount
                )

    def rect(self, x0, y0, x1, y1, rgb):
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, self.size), min(y1, self.size)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.size + x0) * 3
            self.buf[i:i + len(row)] = row

    def shade(self, y0, y1, top_rgb, bottom_rgb):
        """Vertical gradient between two colours."""
        span = max(1, y1 - y0 - 1)
        for y in range(y0, y1):
            t = (y - y0) / span
            col = tuple(int(top_rgb[k] + (bottom_rgb[k] - top_rgb[k]) * t)
                        for k in range(3))
            self.rect(0, y, self.size, y + 1, col)

    def dot(self, cx, cy, r, rgb):
        rr = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            rest = rr - dy * dy
            if rest < 0:
                continue
            dx = int(rest ** 0.5)
            self.rect(cx - dx, y, cx + dx + 1, y + 1, rgb)

    def oval(self, cx, cy, rx, ry, rgb):
        for y in range(cy - ry, cy + ry + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = int(rx * (1 - t * t) ** 0.5)
            self.rect(cx - dx, y, cx + dx + 1, y + 1, rgb)

    def outline(self, cx, cy, r_out, r_in, rgb):
        for y in range(cy - r_out, cy + r_out + 1):
            for x in range(cx - r_out, cx + r_out + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if r_in * r_in <= d2 <= r_out * r_out:
                    self.put(x, y, rgb)

    def shape(self, points, rgb):
        """Scanline-filled polygon."""
        if len(points) < 3:
            return
        lo = max(min(p[1] for p in points), 0)
        hi = min(max(p[1] for p in points), self.size - 1)
        n = len(points)
        for y in range(lo, hi + 1):
            hits = []
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    hits.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            hits.sort()
            for k in range(0, len(hits) - 1, 2):
                self.rect(int(hits[k]), y, int(hits[k + 1]) + 1, y + 1, rgb)

    def stroke(self, x0, y0, x1, y1, width, rgb):
        steps = int(max(abs(x1 - x0), abs(y1 - y0), 1)) * 2 + 1
        r = max(1, width // 2)
        for s in range(steps + 1):
            t = s / steps
            self.dot(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t),
                     r, rgb)


def _png_chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def save_png(pic, path):
    raw = bytearray()
    stride = pic.size * 3
    for y in range(pic.size):
        raw.append(0)  # no filter on any scanline
        raw += pic.buf[y * stride:(y + 1) * stride]
    header = struct.pack(">IIBBBBB", pic.size, pic.size, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += _png_chunk(b"IHDR", header)
    data += _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    data += _png_chunk(b"IEND", b"")
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
    return len(data)


# ---------------------------------------------------------------- palette
WALL_TOP = (251, 239, 212)
WALL_BOTTOM = (237, 212, 165)
SUN_GLOW = (255, 245, 216)
TABLE_TOP = (178, 125, 71)
TABLE_BOTTOM = (144, 94, 49)
PLANK = (118, 74, 37)
EDGE_SHADOW = (88, 54, 27)

ORANGE = (233, 148, 61)
ORANGE_DARK = (196, 108, 29)
ORANGE_PALE = (247, 191, 112)
CHEST = (250, 241, 221)
EAR_PINK = (236, 151, 151)
NOSE_PINK = (213, 109, 109)
MOUTH = (148, 88, 68)
WHISKER = (92, 72, 52)

MUG_WHITE = (249, 245, 236)
MUG_BLUE = (64, 118, 168)
MUG_SHADE = (224, 219, 207)
SPILL = (72, 43, 21)
SPILL_LIGHT = (120, 76, 39)
SPILL_GLOSS = (152, 102, 60)

TEXT_INK = (56, 36, 23)
BAND = (251, 241, 221)
BAND_EDGE = (209, 179, 129)

TABLE_Y = 660  # where the wall ends and the tabletop begins


def paint_room(pic):
    """Warm kitchen wall, sunlit glow, wooden tabletop, framed picture."""
    pic.shade(0, TABLE_Y, WALL_TOP, WALL_BOTTOM)
    # Soft glow centred behind the cat: blend it per pixel so no hard
    # circular edge shows against the wall gradient.
    gx, gy, gr = 470, 470, 430
    for y in range(max(gy - gr, 0), min(gy + gr, TABLE_Y) + 1):
        for x in range(max(gx - gr, 0), min(gx + gr, pic.size) + 1):
            d = ((x - gx) ** 2 + (y - gy) ** 2) ** 0.5
            if d < gr:
                pic.blend(x, y, SUN_GLOW, (1 - d / gr) * 0.45)
    # Tabletop with plank seams and a dark edge where it meets the wall.
    pic.shade(TABLE_Y, SIZE, TABLE_TOP, TABLE_BOTTOM)
    for y in (702, 782, 862, 942):
        pic.rect(0, y, SIZE, y + 3, PLANK)
    pic.rect(0, TABLE_Y, SIZE, TABLE_Y + 8, EDGE_SHADOW)
    # Small framed picture on the wall, top right: a sun over a hill.
    pic.rect(822, 92, 952, 212, (208, 178, 128))
    pic.rect(834, 104, 940, 200, (251, 239, 212))
    pic.dot(886, 142, 22, (241, 171, 61))
    pic.oval(886, 196, 50, 13, (119, 159, 89))


def paint_spill(pic):
    """Fresh coffee puddle spreading from the tipped mug toward the cat."""
    # A slightly larger, lighter ellipse under the main blob so the
    # puddle's edge looks like coffee thinning out, not a hard shape.
    pic.oval(762, 906, 200, 48, SPILL_LIGHT)
    pic.oval(642, 921, 140, 40, SPILL_LIGHT)
    blobs = [
        (762, 906, 192, 43), (642, 921, 132, 35), (882, 901, 122, 31),
        (562, 936, 92, 27), (822, 941, 112, 27), (702, 886, 92, 25),
    ]
    for cx, cy, rx, ry in blobs:
        pic.oval(cx, cy, rx, ry, SPILL)
    # Glossy highlights on the puddle.
    pic.oval(722, 899, 72, 11, SPILL_GLOSS)
    pic.oval(832, 913, 46, 8, SPILL_GLOSS)
    # Stray droplets and a splash arc near the rim.
    for cx, cy, r in [(542, 906, 7), (522, 931, 5), (502, 906, 4),
                      (907, 946, 6), (932, 921, 4), (602, 961, 5)]:
        pic.dot(cx, cy, r, SPILL)
    pic.oval(602, 881, 35, 13, SPILL)


def paint_mug(pic):
    """White mug lying on its side, rim facing the cat, handle up."""
    # Soft shadow under the mug so it sits on the table.
    pic.oval(806, 906, 132, 15, EDGE_SHADOW)
    # Body: horizontal capsule, open rim on the left.
    pic.rect(692, 801, 922, 891, MUG_WHITE)
    pic.dot(700, 846, 45, MUG_WHITE)
    pic.dot(914, 846, 45, MUG_WHITE)
    # Blue stripe around the body.
    pic.rect(722, 823, 892, 839, MUG_BLUE)
    # Rim: pale inner ring with dark coffee still visible inside.
    pic.oval(700, 846, 41, 45, MUG_SHADE)
    pic.oval(700, 846, 31, 35, SPILL)
    pic.oval(698, 843, 17, 15, SPILL_GLOSS)
    # Handle: a ring standing off the top of the body.
    pic.outline(816, 796, 49, 33, MUG_WHITE)
    pic.outline(816, 796, 49, 41, MUG_SHADE)


def paint_cat_body(pic):
    """Orange tabby sitting upright: curled tail, torso, neat front paws."""
    # Contact shadow first so the cat grounds on the table.
    pic.oval(470, 953, 166, 17, EDGE_SHADOW)
    # Tail curled on the table to the cat's left, tip flicked up.
    pic.stroke(356, 896, 306, 916, 26, ORANGE)
    pic.stroke(306, 916, 269, 886, 26, ORANGE)
    pic.stroke(269, 886, 279, 836, 24, ORANGE)
    pic.dot(281, 829, 13, ORANGE_PALE)
    for x, y in [(321, 909), (286, 903), (273, 863)]:
        pic.dot(x, y, 9, ORANGE_DARK)
    # Sitting torso, wide at the base, cream chest patch.
    pic.oval(470, 766, 151, 166, ORANGE)
    pic.oval(470, 786, 121, 141, ORANGE)
    pic.oval(470, 746, 79, 121, CHEST)
    # Tabby stripes kept to the flanks so the chest stays clean.
    for y in (641, 691, 741, 791):
        pic.stroke(334, y, 394, y, 10, ORANGE_DARK)
        pic.stroke(546, y, 606, y, 10, ORANGE_DARK)
    # Haunches at the base of the torso.
    pic.oval(349, 881, 71, 61, ORANGE)
    pic.oval(591, 881, 71, 61, ORANGE)
    # Front paws together, neat and innocent, with a centre seam.
    pic.oval(429, 926, 43, 35, ORANGE_PALE)
    pic.oval(511, 926, 43, 35, ORANGE_PALE)
    pic.stroke(470, 896, 470, 951, 4, ORANGE_DARK)
    for x in (409, 429, 449, 491, 511, 531):
        pic.stroke(x, 936, x, 956, 3, ORANGE_DARK)


def paint_cat_head(pic):
    """Big innocent face: wide eyes with pupils slid sideways, raised brows."""
    # Ears first so the head overlaps their bases; pink inner ears.
    pic.shape([(371, 383), (351, 253), (441, 333)], ORANGE)
    pic.shape([(569, 383), (589, 253), (499, 333)], ORANGE)
    pic.shape([(383, 365), (373, 285), (425, 335)], EAR_PINK)
    pic.shape([(557, 365), (567, 285), (515, 335)], EAR_PINK)
    # Round head, low enough to overlap the torso.
    pic.dot(470, 473, 136, ORANGE)
    # Forehead tabby stripes.
    for dx in (-61, -21, 21, 61):
        pic.stroke(470 + dx, 353, 470 + dx * 3 // 4, 393, 9, ORANGE_DARK)
    # Cheek fluff.
    pic.dot(359, 523, 35, ORANGE_PALE)
    pic.dot(581, 523, 35, ORANGE_PALE)
    # Eyes: big white ovals, pupils looking off to the viewer's left.
    for ex in (409, 529):
        pic.oval(ex, 463, 41, 47, (255, 255, 255))
        pic.dot(ex - 15, 465, 18, (29, 21, 15))
        pic.dot(ex - 20, 459, 6, (255, 255, 255))
    # Raised "who, me?" eyebrows.
    pic.stroke(371, 401, 447, 393, 6, ORANGE_DARK)
    pic.stroke(493, 393, 569, 401, 6, ORANGE_DARK)
    # Nose, mouth, whiskers.
    pic.shape([(470, 523), (447, 505), (493, 505)], NOSE_PINK)
    pic.stroke(470, 523, 470, 545, 4, MOUTH)
    pic.stroke(470, 545, 445, 559, 4, MOUTH)
    pic.stroke(470, 545, 495, 559, 4, MOUTH)
    for dy, tilt in [(-9, -15), (0, -5), (9, 5)]:
        pic.stroke(359, 533 + dy, 249, 523 + dy + tilt, 3, WHISKER)
        pic.stroke(581, 533 + dy, 691, 523 + dy + tilt, 3, WHISKER)


# 5x7 bitmap font, one glyph per row of 5-bit numbers (MSB = left pixel).
# Only the letters this caption needs, plus space and full stop.
GLYPHS = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
}

CAPTION = "IT WAS LIKE THAT WHEN I GOT HERE."


def paint_text(pic, text, x0, y0, scale, rgb):
    for ci, ch in enumerate(text):
        rows = GLYPHS.get(ch, GLYPHS[" "])
        for row, bits in enumerate(rows):
            for col in range(5):
                if bits >> (4 - col) & 1:
                    pic.rect(x0 + (ci * 6 + col) * scale,
                             y0 + row * scale,
                             x0 + (ci * 6 + col + 1) * scale,
                             y0 + (row + 1) * scale, rgb)


def paint_caption(pic):
    """The cat's denial, centred on a cream band at the bottom."""
    scale = 4
    width = len(CAPTION) * 6 * scale - scale
    x0 = (SIZE - width) // 2
    pic.rect(60, 970, SIZE - 60, 1018, BAND)
    pic.rect(60, 970, SIZE - 60, 974, BAND_EDGE)
    pic.rect(60, 1014, SIZE - 60, 1018, BAND_EDGE)
    paint_text(pic, CAPTION, x0, 978, scale, TEXT_INK)


def main():
    pic = Picture()
    paint_room(pic)
    paint_spill(pic)
    paint_mug(pic)
    paint_cat_body(pic)
    paint_cat_head(pic)
    paint_caption(pic)
    n = save_png(pic, OUT_PATH)
    print(f"wrote {OUT_PATH} ({n} bytes, {SIZE}x{SIZE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
