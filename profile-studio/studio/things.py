"""The things in the room, drawn with small pixels. Each function paints one thing on a Raster.

x, y = the upper left corner; p = the colours (from palette.py). tone() makes lighter and darker steps of a colour.
"""
import math
from random import Random

from . import icons
from . import sprites as S
from .colour import mix, tone
from .raster import double


def colours(p, key):
    return {ch: p[name] for ch, name in key.items()}


def shape(r, x, y, rows, colour, shine=0):
    """A one-colour shape written as text; '#' is a painted pixel."""
    r.sprite(x, y, [row.replace(" ", ".") for row in rows], {"#": colour}, shine)


# --------------------------------------------------------------------------- the room itself
def wall(r, p, floor):
    r.rect(0, 0, r.w, floor, p["wall"])
    for x in range(10, r.w, 22):
        r.rect(x, 0, 1, floor, p["stripe"])
        r.rect(x + 1, 0, 1, floor, tone(p["wall"], 0.05))
    r.rect(0, floor - 8, r.w, 8, p["skirt"])
    r.rect(0, floor - 8, r.w, 1, tone(p["skirt"], 0.2))
    r.rect(0, floor - 6, r.w, 1, tone(p["skirt"], -0.25))
    r.rect(0, floor - 1, r.w, 1, tone(p["skirt"], -0.5))


def boards(r, p, floor):
    """Wooden boards. The rows get taller towards the front."""
    dice, y, row = Random(11), floor, 0
    while y < r.h:
        tall, x = 5 + row * 2, -dice.randrange(60)
        while x < r.w:
            long = 70 + dice.randrange(50)
            wood = tone(p["floor"], dice.uniform(-0.1, 0.06))
            r.rect(x, y, long, tall, wood)
            for _ in range(2 + tall // 4):         # the grain of the wood
                gx, gy = x + 4 + dice.randrange(long - 24), y + 1 + dice.randrange(max(tall - 2, 1))
                r.rect(gx, gy, 6 + dice.randrange(16), 1, tone(wood, dice.choice((-0.12, -0.08, 0.05))))
            r.rect(x, y, 1, tall, p["plank"])
            r.rect(x + 1, y, long - 1, 1, tone(wood, 0.09))
            x += long
        r.rect(0, y + tall - 1, r.w, 1, p["plank"])
        y, row = y + tall, row + 1


def rug(r, cx, cy, rx, ry, p):
    r.ellipse(cx, cy + 1, rx, ry, tone(p["rug1"], -0.4))
    r.ellipse(cx, cy, rx, ry, p["rug1"])
    r.ellipse(cx, cy, rx * 0.93, ry * 0.86, p["rug2"])
    r.ellipse(cx, cy, rx * 0.88, ry * 0.76, p["rug1"])
    r.ellipse(cx, cy, rx * 0.62, ry * 0.52, p["rug2"])
    r.ellipse(cx, cy, rx * 0.57, ry * 0.42, tone(p["rug1"], -0.12))
    for i in range(36):                             # a ring of stitches
        a = 2 * math.pi * i / 36
        r.rect(round(cx + rx * 0.755 * math.cos(a)) - 1, round(cy + ry * 0.645 * math.sin(a)), 3, 1, p["rug3"])


# --------------------------------------------------------------------------- furniture
def desk(r, x, y, w, p, floor, drawers=True):
    """A wooden desk with a metal leg and a drawer unit."""
    low = floor + 17
    r.box(x + 6, y + 7, 4, low - y - 7, p["stand"])
    r.rect(x + 3, low - 2, 12, 2, tone(p["stand"], -0.25))
    if drawers:
        dx, dw, dh = x + w - 44, 38, low - y - 11
        r.rect(dx, y + 7, dw, dh, p["wood_lo"])
        for i in range(2):
            top = y + 9 + i * (dh // 2)
            r.box(dx + 2, top, dw - 4, dh // 2 - 2, p["wood"])
            r.rect(dx + 13, top + 5, 12, 2, p["gold"])
            r.rect(dx + 13, top + 7, 12, 1, tone(p["wood"], -0.4))
        r.rect(dx + 2, low - 4, 4, 4, tone(p["wood_lo"], -0.3))
        r.rect(dx + dw - 6, low - 4, 4, 4, tone(p["wood_lo"], -0.3))
    r.rect(x, y, w, 7, p["wood"])
    r.rect(x, y, w, 2, p["wood_hi"])
    r.rect(x, y, w, 1, tone(p["wood_hi"], 0.25))
    r.rect(x, y + 6, w, 1, p["wood_lo"])
    dice = Random(5)
    for _ in range(w // 14):
        r.rect(x + dice.randrange(w - 18), y + 3 + dice.randrange(3), 5 + dice.randrange(12), 1, tone(p["wood"], -0.1))
    r.shadow([(x + 3, y + 7), (x + w - 3, y + 7), (x + w - 3, y + 12), (x + 3, y + 12)], 0.4)


def screen(r, x, y, w, h, p, foot):
    """A flat screen on a stand; h is without the stand."""
    mid = x + w // 2
    r.rect(mid - 5, y + h, 10, 7, tone(p["stand"], -0.2))
    r.rect(mid - 5, y + h, 3, 7, p["stand"])
    r.rounded(mid - foot, y + h + 6, 2 * foot, 3, 1, p["stand"])
    r.rect(mid - foot + 1, y + h + 6, 2 * foot - 2, 1, tone(p["stand"], 0.25))
    r.rounded(x, y, w, h, 2, p["bezel_hi"])
    r.rounded(x + 1, y + 1, w - 2, h - 2, 1, p["bezel"])
    r.rect(x + 3, y + 3, w - 6, h - 7, p["screen"], shine=1)
    r.rect(mid - 2, y + h - 3, 4, 1, p["t_feat"], shine=1)


def keyboard(r, x, y, p):
    r.rounded(x, y, 50, 5, 1, p["bezel"])
    r.rect(x + 1, y, 48, 1, p["bezel_hi"])
    for i in range(12):
        r.rect(x + 2 + i * 4, y + 2, 3, 1, tone(p["bezel_hi"], -0.1))
    r.rect(x + 14, y + 4, 20, 1, tone(p["bezel_hi"], -0.2))
    r.rounded(x + 56, y + 1, 8, 4, 2, p["mug"])
    r.rect(x + 59, y + 1, 1, 2, p["accent"])


def tower(r, x, y, p):
    """The computer under the desk: 26 x 38."""
    r.box(x, y, 26, 36, p["bezel"])
    r.rect(x, y, 26, 1, p["bezel_hi"])
    r.rect(x + 3, y + 3, 20, 30, tone(p["bezel"], 0.05))
    for cy in (y + 11, y + 25):
        r.ellipse(x + 13, cy, 6.5, 6.5, p["t_fix"], shine=1)
        r.ellipse(x + 13, cy, 5.5, 5.5, mix(p["bezel"], p["t_fix"], 0.3), shine=1)
        r.ellipse(x + 13, cy, 4.5, 4.5, tone(p["bezel"], -0.1), shine=1)
        for a, b in ((-3, -1), (-2, -2), (0, -3), (1, -4), (2, 0), (3, 1), (1, 2), (0, 3), (-2, 2), (-3, 3)):
            r.dot(x + 12 + a, cy + b, mix(p["bezel"], p["t_fix"], 0.45), shine=1)
        r.rect(x + 12, cy - 1, 2, 2, p["bezel_hi"], shine=1)
    r.rect(x + 2, y + 36, 5, 2, tone(p["bezel"], -0.4))
    r.rect(x + 19, y + 36, 5, 2, tone(p["bezel"], -0.4))


def chair(r, x, y, p):
    """An office chair seen from behind: 44 x 58."""
    c, dark = p["stand"], tone(p["stand"], -0.35)
    r.rect(x + 20, y + 40, 5, 10, dark)
    r.rect(x + 20, y + 40, 2, 10, tone(c, 0.2))
    for side in (-1, 1):
        r.line(x + 22, y + 49, x + 22 + side * 17, y + 53, dark, 2)
        r.ellipse(x + 22.5 + side * 17, y + 56, 2.4, 2.2, tone(c, -0.6))
    r.line(x + 22, y + 49, x + 22, y + 54, dark, 2)
    r.ellipse(x + 23, y + 57, 2.4, 2.2, tone(c, -0.6))
    r.rounded(x + 3, y + 34, 38, 7, 3, tone(c, -0.15))
    r.rect(x + 5, y + 34, 34, 1, tone(c, 0.15))
    for side in (x, x + 40):                        # the arms
        r.rounded(side, y + 20, 4, 3, 1, tone(c, 0.12))
        r.rect(side + 1, y + 23, 2, 12, dark)
    r.rounded(x + 5, y + 2, 34, 34, 6, tone(c, 0.34))
    r.rounded(x + 6, y + 3, 32, 32, 5, tone(c, -0.12))
    r.rounded(x + 9, y + 6, 26, 26, 4, p["rug3"])
    r.rounded(x + 10, y + 7, 24, 24, 3, c)
    for j in range(y + 10, y + 30, 3):              # the net of the back
        r.rect(x + 12, j, 20, 1, tone(c, -0.2))
    r.rect(x + 21, y + 7, 2, 24, tone(c, -0.3))
    r.rounded(x + 12, y - 6, 20, 8, 3, tone(c, 0.3))
    r.rounded(x + 13, y - 5, 18, 6, 2, tone(c, -0.1))


def lamp(r, x, y, p, on):
    """A desk lamp; x, y = the middle of its foot. Returns the place of the bulb."""
    m = p["metal_lo"]
    r.rounded(x - 8, y - 3, 16, 3, 1, m)
    r.rect(x - 7, y - 3, 14, 1, tone(m, 0.3))
    r.line(x - 1, y - 4, x - 7, y - 20, m, 2)
    r.line(x - 7, y - 21, x + 3, y - 33, m, 2)
    r.rect(x - 8, y - 22, 4, 4, tone(m, 0.25))
    r.poly([(x + 1, y - 36), (x + 7, y - 37), (x + 15, y - 27), (x - 5, y - 25)], p["gold"])
    r.poly([(x + 1, y - 36), (x + 4, y - 37), (x + 1, y - 26), (x - 5, y - 25)], tone(p["gold"], 0.3))
    r.rect(x + 1, y - 38, 6, 2, tone(p["gold"], -0.2))
    r.line(x - 5, y - 25, x + 14, y - 27, p["gold_lo"])
    if on:
        r.rect(x + 1, y - 25, 9, 2, "#fff3cf", shine=1)
    return x + 5, y - 25


def mug(r, x, y, p):
    """12 x 12, standing on y + 12."""
    r.rounded(x + 9, y + 3, 5, 6, 2, tone(p["mug"], -0.1))
    r.rect(x + 9, y + 5, 3, 2, tone(p["wall"], -0.2))
    r.rounded(x, y, 10, 12, 1, p["mug"])
    r.rect(x + 7, y + 1, 2, 10, p["mug_lo"])
    r.rect(x + 1, y, 8, 1, tone(p["mug"], -0.45))
    shape(r, x + 2, y + 4, [".#.#.", "#####", ".###.", "..#.."], p["block1"])


# --------------------------------------------------------------------------- shelves and what stands on them
def shelf(r, x, y, w, p, brackets):
    for b in brackets or ():
        r.rect(x + b, y + 4, 3, 7, p["wood_lo"])
        r.rect(x + b, y + 4, 1, 7, p["wood"])
    r.rect(x, y, w, 4, p["wood"])
    r.rect(x, y, w, 1, tone(p["wood_hi"], 0.15))
    r.rect(x, y + 1, w, 1, p["wood_hi"])
    r.rect(x, y + 3, w, 1, p["wood_lo"])
    r.shadow([(x + 2, y + 4), (x + w, y + 4), (x + w + 3, y + 10), (x + 5, y + 10)], 0.35)


def trophy(r, x, y, p):
    """22 x 26"""
    g, lo, hi = p["gold"], p["gold_lo"], tone(p["gold"], 0.45)
    for side in (0, 15):
        r.rounded(x + side, y + 2, 7, 9, 3, lo)
        r.rounded(x + side + 2, y + 4, 3, 5, 1, tone(p["wall"], -0.12))
    r.poly([(x + 3, y), (x + 19, y), (x + 18, y + 8), (x + 14, y + 13), (x + 8, y + 13), (x + 4, y + 8)], g)
    r.rect(x + 3, y, 16, 1, hi)
    r.rect(x + 5, y + 2, 2, 6, hi)
    r.poly([(x + 15, y + 1), (x + 19, y + 1), (x + 18, y + 8), (x + 14, y + 13), (x + 13, y + 13)], lo)
    r.rect(x + 10, y + 13, 3, 5, lo)
    r.rect(x + 7, y + 18, 9, 2, g)
    r.rect(x + 7, y + 18, 9, 1, hi)
    r.box(x + 5, y + 20, 13, 6, p["wood_lo"])
    r.rect(x + 8, y + 22, 7, 2, g)


def law_book(r, x, y, p):
    """24 x 28, standing, with a pair of scales on the cover."""
    c = p["teal"]
    r.rect(x + 3, y + 1, 21, 27, p["paper"])
    for j in range(y + 3, y + 27, 2):
        r.rect(x + 22, j, 2, 1, tone(p["paper"], -0.2))
    r.rounded(x, y, 23, 28, 2, c)
    r.rect(x, y + 1, 4, 26, p["teal_lo"])
    r.rect(x + 1, y + 1, 1, 26, tone(p["teal_lo"], 0.2))
    r.rect(x + 4, y, 18, 1, p["teal_hi"])
    r.frame(x + 6, y + 3, 15, 22, tone(c, 0.2))
    shape(r, x + 7, y + 7, ["......#......", ".###########.", ".#....#....#.", "###...#...###", "#.#...#...#.#", "###...#...###",
                            "......#......", "......#......", "......#......", "......#......", "....#####...."], p["emblem"])


def radio(r, x, y, p):
    """30 x 28 receiver with an antenna."""
    r.box(x, y + 18, 30, 10, p["metal_lo"])
    r.rect(x, y + 18, 30, 1, p["metal"])
    r.rect(x + 3, y + 21, 13, 4, p["bezel"])
    for i, tall in enumerate((1, 2, 3, 2, 1, 3)):
        r.rect(x + 4 + i * 2, y + 25 - tall, 1, tall, p["t_feat"], shine=1)
    r.ellipse(x + 22.5, y + 23, 2.6, 2.6, p["metal"])
    r.rect(x + 22, y + 21, 1, 2, p["accent"])
    r.rect(x + 27, y + 21, 1, 1, p["t_feat"], shine=1)
    r.rect(x + 14, y + 6, 2, 12, p["metal"])
    r.rect(x + 12, y + 15, 6, 3, tone(p["metal_lo"], 0.15))
    r.ellipse(x + 15, y + 5, 2.7, 2.7, p["accent"], shine=1)


def block(r, x, y, p, letter, colour):
    """22 x 22 toy block."""
    r.box(x, y, 22, 22, p["paper"])
    r.rect(x + 2, y + 2, 18, 18, colour)
    r.rect(x + 2, y + 2, 18, 1, tone(colour, -0.25))
    r.rect(x + 2, y + 19, 18, 1, tone(colour, 0.2))
    letters = {"A": ["...####...", "..######..", ".###..###.", ".##....##.", ".##....##.", ".########.", ".########.", ".##....##.",
                     ".##....##.", ".##....##.", ".##....##."],
               "B": [".#######..", ".########.", ".##....##.", ".##....##.", ".#######..", ".#######..", ".##....##.", ".##....##.",
                     ".##....##.", ".########.", ".#######.."]}
    shape(r, x + 6, y + 6, letters[letter], p["paper"])


def medal(r, x, y, p, ribbon=12):
    """14 wide, ribbon + 14 tall."""
    r.rect(x + 6, y - 1, 2, 2, p["metal"])
    for i in range(ribbon):
        r.rect(x + 2 + i // 5, y + i, 4, 1, p["red"])
        r.rect(x + 8 - i // 5, y + i, 4, 1, p["red_lo"])
    r.ellipse(x + 7, y + ribbon + 6, 7, 7, p["gold_lo"])
    r.ellipse(x + 6.5, y + ribbon + 5.5, 6, 6, p["gold"])
    r.ellipse(x + 6.5, y + ribbon + 5.5, 4.4, 4.4, tone(p["gold"], -0.12))
    shape(r, x + 4, y + ribbon + 3, ["..#..", ".###.", "#####", ".###.", ".#.#."], tone(p["gold"], 0.6))


def wave_picture(r, x, y, p):
    """46 x 32: a framed wave."""
    r.shadow([(x + 3, y + 3), (x + 49, y + 3), (x + 49, y + 36), (x + 3, y + 36)], 0.35)
    r.box(x, y, 46, 32, p["wood"], edge=2)
    r.rect(x + 3, y + 3, 40, 26, p["paper"])
    r.sprite(x + 6, y + 6, double(S.WAVE), colours(p, S.WAVE_KEY))


def picture_light(r, x, y, p):
    """A small brass lamp above a picture. Returns the place of the bulb."""
    r.rect(x + 15, y + 2, 2, 4, p["gold_lo"])
    r.rounded(x, y, 32, 3, 1, p["gold"])
    r.rect(x + 1, y, 30, 1, tone(p["gold"], 0.35))
    return x + 16, y + 2


def project_frame(r, x, y, p, icon):
    """36 x 36: the icon of a project in a picture frame."""
    r.shadow([(x + 3, y + 3), (x + 39, y + 3), (x + 39, y + 40), (x + 3, y + 40)], 0.35)
    r.box(x, y, 36, 36, p["wood"], edge=2)
    r.rect(x + 2, y + 2, 32, 32, p["tile"])
    for (i, j), colour in icons.project(icon, icon, p).px.items():
        r.rect(x + 2 + 2 * i, y + 2 + 2 * j, 2, 2, colour)


# --------------------------------------------------------------------------- on the floor
def eco_bin(r, x, y, p):
    """54 x 48 bin that sorts metal, wet and dry waste."""
    r.rounded(x + 19, y, 16, 5, 2, p["stand"])
    r.rounded(x - 1, y + 4, 56, 7, 2, p["stand"])
    r.rect(x + 1, y + 4, 52, 1, tone(p["stand"], 0.3))
    r.box(x + 1, y + 11, 52, 35, p["metal_lo"])
    r.rect(x + 3, y + 13, 48, 31, p["metal"])
    signs = ([".######.", "########", "##....##", "##....##", "##....##", "##....##", "########", ".######."],
             ["...##...", "...##...", "..####..", ".######.", "########", "########", ".######.", "..####.."],
             ["#####...", "#...##..", "#...###.", "#.....#.", "#.###.#.", "#.....#.", "#.###.#.", "#######."])
    for i, name in enumerate(("bin1", "bin2", "bin3")):
        bx, c = x + 4 + i * 16, p[name]
        r.box(bx, y + 14, 14, 29, c)
        r.rounded(bx + 2, y + 17, 10, 5, 1, p["bezel"])
        r.rect(bx + 2, y + 22, 10, 1, tone(c, 0.35))
        shape(r, bx + 3, y + 28, signs[i], p["paper"])
    r.rect(x + 3, y + 46, 7, 2, tone(p["bezel"], -0.3))
    r.rect(x + 44, y + 46, 7, 2, tone(p["bezel"], -0.3))


def plant(r, x, y, p):
    """A tall plant in a pot; x = its middle, y = the floor."""
    leaf, lo, hi = p["leaf"], p["leaf_lo"], p["leaf_hi"]

    def blade(angle, long, wide, colour):
        dx, dy = math.sin(angle), -math.cos(angle)
        left, right = [], []
        for i in range(11):
            t = i / 10
            bend = 0.35 * math.sin(angle) * t * t * long
            cx, cy = x + dx * long * t + bend * 0.5, y - 15 + dy * long * t + abs(bend) * 0.9
            half = wide * math.sin(math.pi * min(t * 0.93 + 0.05, 1)) ** 0.8
            left.append((cx - dy * -half, cy + dx * -half))
            right.append((cx - dy * half, cy + dx * half))
        r.poly(left + right[::-1], colour)
        r.poly(left + [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(left, right)][::-1], tone(colour, 0.16))

    for angle, long, wide, colour in ((-1.15, 25, 3.4, lo), (1.2, 26, 3.4, lo), (-0.75, 34, 3.8, lo), (0.8, 33, 3.8, lo), (0.12, 45, 3.6, lo),
                                      (-0.42, 40, 4, leaf), (0.46, 41, 4, leaf), (-0.12, 34, 3.6, hi), (0.95, 22, 3, leaf), (-0.98, 21, 3, leaf)):
        blade(angle, long, wide, colour)
    r.poly([(x - 10, y - 16), (x + 11, y - 16), (x + 8, y), (x - 7, y)], p["pot"])
    r.poly([(x + 4, y - 16), (x + 11, y - 16), (x + 8, y), (x + 3, y)], p["pot_lo"])
    r.box(x - 11, y - 18, 23, 5, tone(p["pot"], 0.08))


def cushion(r, x, y, w, p):
    """A flat bed for the leopard."""
    c = p["rug1"]
    r.ellipse(x + w / 2, y + 7, w / 2 - 1, 7, tone(p["floor"], -0.55))
    r.ellipse(x + w / 2, y + 5, w / 2, 7, tone(c, -0.35))
    r.ellipse(x + w / 2, y + 3, w / 2, 7, tone(c, 0.05))
    r.ellipse(x + w / 2, y + 2, w / 2 - 4, 5.2, p["rug3"])
    r.ellipse(x + w / 2, y + 2, w / 2 - 5, 4.6, tone(c, -0.15))


def leopard(r, x, y, p, asleep):
    """98 x 28"""
    key, h = colours(p, S.LEOPARD_KEY), 28
    art = double(S.LEOPARD_ASLEEP if asleep else S.LEOPARD_AWAKE)
    r.sprite(x, y, art, key)
    fur = {p["fur"], p["fur_lo"], p["spot"], p["belly"]}
    for i in range(98):         # light on the back, shade below
        lit = 0
        for j in range(h):
            k = (y + j) * r.w + x + i
            if art[j][i] == ".":
                lit = 0
                continue
            colour = r.px[k]
            if colour in fur:
                r.px[k] = tone(colour, 0.22 if lit == 0 else 0.1 if lit == 1 else -0.16 if j > 21 else -0.07 if j > 16 else 0)
            lit += 1
