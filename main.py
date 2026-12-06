"""The World Today - Sunday 6 December 2026.

A pure-stdlib Python program that draws a newspaper front page summing up
Sunday 6 December 2026 and writes it to /output/entry.png (or
$MAKEFUN_OUTPUT_DIR/entry.png when set). No network, no fonts on disk: the
glyphs are a hand-written 5x7 bitmap font and the PNG is encoded with zlib
from the standard library. The output is byte-identical on repeated runs.

Every story on the page names its source and the date 6 December 2026.
All facts are embedded in this file; nothing is fetched at run time.
"""

import hashlib
import os
import struct
import zlib

# ---------------------------------------------------------------- font ----
# Each glyph is 7 rows of 5 pixels, "#" on, "." off. Uppercase only: the
# whole page is set in caps, newspaper style.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
}

FONT.update({
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", "..##.", "..##."),
    ",": (".....", ".....", ".....", ".....", "..##.", "..##.", ".#..."),
    ":": (".....", ".....", "..##.", ".....", "..##.", ".....", "..##."),
    ";": (".....", ".....", "..##.", ".....", "..##.", "..##.", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "$": ("..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.#.#", "#..##"),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "&": (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#...#", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
})


# --------------------------------------------------------------- canvas ---
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (176, 0, 0)
GRAY = (110, 110, 110)
LIGHT = (238, 238, 238)
PAPER = (247, 243, 232)
SKY = (178, 208, 232)
SEA = (52, 102, 150)
NAVY = (28, 44, 78)
TAN = (196, 164, 110)
ORANGE = (247, 147, 26)


class Canvas:
    """An RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.buf = bytearray(b"\xff" * (width * height * 3))

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            base = (yy * self.w + x) * 3
            for xx in range(w):
                i = base + xx * 3
                self.buf[i] = color[0]
                self.buf[i + 1] = color[1]
                self.buf[i + 2] = color[2]

    def border(self, x, y, w, h, color, t=2):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line, inclusive of both ends."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        """Filled circle."""
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - half, cy + dy, 2 * half + 1, 1, color)

    def fill_poly(self, pts, color):
        """Scanline fill of a polygon given as [(x, y), ...]."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, int(xs[i + 1]) - int(xs[i]) + 1,
                          1, color)

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale if s else 0

    def text(self, x, y, s, scale, color):
        """Draw uppercase text; returns the x just past the last glyph."""
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx

    def text_centered(self, y, s, scale, color, cx=512):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, color)

    def wrap(self, s, scale, max_width):
        """Greedy word wrap into lines no wider than max_width."""
        lines = []
        for raw in s.upper().split("\n"):
            words = raw.split(" ")
            cur = ""
            for word in words:
                trial = word if not cur else cur + " " + word
                if self.text_width(trial, scale) <= max_width:
                    cur = trial
                else:
                    if cur:
                        lines.append(cur)
                    cur = word
            if cur:
                lines.append(cur)
        return lines


def png_bytes(canvas):
    """Encode the canvas as a PNG (truecolor, 8-bit, no ancillary chunks)."""
    w, h = canvas.w, canvas.h
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += canvas.buf[y * w * 3:(y + 1) * w * 3]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# --------------------------------------------------------------- layout ---
W, H = 1024, 1024
MARGIN = 36
CARD_W = 464
CARD_H = 140
SCENE_H = 46

# (scene, headline, deck, source) for the six smaller stories.
STORIES = [
    ("jet",
     "F-16 CRASHES NEAR STRAIT OF HORMUZ",
     "Pilot rescued by an uncrewed drone boat after Friday's crash; "
     "U.S. probes friendly fire.",
     "AP"),
    ("mine",
     "MILITANTS ATTACK PAKISTAN COPPER MINE",
     "Eight workers dead in attack on the Reko Diq camp in Balochistan.",
     "JIST FEED"),
    ("tunnel",
     "TUNNEL FIRE IN CHINA KILLS 26",
     "Truck tyre fire in a highway tunnel in Fujian province.",
     "JIST FEED"),
    ("vote",
     "GAMBIA VOTES WITH GLASS MARBLES",
     "Presidential vote under way; results due today. Barrow seeks a "
     "third term.",
     "JIST FEED"),
    ("storm",
     "GAZA BRACES FOR ANOTHER STORM",
     "Earlier storms hit 220,000 Palestinians and damaged 103,000 tents.",
     "TRT WORLD"),
    ("btc",
     "BITCOIN FALLS BELOW $42,000",
     "First time in three years below $42,000.",
     "SIMPLELIFE.NEWS"),
]


def draw_flag(c, x, y, w, h):
    """A small US flag: red/white stripes, blue canton, star dots."""
    stripe = max(1, h // 13)
    for i in range(13):
        c.rect(x, y + i * stripe, w, stripe,
               (176, 0, 0) if i % 2 == 0 else WHITE)
    cw, ch = w * 2 // 5, stripe * 7
    c.rect(x, y, cw, ch, (30, 50, 110))
    for r in range(4):
        for col in range(5):
            c.rect(x + 3 + col * (cw // 6), y + 2 + r * (ch // 5), 1, 1,
                   WHITE)


def scene_lead(c, x, y, w, h):
    """Courthouse with columns and a flagpole flying the US flag."""
    c.rect(x, y, w, h, (214, 226, 238))
    c.rect(x, y + h - 14, w, 14, (120, 124, 110))
    # Courthouse block, centred.
    bx, bw = x + w // 2 - 190, 380
    c.rect(bx, y + 34, bw, h - 48, (236, 232, 222))
    c.rect(bx, y + 34, bw, 4, BLACK)
    c.fill_poly([(bx - 12, y + 34), (bx + bw + 12, y + 34),
                 (bx + bw // 2, y + 10)], (200, 194, 178))
    for i in range(5):
        cx = bx + 24 + i * 68
        c.rect(cx, y + 44, 16, h - 62, WHITE)
        c.rect(cx, y + 44, 16, 3, BLACK)
        c.rect(cx, y + h - 22, 16, 3, BLACK)
    c.rect(bx + bw // 2 - 22, y + h - 34, 44, 20, (90, 60, 40))
    # Flagpole and flag at the right.
    fx = x + w - 130
    c.rect(fx, y + 12, 3, h - 26, BLACK)
    draw_flag(c, fx + 3, y + 12, 84, 42)
    # Flagpole at the left, smaller.
    fx2 = x + 40
    c.rect(fx2, y + 26, 3, h - 40, BLACK)
    draw_flag(c, fx2 + 3, y + 26, 60, 30)


def scene_jet(c, x, y, w, h):
    c.rect(x, y, w, h, SKY)
    c.rect(x, y + h - 12, w, 12, SEA)
    # Jet silhouette, nose right.
    c.fill_poly([(x + 150, y + 14), (x + 300, y + 22), (x + 150, y + 30)],
                (40, 40, 40))
    c.fill_poly([(x + 210, y + 12), (x + 235, y + 24), (x + 210, y + 26)],
                (40, 40, 40))
    c.fill_poly([(x + 170, y + 30), (x + 190, y + 40), (x + 175, y + 30)],
                (40, 40, 40))
    for i, sx in enumerate((90, 110, 130)):
        c.line(x + sx, y + 18 + i * 3, x + sx + 34, y + 18 + i * 3, WHITE)
    # Drone boat on the water.
    c.rect(x + 330, y + h - 12, 70, 6, WHITE)
    c.rect(x + 360, y + h - 20, 3, 8, WHITE)
    c.rect(x + 40, y + h - 8, 46, 4, WHITE)


def scene_mine(c, x, y, w, h):
    c.rect(x, y, w, h, (226, 214, 190))
    c.fill_poly([(x + 30, y + h), (x + 150, y + 4), (x + 260, y + h)],
                (140, 120, 96))
    c.fill_poly([(x + 200, y + h), (x + 330, y + 10), (x + 440, y + h)],
                (110, 94, 74))
    c.fill_poly([(x + 138, y + 10), (x + 162, y + 10), (x + 150, y + 2)],
                WHITE)
    # Mine entrance and truck.
    c.rect(x + 300, y + h - 22, 46, 22, BLACK)
    c.rect(x + 312, y + h - 16, 22, 16, (30, 30, 30))
    c.rect(x + 60, y + h - 14, 52, 10, (176, 0, 0))
    c.disc(x + 72, y + h - 4, 4, BLACK)
    c.disc(x + 100, y + h - 4, 4, BLACK)


def scene_tunnel(c, x, y, w, h):
    c.rect(x, y, w, h, (120, 122, 126))
    # Tunnel mouth.
    c.rect(x + 150, y + 6, 170, h - 6, (30, 30, 32))
    c.fill_poly([(x + 150, y + 6), (x + 320, y + 6), (x + 300, y + 2),
                 (x + 170, y + 2)], (30, 30, 32))
    c.rect(x, y + h - 10, w, 10, (70, 70, 74))
    # Truck and flames.
    c.rect(x + 200, y + h - 24, 60, 14, (200, 60, 20))
    c.disc(x + 212, y + h - 10, 4, BLACK)
    c.disc(x + 248, y + h - 10, 4, BLACK)
    c.fill_poly([(x + 214, y + h - 24), (x + 230, y + h - 40),
                 (x + 246, y + h - 24)], (255, 160, 0))
    c.fill_poly([(x + 222, y + h - 24), (x + 230, y + h - 34),
                 (x + 238, y + h - 24)], (255, 220, 0))
    # Smoke.
    c.disc(x + 350, y + 12, 8, (200, 200, 200))
    c.disc(x + 368, y + 8, 10, (210, 210, 210))
    c.disc(x + 390, y + 14, 7, (200, 200, 200))


def scene_vote(c, x, y, w, h):
    c.rect(x, y, w, h, (240, 232, 208))
    # Ballot drum.
    c.rect(x + 190, y + 8, 84, h - 14, (150, 110, 60))
    c.rect(x + 190, y + 8, 84, 6, (110, 78, 40))
    c.rect(x + 186, y + 6, 92, 4, (90, 62, 30))
    # Glass marbles: coloured discs in a row and one dropping in.
    for i, col in enumerate(((200, 40, 40), (40, 90, 200), (40, 160, 80),
                             (240, 180, 20), (150, 60, 180))):
        c.disc(x + 60 + i * 26, y + h - 12, 8, col)
        c.rect(x + 57 + i * 26, y + h - 15, 3, 3, WHITE)
    c.disc(x + 232, y + 2, 7, (200, 40, 40))
    # Hand dropping the marble: simple block hand.
    c.rect(x + 216, y - 2, 34, 6, (210, 170, 130))


def scene_storm(c, x, y, w, h):
    c.rect(x, y, w, h, (150, 160, 178))
    # Rain.
    for i in range(14):
        rx = x + 12 + i * 32
        c.line(rx, y + 2, rx - 6, y + 16, (220, 228, 236))
    # Tents in a row.
    for i in range(3):
        tx = x + 60 + i * 130
        c.fill_poly([(tx, y + h - 6), (tx + 42, y + h - 34),
                     (tx + 84, y + h - 6)], TAN)
        c.line(tx + 42, y + h - 34, tx + 42, y + h - 6, (120, 96, 60))
    c.rect(x, y + h - 6, w, 6, (110, 100, 84))


def scene_btc(c, x, y, w, h):
    c.rect(x, y, w, h, NAVY)
    # Down-trend chart line.
    pts = [(x + 40, y + 10), (x + 150, y + 16), (x + 260, y + 26),
           (x + 370, y + 34)]
    for a, b in zip(pts, pts[1:]):
        c.line(a[0], a[1], b[0], b[1], (220, 60, 60))
        c.line(a[0], a[1] + 1, b[0], b[1] + 1, (220, 60, 60))
    # Bitcoin coin, left.
    c.disc(x + 40, y + h // 2, 15, ORANGE)
    c.text(x + 34, y + h // 2 - 10, "B", 3, WHITE)
    c.text(x + 300, y + h - 18, "$42,000", 2, (255, 120, 120))


SCENES = {"jet": scene_jet, "mine": scene_mine, "tunnel": scene_tunnel,
          "vote": scene_vote, "storm": scene_storm, "btc": scene_btc}


def card(c, x, y, scene, headline, deck, source):
    c.border(x, y, CARD_W, CARD_H, BLACK, 1)
    SCENES[scene](c, x + 1, y + 1, CARD_W - 2, SCENE_H)
    c.rect(x + 1, y + SCENE_H + 1, CARD_W - 2, 1, BLACK)
    hx = x + 10
    hy = y + SCENE_H + 8
    for line in c.wrap(headline, 2, CARD_W - 20)[:2]:
        c.text(hx, hy, line, 2, BLACK)
        hy += 16
    dy = y + SCENE_H + 42
    for line in c.wrap(deck, 1, CARD_W - 20)[:2]:
        c.text(hx, dy, line, 1, GRAY)
        dy += 9
    c.text(hx, y + CARD_H - 16,
           "SOURCE: %s - 6 DECEMBER 2026" % source, 1, RED)


def build():
    c = Canvas(W, H)
    c.rect(0, 0, W, H, PAPER)

    # Masthead.
    c.rect(0, 0, W, 96, BLACK)
    c.text_centered(28, "THE WORLD TODAY", 6, WHITE)
    c.rect(0, 96, W, 6, RED)

    # Dateline.
    c.text(MARGIN, 118, "SUNDAY, 6 DECEMBER 2026", 2, BLACK)
    right = "ONE DAY, ONE PICTURE"
    c.text(W - MARGIN - c.text_width(right, 2), 118, right, 2, GRAY)
    c.rect(MARGIN, 146, W - 2 * MARGIN, 2, BLACK)

    # Lead story.
    c.text(MARGIN, 160, "TOP STORY", 2, RED)
    c.text_centered(182, "FIRST U.S. MILITARY", 7, BLACK)
    c.text_centered(238, "EXECUTION IN 65 YEARS", 7, BLACK)
    c.rect(212, 300, 600, 4, RED)
    scene_lead(c, MARGIN, 314, W - 2 * MARGIN, 110)
    c.border(MARGIN, 314, W - 2 * MARGIN, 110, BLACK, 1)
    deck = ("NIDAL HASAN, THE FORT HOOD GUNMAN, IS PUT TO DEATH BY FIRING "
            "SQUAD - THE FIRST U.S. MILITARY EXECUTION IN 65 YEARS.")
    dy = 438
    for line in c.wrap(deck, 2, 880):
        c.text_centered(dy, line, 2, BLACK)
        dy += 18
    c.text_centered(482, "SOURCE: NBC NEWS - 6 DECEMBER 2026", 1, RED)
    c.rect(MARGIN, 502, W - 2 * MARGIN, 2, BLACK)

    # Six smaller stories, two columns x three rows.
    xs = (MARGIN, 524)
    ys = (516, 663, 810)
    for i, (scene, headline, deck, source) in enumerate(STORIES):
        card(c, xs[i % 2], ys[i // 2], scene, headline, deck, source)

    # Footer.
    c.rect(0, 956, W, 68, BLACK)
    c.text_centered(982, "SUNDAY, 6 DECEMBER 2026  |  THE WORLD TODAY",
                    2, WHITE)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, sha256 %s)"
          % (path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
