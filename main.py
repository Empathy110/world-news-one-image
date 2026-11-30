#!/usr/bin/env python3
"""Sum up 29 November 2026's world news in one image.

Deterministic, standard-library-only program: renders a newspaper-style
front page (1024x1024 PNG) from a hand-rolled raster engine and a built-in
5x7 bitmap font, then writes it to /output/entry.png (override the output
directory with the MAKEFUN_OUTPUT_DIR environment variable).

No clock, no randomness, no network: two runs write byte-identical files.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
CREAM = (247, 242, 230)
PAPER = (255, 253, 247)
INK = (26, 26, 32)
GREY = (96, 92, 84)
RULE = (198, 188, 164)
RED = (178, 34, 40)
NAVY = (27, 58, 99)
GOLD = (176, 124, 18)
TEAL = (13, 107, 90)
DARK = (24, 24, 30)

# --------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is 7 rows of 5 pixels, '#' = ink.
# --------------------------------------------------------------------------
_FONT_RAW = {
    'A': ".###./#...#/#...#/#####/#...#/#...#/#...#",
    'B': "####./#...#/#...#/####./#...#/#...#/####.",
    'C': ".####/#..../#..../#..../#..../#..../.####",
    'D': "####./#...#/#...#/#...#/#...#/#...#/####.",
    'E': "#####/#..../#..../####./#..../#..../#####",
    'F': "#####/#..../#..../####./#..../#..../#....",
    'G': ".####/#..../#..../#.###/#...#/#...#/.###.",
    'H': "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    'I': "#####/..#../..#../..#../..#../..#../#####",
    'J': "..###/...#./...#./...#./...#./#..#./.##..",
    'K': "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    'L': "#..../#..../#..../#..../#..../#..../#####",
    'M': "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    'N': "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    'O': ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    'P': "####./#...#/#...#/####./#..../#..../#....",
    'Q': ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    'R': "####./#...#/#...#/####./#.#../#..#./#...#",
    'S': ".####/#..../#..../.###./....#/....#/####.",
    'T': "#####/..#../..#../..#../..#../..#../..#..",
    'U': "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    'V': "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    'W': "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    'X': "#...#/.#.#./..#../..#../..#../.#.#./#...#",
    'Y': "#...#/#...#/.#.#./..#../..#../..#../..#..",
    'Z': "#####/....#/...#./..#../.#.../#..../#####",
    'a': "...../...../.####/....#/.####/#...#/.####",
    'b': "#..../#..../####./#...#/#...#/#...#/####.",
    'c': "...../...../.####/#..../#..../#..../.####",
    'd': "....#/....#/.####/#...#/#...#/#...#/.####",
    'e': "...../...../.###./#...#/#####/#..../.####",
    'f': "..##./.#.../#####/.#.../.#.../.#.../.#...",
    'g': "...../...../.####/#...#/#...#/.####/....#",
    'h': "#..../#..../####./#...#/#...#/#...#/#...#",
    'i': "..#../...../.##../..#../..#../..#../.###.",
    'j': "...#./...../..##./...#./...#./#..#./.##..",
    'k': "#..../#..../#..#./#.#../##.../#.#../#..#.",
    'l': ".##../..#../..#../..#../..#../..#../.###.",
    'm': "...../...../##.#./#.#.#/#.#.#/#.#.#/#.#.#",
    'n': "...../...../####./#...#/#...#/#...#/#...#",
    'o': "...../...../.###./#...#/#...#/#...#/.###.",
    'p': "...../...../####./#...#/#...#/####./#....",
    'q': "...../...../.####/#...#/#...#/.####/....#",
    'r': "...../...../#.##./##..#/#..../#..../#....",
    's': "...../...../.####/#..../.###./....#/####.",
    't': ".#.../.#.../#####/.#.../.#.../.#.#./..#..",
    'u': "...../...../#...#/#...#/#...#/#..##/.##.#",
    'v': "...../...../#...#/#...#/#...#/.#.#./..#..",
    'w': "...../...../#...#/#...#/#.#.#/#.#.#/.#.#.",
    'x': "...../...../#...#/.#.#./..#../.#.#./#...#",
    'y': "...../...../#...#/#...#/#...#/.####/....#",
    'z': "...../...../#####/...#./..#../.#.../#####",
    '0': ".###./#...#/#..##/#.#.#/##..#/#...#/.###.",
    '1': "..#../.##../..#../..#../..#../..#../.###.",
    '2': ".###./#...#/....#/..##./.#.../#..../#####",
    '3': ".###./#...#/....#/..##./....#/#...#/.###.",
    '4': "...#./..##./.#.#./#..#/#####/...#./...#.",
    '5': "#####/#..../####./....#/....#/#...#/.###.",
    '6': ".###./#..../#..../####./#...#/#...#/.###.",
    '7': "#####/....#/ ...#./..#../.#.../.#.../.#...",
    '8': ".###./#...#/#...#/.###./#...#/#...#/.###.",
    '9': ".###./#...#/#...#/.####/....#/....#/.###.",
    ' ': "...../...../...../...../...../...../.....",
    '.': "...../...../...../...../...../.##../.##..",
    ',': "...../...../...../...../.##../.##../.#...",
    "'": ".##../.##../.#.../...../...../...../.....",
    '-': "...../...../...../#####/...../...../.....",
    ':': "...../.##../.##../...../.##../.##../.....",
    ';': "...../.##../.##../...../.##../.##../.#...",
    '!': "..#../..#../..#../..#../..#../...../..#..",
    '?': ".###./#...#/....#/..##./..#../...../..#..",
    '$': "..#../.####/#.#../.###./..#.#/####./..#..",
    '%': ".##.#/.##.#/....#/...#./..#../.#.../#.##.",
    '(': "...#./..#../.#.../.#.../.#.../..#../...#.",
    ')': ".#.../..#../...#./...#./...#./..#../.#...",
    '&': ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
    '/': "....#/....#/ ...#./..#../.#.../#..../#....",
    '+': "...../..#../..#../#####/..#../..#../.....",
    '=': "...../...../#####/...../#####/...../.....",
    '"': ".#.#./.#.#./...../...../...../...../.....",
    '*': "...../#.#.#/.###./#####/.###./#.#.#/.....",
}
FONT = {ch: tuple(rows.split('/')) for ch, rows in _FONT_RAW.items()}
FALLBACK = FONT['?']


def sanitize(text):
    """Map anything outside the built-in font onto a covered character."""
    out = []
    for ch in text:
        if ch in FONT:
            out.append(ch)
        elif ch in ('\u2019', '\u2018', '`'):
            out.append("'")
        elif ch in ('\u201c', '\u201d'):
            out.append('"')
        elif ch in ('\u2013', '\u2014'):
            out.append('-')
        elif ch in ('\u00b7', '\u2022'):
            out.append('*')
        else:
            out.append('?')
    return ''.join(out)


# --------------------------------------------------------------------------
# Raster canvas
# --------------------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x, y, w, h, color, t=2):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=2):
        # Thick line: stamp filled discs along a Bresenham walk.
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        r = max(1, t // 2)
        while True:
            for yy in range(y0 - r, y0 + r + 1):
                for xx in range(x0 - r, x0 + r + 1):
                    if (xx - x0) ** 2 + (yy - y0) ** 2 <= r * r:
                        self.set(xx, yy, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, rad, color, fill=False, t=3):
        import math
        if fill:
            for yy in range(cy - rad, cy + rad + 1):
                for xx in range(cx - rad, cx + rad + 1):
                    if (xx - cx) ** 2 + (yy - cy) ** 2 <= rad * rad:
                        self.set(xx, yy, color)
            return
        steps = max(24, rad * 6)
        prev = None
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            p = (round(cx + rad * math.cos(a)), round(cy + rad * math.sin(a)))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], color, t)
            prev = p

    # ---------------- text ----------------
    def text_w(self, text, scale, bold=False):
        if not text:
            return 0
        wdt = len(text) * 6 * scale - scale
        return wdt + (max(1, scale // 2) if bold else 0)

    def text(self, x, y, text, scale, color, bold=False):
        text = sanitize(text)
        passes = (0, max(1, scale // 2)) if bold else (0,)
        for off in passes:
            cx = x + off
            for ch in text:
                glyph = FONT.get(ch, FALLBACK)
                for row_i, row in enumerate(glyph):
                    for col_i, bit in enumerate(row):
                        if bit == '#':
                            self.rect(cx + col_i * scale,
                                      y + row_i * scale, scale, scale, color)
                cx += 6 * scale
        return self.text_w(text, scale, bold)

    def text_center(self, cx, y, text, scale, color, bold=False):
        wdt = self.text_w(text, scale, bold)
        self.text(cx - wdt // 2, y, text, scale, color, bold)
        return wdt

    def wrap(self, text, scale, max_w):
        """Greedy word wrap; returns list of lines fitting max_w pixels."""
        words = sanitize(text).split(' ')
        lines, cur = [], ''
        for wd in words:
            trial = wd if not cur else cur + ' ' + wd
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def paragraph(self, x, y, text, scale, color, max_w, leading, bold=False):
        lines = self.wrap(text, scale, max_w)
        for ln in lines:
            self.text(x, y, ln, scale, color, bold)
            y += leading
        return y


# --------------------------------------------------------------------------
# PNG writer (filter 0 scanlines, zlib level 9: fully deterministic)
# --------------------------------------------------------------------------
def png_bytes(canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for yy in range(canvas.h):
        raw.append(0)
        raw += canvas.px[yy * stride:(yy + 1) * stride]

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        c += struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
        return c

    ihdr = struct.pack('>IIBBBBB', canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + chunk(b'IEND', b''))


# --------------------------------------------------------------------------
# Decorative globe for the masthead
# --------------------------------------------------------------------------
def draw_globe(cv, cx, cy, rad, color):
    import math
    cv.circle(cx, cy, rad, color, fill=False, t=3)
    # meridians
    for frac in (0.45, 0.8):
        rx = max(3, int(rad * frac))
        steps = 60
        prev = None
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            p = (round(cx + rx * math.sin(a)), round(cy - rad * math.cos(a)))
            if prev is not None:
                cv.line(prev[0], prev[1], p[0], p[1], color, 2)
            prev = p
    cv.line(cx - rad, cy, cx + rad, cy, color, 2)
    # parallels
    for frac in (0.5, -0.5):
        yy = cy + int(rad * frac)
        half = int(rad * math.cos(math.asin(frac)))
        cv.line(cx - half, yy, cx + half, yy, color, 2)


# --------------------------------------------------------------------------
# The front page
# --------------------------------------------------------------------------
M = 44                      # page margin
CW = W - 2 * M              # content width = 936


def chip(cv, x, y, label, color):
    wdt = cv.text_w(label, 2) + 20
    cv.rect(x, y, wdt, 26, color)
    cv.text(x + 10, y + 6, label, 2, PAPER)
    return wdt


def story_card(cv, x, y, w, h, cat, cat_color, headline, body):
    cv.rect(x, y, w, h, PAPER)
    cv.frame(x, y, w, h, RULE, 2)
    cv.rect(x, y, 6, h, cat_color)
    px = x + 22
    pw = w - 40
    chip(cv, px, y + 12, cat, cat_color)
    yy = cv.paragraph(px, y + 48, headline, 3, INK, pw, 26, bold=True)
    cv.paragraph(px, yy + 2, body, 2, (52, 50, 46), pw, 17)


def build_image():
    cv = Canvas(W, H, CREAM)

    # ---------------- masthead ----------------
    draw_globe(cv, 92, 62, 36, NAVY)
    cv.text_center(W // 2 + 30, 26, "THE DAILY WORLD", 7, INK, bold=True)
    cv.text_center(W // 2 + 30, 84, "ALL THE DAY'S NEWS - ONE FRONT PAGE",
                   2, GREY)
    cv.rect(M, 106, CW, 5, INK)
    cv.rect(M, 115, CW, 2, INK)

    # ---------------- date band ----------------
    cv.rect(M, 124, CW, 38, DARK)
    cv.text_center(W // 2, 132,
                   "SUNDAY, NOVEMBER 29, 2026 - THE WORLD IN ONE IMAGE",
                   3, CREAM, bold=True)

    # ---------------- lead story ----------------
    y = 176
    chip(cv, M, y, "TOP STORY - SPAIN VOTES", RED)
    y = 210
    for ln in cv.wrap("SPAIN SWINGS RIGHT AS PP AND VOX WIN A MAJORITY", 6, CW):
        cv.text(M, y, ln, 6, INK, bold=True)
        y += 50
    y += 4
    for ln in cv.wrap(
            "Prime Minister Pedro Sanchez concedes defeat in Sunday's "
            "snap election, ending eight years in power as the People's "
            "Party and Vox take a majority.", 3, CW):
        cv.text(M, y, ln, 3, (52, 50, 46))
        y += 26
    cv.rect(M, y + 6, CW, 2, RULE)
    y += 18

    # ---------------- stat strip ----------------
    stats = [
        ("1,246", RED, "UKRAINIAN DRONES DOWNED OVERNIGHT, MOSCOW SAYS"),
        ("7.5", NAVY, "QUAKE OFF ALASKA SETS OFF A TSUNAMI WARNING"),
        ("$13.1B", GOLD, "BLACK FRIDAY ONLINE SPENDING IN THE US"),
    ]
    sw = (CW - 24) // 3
    for i, (num, color, label) in enumerate(stats):
        x = M + i * (sw + 12)
        cv.rect(x, y, sw, 92, PAPER)
        cv.frame(x, y, sw, 92, RULE, 2)
        cv.rect(x, y, sw, 6, color)
        nw = cv.text_w(num, 6, bold=True)
        cv.text(x + (sw - nw) // 2, y + 12, num, 6, color, bold=True)
        for j, ln in enumerate(cv.wrap(label, 2, sw - 28)):
            lw = cv.text_w(ln, 2)
            cv.text(x + (sw - lw) // 2, y + 60 + j * 16, ln, 2, GREY)
    y += 92 + 16

    # ---------------- story grid (2 x 2) ----------------
    cards = [
        ("CONFLICT", RED,
         "Pakistan sends troops to Saudi Arabia",
         "Deployment follows Houthi attacks on Jeddah and Saudi gas "
         "sites under a defence pact."),
        ("MIDEAST", NAVY,
         "Two tankers hit mines in Hormuz",
         "Iran's Guards say two oil tankers struck naval mines in the "
         "strait amid a US blockade."),
        ("POLITICS", GOLD,
         "Israel unity talks collapse",
         "Eisenkot rejects Netanyahu's rotating-premiership offer and "
         "ends coalition talks."),
        ("HEALTH", TEAL,
         "Measles deaths hit a historic low",
         "The WHO says measles deaths fell to the lowest level ever "
         "recorded worldwide."),
    ]
    card_w = (CW - 16) // 2
    card_h = 164
    for i, (cat, color, head, body) in enumerate(cards):
        x = M + (i % 2) * (card_w + 16)
        yy = y + (i // 2) * (card_h + 12)
        story_card(cv, x, yy, card_w, card_h, cat, color, head, body)
    y += 2 * card_h + 12 + 6

    # ---------------- world briefs ----------------
    hw = cv.text_w("WORLD BRIEFS", 3, bold=True)
    cv.text(M, y, "WORLD BRIEFS", 3, INK, bold=True)
    cv.rect(M + hw + 16, y + 9, CW - hw - 16, 2, RULE)
    y += 28
    briefs = [
        ("UKRAINE", "Russian strikes kill at least 10, incl. "
                    "Zaporizhzhia and Odesa."),
        ("ASIA", "Kim Jong Un to visit China at Xi Jinping's "
                 "invitation."),
        ("GAZA", "Israel OKs pilot Gaza stabilisation force "
                 "deployment."),
        ("COURT", "Duterte faces ICC crimes-against-humanity trial."),
        ("TECH", "SpaceX denies report Iran used Starlink vs US "
                 "forces."),
    ]
    for tag, txt in briefs:
        cv.text(M, y, tag, 2, RED, bold=True)
        cv.text(M + 118, y, txt, 2, (52, 50, 46))
        y += 20

    # ---------------- footer ----------------
    cv.rect(M, H - 30, CW, 2, INK)
    cv.text_center(W // 2, H - 22,
                   "COMPILED FROM THE DAY'S WIRE REPORTS - NOV 29, 2026",
                   2, GREY)
    return cv

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build_image())
    with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
