"""The window of the room: the sky, four places in Sri Lanka to choose from, and the wooden frame.

The glass is 72 x 56 pixels. sky() and frame() paint on the picture of the room, because the lamp shines on them.
The views are drawn on a Canvas of their own, so clouds, stars and the train can move behind them.
"""
import math
from random import Random

from .canvas import Canvas
from .colour import mix, tone
from .raster import BAYER, double

GLASS = (72, 56)
PANES = [(0, 0, 34, 19), (38, 0, 34, 19), (0, 22, 34, 34), (38, 22, 34, 34)]        # between the wooden bars


def enlarge(small):
    """A Canvas at twice the size, with smooth diagonals."""
    names = {colour: chr(0x100 + i) for i, colour in enumerate(dict.fromkeys(small.px.values()))}
    rows = double(["".join(names.get(small.px.get((x, y)), ".") for x in range(small.w)) for y in range(small.h)], full=True)
    big = Canvas(small.w * 2, small.h * 2)
    big.sprite(0, 0, rows, {ch: colour for colour, ch in names.items()})
    return big


# --------------------------------------------------------------------------- the sky and the frame
def sky(r, x, y, p, night):
    """The sky gets lighter towards the horizon. The moon stands in it at night, the sun by day."""
    w, h = GLASS
    steps = [p["sky1"], mix(p["sky1"], p["sky2"], 0.5), p["sky2"], mix(p["sky2"], p["sky3"], 0.5), p["sky3"]]
    mx, my, size = 55, 10, 5 if night else 6
    for j in range(h):
        for i in range(w):
            at = min(j / 40, 1) * (len(steps) - 1)
            step = min(int(at + (BAYER[j % 4][i % 4] + 0.5) / 16), len(steps) - 1)
            colour, far = steps[step], math.hypot(i + 0.5 - mx, (j + 0.5 - my))
            if far < 15:
                glow = 0.34 if far < 8.5 else 0.2 if far < 11.5 else 0.09
                colour = mix(colour, p["orb"], glow if night else glow * 1.3)
            r.dot(x + i, y + j, colour, shine=1)
    r.ellipse(x + mx, y + my, size, size, p["orb"], shine=1)
    if night:
        for a, b, s in ((-1.5, -1.5, 1.3), (1.5, 0.5, 1), (-0.5, 2.5, 0.8)):
            r.ellipse(x + mx + a, y + my + b, s, s, p["orb_lo"], shine=1)
    else:
        r.ellipse(x + mx, y + my, size - 2, size - 2, tone(p["orb"], 0.4), shine=1)


def frame(r, x, y, p):
    """The wood around the glass, 84 x 68, the sill and the curtains. x, y = the upper left corner of the wood."""
    w, h = GLASS
    wood, lo, hi = p["wood"], p["wood_lo"], p["wood_hi"]
    r.shadow([(x + 4, y + 2), (x + 92, y + 2), (x + 92, y + 72), (x + 4, y + 72)], 0.3)
    r.frame(x, y, w + 12, h + 12, lo, 1)
    r.frame(x + 1, y + 1, w + 10, h + 10, wood, 5)
    r.rect(x + 1, y + 1, w + 10, 1, hi)
    r.rect(x + 1, y + 1, 1, h + 10, hi)
    r.frame(x + 5, y + 5, w + 2, h + 2, lo, 1)
    r.rect(x + 40, y + 6, 4, h, wood)
    r.rect(x + 40, y + 6, 1, h, hi)
    r.rect(x + 43, y + 6, 1, h, lo)
    r.rect(x + 6, y + 25, w, 3, wood)
    r.rect(x + 6, y + 25, w, 1, hi)
    r.rect(x + 6, y + 27, w, 1, lo)
    r.box(x - 5, y + h + 12, w + 22, 5, hi)
    r.shadow([(x - 3, y + h + 17), (x + w + 16, y + h + 17), (x + w + 13, y + h + 22), (x, y + h + 22)], 0.4)


def curtains(r, x, y, p):
    """Two curtains, held together in the middle, on a metal bar."""
    c, tall = p["rug1"], 86
    for side in (0, 1):
        for j in range(tall):
            pull = 1 - 0.42 * math.exp(-((j - 56) / 17) ** 2)       # how wide the cloth is in this row
            wide = round(19 * pull)
            for i in range(wide):
                fold = math.sin(i / pull * 1.15 + 0.4)
                colour = tone(c, 0.16 * fold - 0.05 - (0.16 if i == wide - 1 else 0))
                r.dot(x - 14 + i if side == 0 else x + 97 - i, y - 5 + j, colour)
        r.rect(x - 14 if side == 0 else x + 87, y + 50, 11, 3, p["rug3"])
        r.rect(x - 14 if side == 0 else x + 87, y + 52, 11, 1, tone(p["rug3"], -0.3))
    r.rect(x - 17, y - 8, 118, 2, p["metal_lo"])
    r.rect(x - 17, y - 8, 118, 1, p["metal"])
    for end in (x - 19, x + 99):
        r.rounded(end, y - 9, 4, 4, 1, p["gold"])


# --------------------------------------------------------------------------- Colombo
def palm(c, x, y, p, size=1.0):
    """A coconut palm; x, y = the foot of its trunk."""
    top_x, top_y = x - round(7 * size), y - round(27 * size)
    n = y - top_y
    for i in range(n + 1):
        t = i / n
        c.rect(round(x - 7 * size * t * t), y - i, 2 if t < 0.7 else 1, 1, p["palm"])
        if i % 3 == 0:
            c.dot(round(x - 7 * size * t * t), y - i, p["palm_hi"])
    for angle, long in ((-2.95, 15), (-2.45, 14), (-2.0, 11), (-1.25, 11), (-0.75, 14), (-0.25, 15), (0.2, 12), (2.9, 12)):
        px = py = None
        for i in range(round(long * size)):
            t = i / long
            lx, ly = top_x + math.cos(angle) * i, top_y + math.sin(angle) * i + 9 * size * t * t
            lx, ly = round(lx), round(ly)
            if (lx, ly) == (px, py):
                continue
            px, py = lx, ly
            c.dot(lx, ly, p["palm_hi"] if angle < -0.9 and i % 3 else p["palm"])
            for k in range(1, 3 if 0.15 < t < 0.8 else 2):
                c.dot(lx, ly + k, p["palm"])


def colombo(c, p, night):
    """The skyline at the water: the Lotus Tower, the twin towers, the leaning tower, and a palm tree."""
    dice, low = Random(4), 42
    far = mix(p["city"], p["sky3"], 0.5)
    x = 0
    while x < 72:
        w, h = 3 + dice.randrange(5), 4 + dice.randrange(9)
        c.rect(x, low - h, w, h, far)
        x += w
    lit, dim = p["lit"], mix(p["city"], p["lit"], 0.35)

    def tower(x, w, h, step=3):
        c.rect(x, low - h, w, h, p["city"])
        c.rect(x, low - h, 1, h, tone(p["city"], 0.12))
        for wy in range(low - h + 2, low - 1, step):
            for wx in range(x + 1, x + w - 1, 2):
                chance = dice.random()
                if chance < 0.62:
                    c.dot(wx, wy, lit if chance < 0.36 else dim)

    for x, w, h in ((0, 6, 11), (6, 5, 17), (24, 6, 13), (30, 5, 9), (48, 6, 15), (67, 5, 12)):
        tower(x, w, h)
    tower(36, 5, 26, 2)
    tower(42, 5, 26, 2)
    c.rect(38, low - 28, 1, 2, p["city"])
    c.rect(44, low - 28, 1, 2, p["city"])
    tower(61, 5, 24, 2)                                 # two towers lean against each other
    for j in range(22):
        left = 55 + round(j * 0.27)
        c.rect(left, low - 1 - j, 5, 1, p["city"])
        c.dot(left, low - 1 - j, tone(p["city"], 0.12))
        if j % 2:
            for k in (1, 3):
                if dice.random() < 0.6:
                    c.dot(left + k, low - 1 - j, lit)
    # the Lotus Tower
    t = 17
    for j in range(low - 20, low):
        wide = 1 if j < low - 7 else 1 + (j - low + 8) // 3
        c.rect(t - wide, j, 2 * wide + 1, 1, p["tower"])
        c.dot(t - wide, j, tone(p["tower"], 0.3))
        c.dot(t + wide, j, tone(p["tower"], -0.3))
    for j, half in enumerate((1, 3, 5, 6, 6, 5, 4, 3, 2, 1), 11):
        for i in range(-half, half + 1):
            petal = p["petal_lo"] if i % 4 == 2 or abs(i) == half else p["petal"]
            c.dot(t + i, j, tone(petal, 0.25) if j < 14 and i % 4 == 0 else petal)
    c.rect(t - 5, 14, 11, 1, tone(p["petal"], 0.45))
    c.rect(t - 1, 9, 3, 2, p["tower"])
    c.rect(t, 2, 1, 7, p["silver"])
    # the water with the lights of the city
    c.rect(0, low, 72, 14, p["sea"])
    c.rect(0, low, 72, 1, mix(p["sea"], p["glint"], 0.55))
    for j in range(1, 14):
        for i in range(72):
            above = c.px.get((i + (j % 3 == 1) - (j % 5 == 2), low - 1 - round(j * 2.2)))
            if above and above != far and (i + j) % 4 and dice.random() > j / 17:
                c.dot(i, low + j, mix(p["sea"], above, 0.4 - 0.018 * j))
    palm(c, 69, 55, p, 1.05)


# --------------------------------------------------------------------------- the other places, drawn at half size
def ridge(c, x, y, tops, low, colour):
    """A line of hills or sand: every character is the height of one column (0-9, then a = 10, b = 11, ...)."""
    for i, top in enumerate(tops):
        c.rect(x + i, y + int(top, 36), 1, low - int(top, 36), colour)


def bridge(c, p):
    """The Nine Arch Bridge between the hills of Ella."""
    ridge(c, 0, 0, "feeddccbbbccddeeffffeedcbbaaabbccdde", 20, p["hill1"])
    ridge(c, 0, 0, "ijjjkkkkkkkjjjjkkkkkkkkkjjjjkkkkjjji", 28, p["hill2"])
    c.rect(0, 17, 36, 1, p["stone"])
    c.rect(0, 18, 36, 2, p["stone_lo"])
    for i in range(9):
        c.rect(i * 4, 18, 1, 9, p["stone"])
        c.dot(i * 4 + 2, 19, p["hill2"])
    ridge(c, 0, 0, "nnooooppppppppppppppppppppooooonnnnn", 28, p["hill3"])
    for a, b in [(1, 25), (3, 25), (5, 26), (7, 26), (9, 27), (12, 26), (14, 27), (17, 26), (20, 27), (22, 26), (25, 26),
                 (27, 25), (29, 26), (31, 25), (33, 24), (34, 26)]:
        c.rect(a, b, 2, 1, p["hill4"])


def train(c, p):
    """The blue train on the bridge: three carriages and an engine."""
    x, y = 5, 13
    for a in (0, 7, 14, 21):
        c.rect(x + a, y, 6, 4, p["train_lo"])
        c.rect(x + a, y + 1, 6, 2, p["train"])
        if a < 21:
            c.dot(x + a + 1, y + 1, p["lit"])
            c.dot(x + a + 3, y + 1, p["lit"])
            c.dot(x + a + 6, y + 3, p["stone_lo"])
    c.rect(x + 24, y + 1, 2, 1, p["lit"])
    c.dot(x + 26, y + 2, p["glow"])


def rock(c, p):
    """The Sigiriya rock behind the trees, with its reflection in the water."""
    ridge(c, 0, 0, "ijjiihhhiijjjjjjjjjjjjjjjjjjiihhhiij", 21, p["hill1"])
    edges = [(12, 22), (11, 23), (10, 24), (10, 25), (9, 25), (9, 26), (9, 26), (9, 26), (8, 26), (8, 27), (8, 27), (8, 27),
             (7, 28), (6, 29), (5, 30), (4, 31)]
    for row, (a, b) in enumerate(edges, 5):
        c.rect(a, row, b - a + 1, 1, p["rock"])
        shade = (b - a) // 3
        c.rect(b - shade, row, shade + 1, 1, p["rock_lo"])
    for a, b, h in [(12, 7, 7), (15, 9, 9), (18, 8, 5), (11, 15, 3)]:
        c.rect(a, b, 1, h, p["rock_hi"])
    for a, b, h in [(14, 13, 5), (17, 14, 4), (22, 7, 3)]:
        c.rect(a, b, 1, h, p["rock_lo"])
    c.rect(15, 4, 2, 1, p["rock_lo"])       # the ruins on top
    for a, w in [(12, 3), (17, 2), (20, 3)]:
        c.rect(a, 4, w, 1, p["hill2"])
    ridge(c, 0, 0, "iihhiijjkjjkkllkkllllkkllkkjjkjjihhi", 24, p["hill2"])
    for a, b in [(2, 20), (5, 21), (8, 22), (12, 22), (16, 22), (21, 22), (25, 22), (28, 21), (31, 21), (33, 20)]:
        c.rect(a, b, 2, 1, p["hill3"])
    c.rect(0, 23, 36, 5, p["sea"])
    c.rect(0, 23, 36, 1, p["hill3"])
    for row, a, w in [(24, 10, 16), (25, 11, 14), (26, 12, 12)]:
        c.rect(a, row, w, 1, p["rock_lo"])


def shore(c, p):
    c.rect(0, 15, 36, 8, p["sea"])
    c.rect(0, 15, 36, 1, p["glint"])
    sand = "nnnmmmmnnnnnmmmmmnnnnnnmmmmllllllmmm"
    ridge(c, 0, 0, sand, 28, p["shore"])
    for i, top in enumerate(sand):
        c.dot(i, int(top, 36) - 1, p["foam"])
    for a, b in [(3, 25), (10, 26), (16, 25), (22, 27), (27, 25)]:
        c.rect(a, b, 2, 1, p["shore_lo"])


def boat(c, p):
    x, y = 11, 9
    for row, (a, w) in enumerate([(1, 5), (1, 5), (1, 5), (2, 4), (2, 4)]):
        c.rect(x + a, y + row, w, 1, p["sail"])
    c.rect(x, y + 5, 7, 1, p["wood_lo"])
    c.rect(x + 1, y + 6, 5, 1, p["wood_lo"])


def half_size(draw):
    """Turns a drawing of 36 x 28 pixels into one that fills the glass."""
    def big(c, p, night):
        small = Canvas(36, 28)
        draw(small, p)
        c.px.update(enlarge(small).px)
    return big


def fisherman(c, x, y, p):
    """A stilt fisherman; x, y = the crossbar he sits on."""
    dark, skin, cloth = p["dark"], p["skin"], p["red"]
    c.rect(x, y - 13, 1, 24, dark)                          # the stilt and its crossbar
    c.rect(x - 2, y, 9, 1, dark)
    for i in range(10):                                     # the rod and its line
        c.dot(x + 6 + i, y - 7 - i, dark)
    for j in range(y - 14, y + 5, 2):
        c.dot(x + 16, j, p["glint"])
    c.rect(x + 2, y - 12, 3, 3, skin)                       # head, body, arms, legs
    c.rect(x + 2, y - 13, 3, 1, p["foam"])
    c.rect(x + 2, y - 9, 3, 5, skin)
    c.dot(x + 1, y - 8, skin)
    c.rect(x + 5, y - 8, 1, 2, skin)
    c.rect(x + 1, y - 4, 5, 4, cloth)
    c.rect(x + 1, y - 1, 5, 1, p["red_lo"])
    c.rect(x + 2, y + 1, 1, 3, skin)
    c.rect(x + 4, y + 1, 1, 3, skin)


def beach(c, p, night):
    fisherman(c, 9, 38, p)
    fisherman(c, 41, 42, p)
    palm(c, 70, 55, p, 1.0)


# name: (what it shows, what stands behind, what moves, how it moves, what stands in front, where the water glitters)
VIEWS = {
    "colombo": ("Colombo, with the Lotus Tower", None, None, "", colombo,
                ((3, 45, 6), (24, 49, 8), (47, 44, 6), (54, 51, 8), (13, 53, 5), (34, 46, 5))),
    "hills": ("the Nine Arch Bridge near Ella", half_size(bridge), half_size(train), "tr", None, ()),
    "sigiriya": ("the Sigiriya rock", half_size(rock), None, "", None, ((6, 50, 6), (56, 52, 8), (60, 48, 6), (14, 54, 4), (48, 54, 8))),
    "beach": ("stilt fishermen on the south coast", half_size(shore), half_size(boat), "cl", beach,
              ((2, 35, 5), (19, 33, 6), (56, 32, 6), (26, 39, 6), (1, 41, 4))),
}
