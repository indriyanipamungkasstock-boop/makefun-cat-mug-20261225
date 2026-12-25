#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

A make.fun program/v1 entry: draws one square picture (1024x1024) of a
house cat sitting calmly beside a freshly knocked-over coffee mug, acting
completely innocent, and writes it to /output/entry.png.

Pure standard library only (zlib + struct PNG encoder) so the entry runs
in the grader sandbox with no third-party packages and no network.
"""

import os
import struct
import sys
import zlib

W = 1024
H = 1024

OUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")


# ---------------------------------------------------------------- canvas
class Canvas:
    """A simple 1024x1024 RGB raster with shape-drawing helpers."""

    def __init__(self, w=W, h=H):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def get(self, x, y):
        x = min(max(x, 0), self.w - 1)
        y = min(max(y, 0), self.h - 1)
        i = (y * self.w + x) * 3
        return (self.px[i], self.px[i + 1], self.px[i + 2])

    @staticmethod
    def lerp(a, b, t):
        return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(x0, 0)
        y0 = max(y0, 0)
        x1 = min(x1, self.w)
        y1 = min(y1, self.h)
        row = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def vgrad(self, y0, y1, top, bottom):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0 - 1)
            self.fill_rect(0, y, self.w, y + 1, self.lerp(top, bottom, t))

    def disc(self, cx, cy, r, color):
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r2 - dy * dy) ** 0.5) if abs(dy) <= r else -1
            if dx < 0:
                continue
            self.fill_rect(cx - dx, y, cx + dx + 1, y + 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = int(rx * (1 - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, y, cx + dx + 1, y + 1, color)

    def poly(self, pts, color):
        """Scanline-filled polygon."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(min(ys), 0), min(max(ys), self.h - 1) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[k]), y, int(xs[k + 1]) + 1, y + 1, color)

    def thick_line(self, x0, y0, x1, y1, width, color):
        steps = int(max(abs(x1 - x0), abs(y1 - y0), 1)) * 2 + 1
        r = max(1, width // 2)
        for s in range(steps + 1):
            t = s / steps
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.disc(x, y, r, color)

    def ring(self, cx, cy, r_out, r_in, color):
        for y in range(cy - r_out, cy + r_out + 1):
            for x in range(cx - r_out, cx + r_out + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if r_in * r_in <= d2 <= r_out * r_out:
                    self.set(x, y, color)


# ---------------------------------------------------------------- PNG out
def _chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- palette
CREAM_WALL_TOP = (250, 238, 210)
CREAM_WALL_BOT = (238, 214, 168)
GLOW = (255, 244, 214)
WOOD_TOP = (176, 123, 69)
WOOD_BOT = (146, 96, 50)
WOOD_LINE = (120, 76, 38)
FUR = (232, 147, 60)
FUR_DARK = (198, 110, 30)
FUR_LIGHT = (246, 190, 110)
CREAM = (250, 240, 220)
PINK = (235, 150, 150)
NOSE = (214, 110, 110)
COFFEE = (74, 44, 22)
COFFEE_LIGHT = (122, 78, 40)
MUG = (248, 244, 235)
MUG_STRIPE = (66, 120, 170)
INK = (58, 38, 24)


# ---------------------------------------------------------------- scene
def _wall_color(y):
    t = min(max(y / 659, 0.0), 1.0)
    return Canvas.lerp(CREAM_WALL_TOP, CREAM_WALL_BOT, t)


def draw_background(c):
    """Warm kitchen wall, soft sunlit glow, wooden tabletop."""
    c.vgrad(0, 660, CREAM_WALL_TOP, CREAM_WALL_BOT)
    # soft radial glow behind the cat, blended per pixel into the wall
    # gradient so no hard circular edge shows
    gx, gy, gr = 470, 480, 430
    for y in range(gy - gr, gy + gr + 1):
        if y < 0 or y >= 660:
            continue
        dy = y - gy
        for x in range(gx - gr, gx + gr + 1):
            dx = x - gx
            d = (dx * dx + dy * dy) ** 0.5
            if d > gr:
                continue
            t = (1 - d / gr) * 0.5
            base = _wall_color(y)
            c.set(x, y, Canvas.lerp(base, GLOW, t))
    # tabletop
    c.vgrad(660, H, WOOD_TOP, WOOD_BOT)
    for y in (700, 780, 860, 940):
        c.fill_rect(0, y, W, y + 3, WOOD_LINE)
    # table edge shadow
    c.fill_rect(0, 660, W, 668, (90, 56, 28))
    # faint wall picture: little sun over a hill, top right
    c.fill_rect(820, 90, 950, 210, (210, 180, 130))
    c.fill_rect(832, 102, 938, 198, (250, 238, 210))
    c.disc(885, 140, 22, (240, 170, 60))
    c.ellipse(885, 195, 50, 14, (120, 160, 90))


def draw_spill(c):
    """Coffee puddle spreading from the tipped mug toward the cat."""
    # main puddle: overlapping ellipses so the edge looks organic
    blobs = [
        (760, 905, 190, 42), (640, 920, 130, 34), (880, 900, 120, 30),
        (560, 935, 90, 26), (820, 940, 110, 26), (700, 885, 90, 24),
    ]
    for cx, cy, rx, ry in blobs:
        c.ellipse(cx, cy, rx, ry, COFFEE)
    # lighter coffee ring where it thins out
    for cx, cy, rx, ry in [(760, 905, 196, 46), (640, 920, 136, 38)]:
        c.ring(cx, cy, rx, ry, COFFEE_LIGHT)
    # glossy highlights on the puddle
    c.ellipse(720, 898, 70, 10, (150, 100, 58))
    c.ellipse(830, 912, 45, 7, (150, 100, 58))
    # stray droplets and a drip trail from the rim
    for cx, cy, r in [(540, 905, 7), (520, 930, 5), (500, 905, 4),
                      (905, 945, 6), (930, 920, 4), (600, 960, 5)]:
        c.disc(cx, cy, r, COFFEE)
    # a small splash arc near the rim
    c.ellipse(600, 880, 34, 12, COFFEE)


def draw_mug(c):
    """Mug lying on its side, handle up, coffee still inside the rim."""
    # body: horizontal capsule, rim (open end) facing left toward the cat
    bx0, bx1, by0, by1 = 690, 920, 800, 890
    c.fill_rect(bx0, by0, bx1, by1, MUG)
    c.disc(bx0 + 8, 845, 45, MUG)
    c.disc(bx1 - 8, 845, 45, MUG)
    # blue stripe around the body
    c.fill_rect(bx0 + 30, 822, bx1 - 30, 838, MUG_STRIPE)
    # rim: dark coffee visible inside the open end
    c.ellipse(bx0 + 8, 845, 40, 44, (210, 200, 185))
    c.ellipse(bx0 + 8, 845, 30, 34, COFFEE)
    c.ellipse(bx0 + 8, 845, 30, 34, COFFEE)  # solid fill
    c.ellipse(bx0 + 6, 842, 16, 14, (150, 100, 58))  # coffee sheen
    # handle: ring standing off the top of the body, overlapping it so it reads attached
    c.ring(815, 795, 48, 32, MUG)
    c.ring(815, 795, 48, 40, (225, 220, 208))  # inner shading
    # soft shadow under the mug
    c.ellipse(805, 905, 130, 14, (90, 56, 28))


def draw_cat(c):
    """Orange tabby sitting upright, wide innocent eyes, paws together."""
    # ---- soft contact shadow under the cat (drawn first) ----
    c.ellipse(470, 952, 165, 16, (90, 56, 28))
    # ---- tail: curled on the table to the cat's left, tip up ----
    c.thick_line(355, 895, 305, 915, 26, FUR)
    c.thick_line(305, 915, 268, 885, 26, FUR)
    c.thick_line(268, 885, 278, 835, 24, FUR)
    c.disc(280, 828, 13, FUR_LIGHT)
    # tail stripes
    for x, y in [(320, 908), (285, 902), (272, 862)]:
        c.disc(x, y, 9, FUR_DARK)

    # ---- body: sitting torso, wide at the base ----
    c.ellipse(470, 765, 150, 165, FUR)
    c.ellipse(470, 785, 120, 140, FUR)
    # cream chest patch
    c.ellipse(470, 745, 78, 120, CREAM)
    # back stripes, kept to the sides so the cream chest stays clean
    for y in (640, 690, 740, 790):
        c.thick_line(335, y, 395, y, 10, FUR_DARK)
        c.thick_line(545, y, 605, y, 10, FUR_DARK)
    # haunches
    c.ellipse(350, 880, 70, 60, FUR)
    c.ellipse(590, 880, 70, 60, FUR)

    # ---- front paws together, neat and innocent ----
    c.ellipse(430, 925, 42, 34, FUR_LIGHT)
    c.ellipse(510, 925, 42, 34, FUR_LIGHT)
    c.thick_line(470, 895, 470, 950, 4, FUR_DARK)
    # toe lines
    for x in (410, 430, 450, 490, 510, 530):
        c.thick_line(x, 935, x, 955, 3, FUR_DARK)

    # ---- head (low enough to overlap the torso: no floating head) ----
    # ears first so the head circle overlaps their bases
    c.poly([(370, 382), (350, 252), (440, 332)], FUR)
    c.poly([(570, 382), (590, 252), (500, 332)], FUR)
    c.poly([(382, 364), (372, 284), (424, 334)], PINK)
    c.poly([(558, 364), (568, 284), (516, 334)], PINK)
    c.disc(470, 472, 135, FUR)
    # forehead tabby stripes
    for dx in (-60, -20, 20, 60):
        c.thick_line(470 + dx, 352, 470 + dx * 3 // 4, 392, 9, FUR_DARK)
    # cheek fluff
    c.disc(360, 522, 34, FUR_LIGHT)
    c.disc(580, 522, 34, FUR_LIGHT)

    # ---- eyes: big, white, pupils slid sideways (the "wasn't me" look) ----
    for ex in (410, 530):
        c.ellipse(ex, 462, 40, 46, (255, 255, 255))
    # pupils look to the viewer's left
    for ex in (410, 530):
        c.disc(ex - 14, 464, 17, (30, 22, 16))
        c.disc(ex - 19, 458, 6, (255, 255, 255))
    # raised "who, me?" eyebrows
    c.thick_line(372, 400, 448, 392, 6, FUR_DARK)
    c.thick_line(492, 392, 568, 400, 6, FUR_DARK)

    # ---- nose, mouth, whiskers ----
    c.poly([(470, 522), (448, 504), (492, 504)], NOSE)
    c.thick_line(470, 522, 470, 544, 4, (150, 90, 70))
    c.thick_line(470, 544, 446, 558, 4, (150, 90, 70))
    c.thick_line(470, 544, 494, 558, 4, (150, 90, 70))
    for dy, tilt in [(-8, -14), (0, -4), (8, 6)]:
        c.thick_line(360, 532 + dy, 250, 522 + dy + tilt, 3, (90, 70, 50))
        c.thick_line(580, 532 + dy, 690, 522 + dy + tilt, 3, (90, 70, 50))


# 5x7 bitmap font (A-Z plus a little punctuation), for the caption.
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "?": ["01110", "10001", "00001", "00010", "00100", "00000", "00100"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
}

CAPTION = "IT WAS LIKE THAT WHEN I GOT HERE."


def draw_text(c, text, x0, y0, scale, color):
    for ci, ch in enumerate(text):
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    c.fill_rect(
                        x0 + (ci * 6 + col) * scale,
                        y0 + row * scale,
                        x0 + (ci * 6 + col + 1) * scale,
                        y0 + (row + 1) * scale,
                        color,
                    )


def draw_caption(c):
    """The cat's denial, in a small clean caption at the bottom."""
    scale = 4
    tw = len(CAPTION) * 6 * scale - scale
    x0 = (W - tw) // 2
    # cream band so the text reads over the wood
    c.fill_rect(60, 970, W - 60, 1018, (250, 240, 220))
    c.fill_rect(60, 970, W - 60, 974, (210, 180, 130))
    c.fill_rect(60, 1014, W - 60, 1018, (210, 180, 130))
    draw_text(c, CAPTION, x0, 978, scale, INK)


def main():
    c = Canvas()
    draw_background(c)
    draw_spill(c)
    draw_mug(c)
    draw_cat(c)
    draw_caption(c)
    n = write_png(c, OUT)
    print(f"wrote {OUT} ({n} bytes, {W}x{H})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
