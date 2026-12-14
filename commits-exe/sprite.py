"""The little pixel agent that types on the card: a green blob with an antenna,
two eyes and four legs, hammering a laptop with both hands.

Built from code, not an image: each frame is a pixel grid, turned into run-length
rects. card.py plays the frames with CSS (one @keyframes per frame).
"""

W, H = 28, 15          # grid size in pixels; the feet stand on row H-1
MS = 140               # milliseconds per frame

COLORS = {
    "b": "#39d353",    # body
    "d": "#26a641",    # far arm (a shade darker, so it reads as behind)
    "k": "#0b0f14",    # eyes
    "s": "#2ee6c5",    # screen glow / antenna tip
    "S": "#1b8f7b",    # screen glow, dimmed
    "e": "#8b949e",    # laptop, light edge
    "l": "#3d444d",    # laptop, dark body
}


def frame(near_down, far_down, blink=False, dim=False):
    g = [["."] * W for _ in range(H)]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = c

    # antenna
    put(5, 0, "s")
    for y in (1, 2, 3):
        put(5, y, "b")
    # body: 9x9 with the corners cut
    for y in range(4, 13):
        for x in range(1, 10):
            if (y in (4, 12)) and x in (1, 9):
                continue
            put(x, y, "b")
    # eyes (looking right, at the screen)
    for x in (5, 8):
        for y in ((7,) if blink else (6, 7)):
            put(x, y, "k")
    # legs
    for x in (2, 4, 6, 8):
        put(x, 13, "b")
        put(x, 14, "b")
    # laptop base (keyboard), sitting on the same floor
    for x in range(13, 25):
        put(x, 13, "e")
        put(x, 14, "l")
    # screen: hinge at the far end, leaning back
    scr = [(24, 12), (24, 11), (25, 10), (25, 9), (26, 8), (26, 7), (27, 6), (27, 5)]
    for x, y in scr:
        put(x, y, "e")
    for x, y in scr[1:]:
        put(x - 1, y, "S" if dim else "s")
    # far arm (behind), then near arm on top
    if far_down:
        for x, y in ((10, 9), (11, 9), (12, 10), (13, 11), (14, 12), (15, 12)):
            put(x, y, "d")
    else:
        for x, y in ((10, 8), (11, 8), (12, 9), (13, 10), (14, 11)):
            put(x, y, "d")
    if near_down:
        for x, y in ((10, 10), (11, 10), (12, 11), (13, 12), (14, 12)):
            put(x, y, "b")
    else:
        for x, y in ((10, 9), (11, 9), (12, 10), (13, 11)):
            put(x, y, "b")
    return g


def rects(g):
    out = []
    for y, row in enumerate(g):
        x = 0
        while x < W:
            c = row[x]
            if c == ".":
                x += 1
                continue
            n = 1
            while x + n < W and row[x + n] == c:
                n += 1
            out.append((c, x, y, n, 1))
            x += n
    return out


FRAMES = [
    rects(frame(True, False)),                 # 0 near hand down
    rects(frame(False, True)),                 # 1 far hand down
    rects(frame(True, False, blink=True)),     # 2 blink
    rects(frame(False, True, dim=True)),       # 3 screen flickers
]
SEQ = [0, 1, 0, 1, 0, 1, 2, 1, 0, 1, 0, 3, 0, 1, 0, 1]
