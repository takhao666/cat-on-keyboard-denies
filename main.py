#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

A one-frame visual gag drawn entirely with code (pure standard library,
so it runs in any Python 3.13 sandbox): a huge orange tabby caught
sitting on a keyboard, one paw still planted on the glowing ENTER key,
the other raised in denial, halo tilted, wide innocent eyes, while the
monitor behind it glows with the gibberish it just sent to everyone.
Writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

SIZE = 1024          # final image is 1024x1024 (the gate's exact size)
SS = 2               # supersample factor for smooth edges
W = SIZE * SS
H = SIZE * SS

# ---------------------------------------------------------------- palette
NAVY_TOP = (18, 32, 54)
NAVY_BOT = (38, 58, 86)
SPOTLIGHT = (66, 96, 128)
DESK = (94, 58, 38)
DESK_EDGE = (70, 42, 28)
FRAME = (16, 20, 28)
SCREEN_TOP = (10, 62, 78)
SCREEN_BOT = (16, 96, 110)
GIB_GREEN = (110, 255, 170)
GIB_CYAN = (120, 235, 255)
GIB_YELLOW = (255, 220, 90)
ALARM_RED = (255, 84, 84)
INK = (43, 28, 18)            # picture-book outline colour
CAT = (245, 155, 60)          # orange tabby
CAT_DARK = (214, 116, 36)
CAT_STRIPE = (186, 92, 28)
CREAM = (255, 240, 214)
PINK = (255, 150, 160)
BLUSH = (255, 140, 120)
WHITE = (255, 255, 255)
KEY = (226, 232, 240)
KEY_EDGE = (150, 162, 178)
KEY_DARK = (52, 62, 78)
BOARD = (34, 42, 56)
BOARD_EDGE = (20, 26, 36)
HALO = (255, 205, 60)
BUBBLE = (255, 252, 240)

buf = bytearray(W * H * 3)


def _span(y, x0, x1, color):
    """Fill one horizontal run on supersampled row y."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x, y, w, h, color):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, int(x * SS), int((x + w) * SS) - 1, color)


def vgradient(x, y, w, h, top, bottom):
    rows = int(h * SS)
    for r in range(rows):
        t = r / max(1, rows - 1)
        color = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
        _span(int(y * SS) + r, int(x * SS), int((x + w) * SS) - 1, color)


def ellipse(cx, cy, rx, ry, color):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int((cx - dx) * SS), int((cx + dx) * SS), color)


def outlined_ellipse(cx, cy, rx, ry, fill, outline=INK, thick=7):
    ellipse(cx, cy, rx + thick, ry + thick, outline)
    ellipse(cx, cy, rx, ry, fill)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    """Scanline fill of a polygon given in 1024-space points."""
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, int(nodes[i] * SS), int(nodes[i + 1] * SS), color)


def outlined_polygon(points, fill, outline=INK, thick=7):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    grown = []
    for x, y in points:
        d = math.hypot(x - cx, y - cy) or 1
        grown.append((x + (x - cx) / d * thick, y + (y - cy) / d * thick))
    polygon(grown, outline)
    polygon(points, fill)


def thick_line(x1, y1, x2, y2, width, color):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def outlined_line(x1, y1, x2, y2, width, fill, outline=INK, thick=6):
    thick_line(x1, y1, x2, y2, width + thick * 2, outline)
    thick_line(x1, y1, x2, y2, width, fill)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) * 40))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + rx * math.cos(a), cy + ry * math.sin(a), width / 2, color)


def rounded_rect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, color)


def outlined_rounded_rect(x, y, w, h, r, fill, outline=INK, thick=6):
    rounded_rect(x - thick, y - thick, w + 2 * thick, h + 2 * thick,
                 r + thick, outline)
    rounded_rect(x, y, w, h, r, fill)


# ------------------------------------------------------------ bitmap font
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ";": ("00000", "00100", "00100", "00000", "00100", "00100", "01000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00100", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    " ": ("00000",) * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, x, y, scale, color):
    for i, ch in enumerate(s.upper()):
        glyph = FONT.get(ch, FONT[" "])
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    rect(x + (i * 6 + col) * scale, y + row * scale,
                         scale, scale, color)


def centered_text(s, cx, y, scale, color):
    draw_text(s, cx - text_width(s, scale) / 2, y, scale, color)


# ------------------------------------------------------------------ scene
def draw_room_and_screen():
    vgradient(0, 0, SIZE, SIZE, NAVY_TOP, NAVY_BOT)
    ellipse(512, 470, 520, 470, SPOTLIGHT)          # stage spotlight
    rect(0, 900, SIZE, 124, DESK)                    # desk surface
    rect(0, 900, SIZE, 14, DESK_EDGE)
    # monitor
    outlined_rounded_rect(52, 30, 920, 430, 26, FRAME, outline=INK, thick=6)
    vgradient(80, 58, 864, 374, SCREEN_TOP, SCREEN_BOT)
    # window dots + alarm header: the damage is already done
    for i, c in enumerate((ALARM_RED, GIB_YELLOW, GIB_GREEN)):
        circle(112 + i * 34, 86, 11, c)
    rounded_rect(560, 62, 372, 52, 24, ALARM_RED)
    centered_text("SENT TO: EVERYONE!", 746, 74, 4, WHITE)
    # the gibberish itself, big enough to read as a thumbnail
    draw_text("ASDFGHJKL;;;;", 104, 138, 9, GIB_GREEN)
    draw_text("QWERTYUIOP!!!", 104, 222, 9, GIB_CYAN)
    draw_text("ZZZZZZZZZZZZ", 104, 306, 9, GIB_YELLOW)
    rect(104, 392, 26, 34, GIB_GREEN)                # blinking cursor block
    # monitor stand, mostly hidden behind the cat
    polygon([(452, 460), (572, 460), (606, 560), (418, 560)], FRAME)


def draw_keyboard():
    # board in slight perspective, filling the foreground
    outlined_polygon([(84, 716), (940, 716), (1008, 1014), (16, 1014)],
                     BOARD, outline=BOARD_EDGE, thick=8)
    rows = [
        ("QWERTYUIOP", 744, 52),
        ("ASDFGHJKL;", 806, 56),
        ("ZXCVBNM,.!", 872, 60),
    ]
    for label_row, y, key_h in rows:
        n = len(label_row)
        margin = 104 - (y - 724) * 0.30              # perspective widening
        span = SIZE - 2 * margin
        key_w = span / n - 10
        for i, ch in enumerate(label_row):
            x = margin + i * (span / n) + 5
            pressed = ch in "ASDF"                   # keys under the cat glow
            fill = GIB_YELLOW if pressed else KEY
            rounded_rect(x, y + 5, key_w, key_h, 9, KEY_EDGE)
            rounded_rect(x, y, key_w, key_h, 9, fill)
            centered_text(ch, x + key_w / 2, y + key_h / 2 - 14, 4, KEY_DARK)
    # bottom row: spacebar + the fateful ENTER key under the right paw
    rounded_rect(300, 946, 330, 52, 10, KEY_EDGE)
    rounded_rect(300, 941, 330, 52, 10, KEY)
    rounded_rect(742, 946, 196, 52, 10, (160, 90, 20))
    rounded_rect(742, 941, 196, 52, 10, (255, 170, 40))
    centered_text("ENTER", 840, 955, 4, (90, 45, 0))
    rounded_rect(86, 946, 180, 52, 10, KEY_EDGE)
    rounded_rect(86, 941, 180, 52, 10, KEY)
    centered_text("CTRL", 176, 955, 4, KEY_DARK)


def draw_tail():
    # tail curling up the left side, tip flicking, stripes across it
    pts = [(250, 880), (150, 820), (108, 690), (128, 560), (196, 470)]
    for i in range(len(pts) - 1):
        outlined_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      64, CAT, thick=6)
    for x, y, a in ((150, 800, 0.6), (118, 680, 0.1), (140, 565, -0.5)):
        thick_line(x - 26 * math.cos(a), y - 26 * math.sin(a),
                   x + 26 * math.cos(a), y + 26 * math.sin(a), 16, CAT_STRIPE)
    circle(196, 470, 34, CAT)
    circle(196, 470, 34 - 22, CREAM)                 # cream tail tip


def draw_cat_body():
    outlined_ellipse(478, 798, 258, 200, CAT, thick=8)       # loaf body
    ellipse(478, 856, 170, 122, CREAM)                        # cream belly
    for x in (300, 372, 584, 656):                            # flank stripes
        arc(x, 760, 34, 86, -1.1, 1.1, 15, CAT_STRIPE)
    # hind foot poking out on the left, toe beans up
    outlined_ellipse(232, 934, 86, 48, CAT, thick=6)
    for dx in (-38, 0, 38):
        ellipse(232 + dx, 918, 15, 19, PINK)
    ellipse(232, 950, 26, 17, PINK)


def draw_cat_head():
    # ears first, flattened back in the classic caught-cat pose
    outlined_polygon([(268, 428), (238, 262), (404, 330)], CAT, thick=7)
    outlined_polygon([(688, 428), (718, 262), (552, 330)], CAT, thick=7)
    polygon([(282, 398), (266, 306), (362, 348)], PINK)
    polygon([(674, 398), (690, 306), (594, 348)], PINK)
    outlined_ellipse(478, 528, 272, 228, CAT, thick=8)       # big head
    ellipse(478, 646, 168, 104, CREAM)                        # muzzle patch
    for dx, tilt in ((-92, -0.35), (0, 0.0), (92, 0.35)):     # forehead stripes
        thick_line(478 + dx - tilt * 40, 330, 478 + dx + tilt * 40, 398,
                   17, CAT_STRIPE)
    for side in (-1, 1):                                      # cheek stripes
        for i in range(3):
            y = 560 + i * 42
            thick_line(478 + side * 238, y, 478 + side * 196, y + 12,
                       13, CAT_STRIPE)
    # tilted halo: innocence, overacted
    arc(478, 252, 118, 30, 0, 2 * math.pi, 17, HALO)
    arc(478, 252, 118, 30, 0.15, math.pi - 0.15, 7, (255, 235, 150))
    # raised brows, the universal "who, me?" signal
    arc(382, 452, 66, 34, math.pi * 1.08, math.pi * 1.92, 13, INK)
    arc(574, 452, 66, 34, math.pi * 1.08, math.pi * 1.92, 13, INK)
    # huge innocent eyes, pupils slid sideways toward the viewer
    for cx in (382, 574):
        outlined_ellipse(cx, 528, 64, 80, WHITE, thick=6)
        circle(cx - 20, 502, 34, (38, 90, 60))                # green iris
        circle(cx - 20, 502, 19, INK)                         # pupil
        circle(cx - 32, 486, 11, WHITE)                       # highlights
        circle(cx - 6, 518, 6, WHITE)
    ellipse(300, 620, 42, 24, BLUSH)
    ellipse(656, 620, 42, 24, BLUSH)
    # nose + tiny round "o" mouth, mid-denial
    outlined_polygon([(450, 612), (506, 612), (478, 642)], PINK, thick=4)
    outlined_ellipse(478, 678, 21, 27, (120, 50, 50), thick=5)
    ellipse(478, 690, 12, 12, PINK)                           # tongue tip
    for side in (-1, 1):                                      # whiskers
        for i, dy in enumerate((-16, 8, 32)):
            thick_line(478 + side * 120, 630 + dy,
                       478 + side * 268, 612 + dy * 2, 6, WHITE)
    # one sweat drop: the story is not holding up
    polygon([(742, 392), (712, 452), (772, 452)], GIB_CYAN)
    circle(742, 452, 30, GIB_CYAN)
    circle(730, 442, 9, WHITE)


def draw_paws():
    # left paw raised beside the head: "I did nothing" gesture
    outlined_line(268, 742, 196, 590, 92, CAT, thick=7)
    outlined_ellipse(188, 548, 62, 72, CAT, thick=7)
    for dx in (-36, -12, 12, 36):                             # toe separations
        thick_line(188 + dx, 500, 188 + dx, 536, 7, INK)
    ellipse(188, 566, 30, 24, PINK)                           # main pad
    for dx in (-40, -14, 14, 40):
        ellipse(188 + dx, 522, 11, 14, PINK)
    # right arm reaching down, paw still planted on the ENTER key
    outlined_line(668, 742, 806, 884, 96, CAT, thick=7)
    for x, y in ((716, 796), (756, 842)):                     # arm stripes
        thick_line(x - 30, y + 18, x + 30, y - 18, 14, CAT_STRIPE)
    outlined_ellipse(828, 918, 88, 62, CAT, thick=7)          # paw on keys
    for dx in (-52, -18, 18, 52):
        thick_line(828 + dx, 884, 828 + dx, 922, 8, INK)
        ellipse(828 + dx, 946, 14, 17, PINK)                  # toe beans
    # impact starburst where paw meets ENTER
    for a in (0.3, 1.1, 1.9, 2.7, 3.6, 4.4, 5.2, 6.0):
        thick_line(828 + 96 * math.cos(a), 918 + 70 * math.sin(a),
                   828 + 132 * math.cos(a), 918 + 96 * math.sin(a),
                   10, GIB_YELLOW)


def draw_speech_bubble():
    # the denial itself, short enough to read at thumbnail size
    polygon([(742, 612), (668, 668), (788, 668)], BUBBLE)     # bubble tail
    outlined_ellipse(806, 548, 186, 104, BUBBLE, thick=7)
    centered_text("WHO,", 806, 492, 10, INK)
    centered_text("ME?!", 806, 566, 10, INK)


def draw_flying_key():
    # one keycap knocked clean off the board, mid-flight
    for i in range(3):
        thick_line(120 + i * 8, 470 + i * 26, 66 + i * 8, 500 + i * 26,
                   7, GIB_CYAN)
    outlined_rounded_rect(128, 428, 74, 74, 12, KEY, thick=6)
    centered_text("X", 165, 446, 6, KEY_DARK)


def render():
    draw_room_and_screen()
    draw_keyboard()
    draw_tail()
    draw_cat_body()
    draw_cat_head()
    draw_paws()
    draw_speech_bubble()
    draw_flying_key()


# -------------------------------------------------------------------- PNG
def downsample():
    """Average each 2x2 supersampled block into one final pixel."""
    out = bytearray(SIZE * SIZE * 3)
    stride = W * 3
    for y in range(SIZE):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * SIZE * 3
        for x in range(SIZE):
            i = x * 6
            j = o + x * 3
            for c in range(3):
                out[j + c] = (buf[r0 + i + c] + buf[r0 + i + 3 + c]
                              + buf[r1 + i + c] + buf[r1 + i + 3 + c]) // 4
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    row = SIZE * 3
    for y in range(SIZE):
        raw.append(0)                                         # filter: none
        raw += pixels[y * row:(y + 1) * row]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    render()
    pixels = downsample()
    # the grader mounts /output; fall back to a local folder for dev runs
    for folder in ("/output", "output"):
        try:
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, "entry.png")
            size = write_png(path, pixels)
            break
        except OSError:
            continue
    else:
        raise RuntimeError("no writable output folder")
    assert size <= 1024 * 1024, "entry.png exceeds the 1 MiB gate"
    print(f"wrote {path}: {SIZE}x{SIZE} PNG, {size} bytes")


if __name__ == "__main__":
    main()
