"""The pixel room at the top of the profile. Every object stands for something real.

window: a place in Sri Lanka    sign: the name          big screen: real commit messages
small screen: dengue forecast   trophy: Dean's List     book with scales: ClausePath
antenna: Signal Lab             wave picture: OCEANWAVE A and B blocks: letter recognition
medals: one for each exam       bin: Eco Bin            leopard: Ceylon Trails
frame: a free place on the wall for the next project

Everything that stands still is painted on one Raster and gets real light. Everything that moves lies on top.
"""
import math
from functools import lru_cache

from . import letters, things, window
from .art import Art, outline
from .canvas import Canvas
from .colour import mix, rgb, tone
from .raster import Raster

U = 2  # one art pixel is 2 x 2 screen pixels
M = 3  # empty margin around every picture, in screen pixels


def medal(c, x, y, p, ribbon=5):
    """A small medal for a certificate without an official badge: 7 wide, ribbon + 8 tall."""
    c.dot(x + 3, y, p["metal"])
    for i in range(1, ribbon):
        c.rect(x + 1, y + i, 2, 1, p["red"])
        c.rect(x + 4, y + i, 2, 1, p["red_lo"])
    c.rect(x + 2, y + ribbon, 3, 1, p["red"])
    y += ribbon + 1
    for j, (a, w) in enumerate([(2, 3), (1, 5), (0, 7), (0, 7), (0, 7), (1, 5), (2, 3)]):
        c.rect(x + a, y + j, w, 1, p["gold"])
    for a, b in [(6, 3), (6, 4), (5, 5), (4, 6), (3, 6), (4, 5)]:
        c.dot(x + a, y + b, p["gold_lo"])
    c.rect(x + 2, y + 2, 2, 2, p["sign"])


# --------------------------------------------------------------------------- dengue map
# The 26 health areas on the same 5 x 9 grid as the live dashboard, north to south.
AREAS = {
    "Jaffna": (2, 1), "Kilinochchi": (2, 2), "Mullaitivu": (3, 2), "Mannar": (1, 3), "Vavuniya": (2, 3),
    "Trincomalee": (4, 3), "Puttalam": (1, 4), "Anuradhapura": (2, 4), "Polonnaruwa": (3, 4), "Batticaloa": (5, 4),
    "Kurunegala": (2, 5), "Matale": (3, 5), "Kalmune": (5, 5), "Gampaha": (1, 6), "Kegalle": (2, 6), "Kandy": (3, 6),
    "Badulla": (4, 6), "Ampara": (5, 6), "Colombo": (1, 7), "Ratnapura": (2, 7), "NuwaraEliya": (3, 7),
    "Monaragala": (4, 7), "Kalutara": (1, 8), "Hambanthota": (4, 8), "Galle": (2, 9), "Matara": (3, 9),
}


def whole(cases):
    """Rounded like the live dashboard: 10.5 becomes 11. (Python's own rounding would give 10.)"""
    return math.floor(cases + 0.5)


def level(cases):
    """The same four colour steps as the live dashboard: under 20, 100, 300, and above."""
    cases = whole(cases)
    return 0 if cases < 20 else 1 if cases < 100 else 2 if cases < 300 else 3


# --------------------------------------------------------------------------- motion
CSS = (
    ".a{animation:tw 4s steps(3) infinite}.b{animation:tw 5s steps(3) -2s infinite}@keyframes tw{50%{opacity:.25}}"
    ".cl{animation:dr 60s steps(24) infinite alternate}@keyframes dr{to{transform:translateX(48px)}}"
    ".cu{animation:bl 1.1s steps(1) infinite}@keyframes bl{50%{opacity:0}}"
    ".hot{opacity:0;animation:ho 2.6s steps(6) infinite alternate}@keyframes ho{40%{opacity:0}to{opacity:.8}}"
    ".s1{animation:st 3.2s steps(8) infinite}.s2{animation:st 3.2s steps(8) -1.6s infinite}"
    "@keyframes st{0%{opacity:0;transform:none}30%{opacity:.75}to{opacity:0;transform:translateY(-14px)}}"
    ".w1{animation:wv 2.1s steps(1) infinite}.w2{animation:wv 2.1s steps(1) -1.4s infinite}"
    "@keyframes wv{0%{opacity:0}34%{opacity:1}90%{opacity:0}}"
    ".z1,.z2,.z3{animation:zz 4.5s steps(1) infinite}.z2{animation-delay:-3s}.z3{animation-delay:-1.5s}"
    "@keyframes zz{0%{opacity:0}20%{opacity:1}75%{opacity:0}}"
    ".br{animation:br 3.6s steps(1) infinite}@keyframes br{0%{opacity:0}45%{opacity:1}}"
)
TRAIN = ".tr{animation:tr 22s steps(132) infinite}@keyframes tr{0%{transform:translateX(-136px)}75%,to{transform:translateX(128px)}}"
COMMIT_COLOURS = dict(feat="t_feat", fix="t_fix", test="t_test", refactor="t_test", ci="t_test", docs="t_docs", build="t_build", chore="t_build")

TEXT, TEXT_PAD = 9.9, 7      # letter size on the big screen and the empty space beside it


def fits(commit, wide):
    """Is this commit message short enough for the big screen?"""
    room = ((WIDE if wide else TALL)["terminal"][2] - 6) * U - 2 * TEXT_PAD
    return letters.width(commit, "mono", TEXT) <= room


def terminal(a, p, shown, x, y, w):
    """Commit messages scroll up, one line every two seconds, above a prompt with a blinking cursor."""
    size, lead, lines, pad = TEXT, 12.5, 6, TEXT_PAD
    top = y + 5
    a.css.append(f".sc{{animation:sc {len(shown) * 2}s steps({len(shown)}) infinite}}"
                 f"@keyframes sc{{to{{transform:translateY({-len(shown) * lead:g}px)}}}}")
    a.add(f'<clipPath id="t"><rect x="{x}" y="{top - 2}" width="{w}" height="{lines * lead:g}"/></clipPath>'
          '<g clip-path="url(#t)"><g class="sc">')
    for i, message in enumerate((shown * 3)[: len(shown) + lines + 1]):
        kind = message.split(":")[0].split("(")[0].rstrip("!")
        head, rest = message.split(":", 1)
        base = top + 7 + i * lead
        a.text(x + pad, base, head + ":", p[COMMIT_COLOURS.get(kind, "t_docs")], "mono", size)
        a.text(x + pad + letters.width(head + ": ", "mono", size), base, rest.strip(), p["t_ink"], "mono", size)
    a.add("</g></g>")
    base = top + lines * lead + 9
    a.text(x + pad, base, "$ git log --oneline", p["t_feat"], "mono", size)
    cursor = x + pad + letters.width("$ git log --oneline ", "mono", size)
    a.add(f'<rect class="cu" x="{cursor:.1f}" y="{base - 8:g}" width="6" height="10" fill="{p["t_feat"]}"/>')


def cut_corners(a, w, h):
    """Give the whole picture the same corners as the cards."""
    a.parts = [f'<clipPath id="c"><path d="{outline(M, M, w, h, 4, a.p["corners"])}"/></clipPath><g clip-path="url(#c)">', *a.parts, "</g>"]


# --------------------------------------------------------------------------- light
def around(x, y, w, h, reach, power=2.0):
    """Light that spreads from a lit rectangle, such as a screen."""
    def strength(px, py):
        far = math.hypot(max(x - px, 0, px - x - w), max(y - py, 0, py - y - h))
        return max(0, 1 - far / reach) ** power
    return (int(x - reach), int(y - reach), int(x + w + reach), int(y + h + reach)), strength


def cone(x, y, reach, open_=0.95):
    """Light that falls down from a lamp."""
    def strength(px, py):
        down, side = py - y, abs(px - x)
        near = max(0, 1 - math.hypot(px - x, down) / 16) ** 2 * 0.8
        if down <= 0:
            return near
        edge = min(max((open_ + 0.16 - side / (down + 3)) / 0.32, 0), 1)
        return max(near, edge * max(0, 1 - math.hypot(side * 0.8, down) / reach) ** 0.8)
    return (int(x - reach), int(y - 17), int(x + reach), int(y + reach)), strength


def shade(colour, strong):
    """A light in the hue of a colour."""
    r, g, b = (v / 255 for v in rgb(colour))
    top = max(r, g, b)
    return r / top * strong, g / top * strong, b / top * strong


# --------------------------------------------------------------------------- the scene
WINDOW = (24, 14)       # the upper left corner of the window
WIDE = dict(size=(420, 168), floor=132, sign=(217, 7, 26), terminal=(131, 42, 124, 56), dengue=(261, 38, 45, 60), desk=(112, 104, 202),
            shelf=(322, 68, 96, (6, 86)), trophy=(327, 42), book=(354, 40), radio=(383, 40), picture=(350, 7),
            blocks=[("A", "block1", 322, 82), ("B", "block2", 345, 82)], low_shelf=(318, 104, 54, (6, 45)),
            medals=[(374, 76), (388, 76), (402, 76), (402, 102), (388, 102), (374, 102)],
            bin=(14, 104), leopard=(318, 126), rug=(212, 153, 92, 12), z=((32, -7), (43, -12), (56, -17)))
TALL = dict(size=(162, 234), floor=197, sign=(81, 8, 26), terminal=(3, 108, 112, 56), dengue=(117, 104, 43, 60), desk=(-4, 170, 170),
            shelf=(3, 68, 156, (4, 153)), trophy=(8, 42), book=(36, 40), radio=(68, 40), picture=(106, 40),
            blocks=[("A", "block1", 9, 82), ("B", "block2", 32, 82)], low_shelf=(5, 104, 53, None),
            medals=[(140, 74), (122, 74), (104, 74), (86, 74), (68, 74)], bin=(4, 180), leopard=(62, 198), rug=None,
            z=((32, -7), (43, -12), (56, -17)))


@lru_cache(maxsize=32)
def still(colours, wide, steps, medals, framed, night, phone):
    """Paint everything that stands still, once, and return it as a picture. wide = the width of the sign;
    steps = the colour step of every health area on the small screen."""
    p, steps, L = dict(colours), dict(steps), TALL if phone else WIDE
    (W, H), floor = L["size"], L["floor"]
    r = Raster(W, H, p["wall"])
    things.wall(r, p, floor)
    things.boards(r, p, floor)
    lights, (wx, wy) = [], WINDOW

    # ---- the wall
    if not phone:
        window.frame(r, wx, wy, p)
        window.sky(r, wx + 6, wy + 6, p, night)
        for i in (40, 41, 42, 43):                      # the wooden bars stand in front of the sky
            r.rect(wx + i, wy + 6, 1, 56, tone(p["wood"], (0.2, 0, 0, -0.25)[i - 40]))
        for j in (25, 26, 27):
            r.rect(wx + 6, wy + j, 72, 1, tone(p["wood"], (0.2, 0, -0.25)[j - 25]))
        window.curtains(r, wx, wy, p)
    if framed and not phone:
        things.project_frame(r, 310, 3, p, framed)
    x, y = L["picture"]
    things.wave_picture(r, x, y - (4 if phone else 0), p)
    if not phone:
        bulb = things.picture_light(r, x + 7, 1, p)
        if night:
            box, f = cone(*bulb, 84, 0.85)
            lights.append((box, (0.62, 0.47, 0.27), f))
    x, y, w, brackets = L["shelf"]
    things.shelf(r, x, y, w, p, brackets)
    if night:                                           # a strip of light under the shelf
        r.rect(x + 12, y + 4, w - 24, 1, p["orb"], shine=1)
        box, f = around(x + 12, y + 5, w - 24, 1, 46, 1.5)
        lights.append((box, (0.5, 0.38, 0.22), f))
    things.trophy(r, *L["trophy"], p)
    things.law_book(r, *L["book"], p)
    things.radio(r, *L["radio"], p)
    x, y, w, brackets = L["low_shelf"]
    things.shelf(r, x, y, w, p, brackets)
    if night and not phone:
        r.rect(x + 10, y + 4, w - 20, 1, p["orb"], shine=1)
        box, f = around(x + 4, y + 5, w + 24, 1, 58, 1.3)
        lights.append((box, (0.42, 0.31, 0.17), f))
    for letter, colour, x, y in L["blocks"]:
        things.block(r, x, y, p, letter, p[colour])
    for i, (x, y) in enumerate(L["medals"][:medals]):
        things.medal(r, x, y, p, 12 if i < 3 or phone else 6)

    # the sign: a box with light inside
    sx, sy, sh = L["sign"]
    left = sx - wide // 2
    for hook in (left + 12, left + wide - 14):
        r.rect(hook, 0, 1, sy, p["metal"])
    r.shadow([(left + 3, sy + 3), (left + wide + 3, sy + 3), (left + wide + 3, sy + sh + 4), (left + 3, sy + sh + 4)], 0.35)
    r.rounded(left, sy, wide, sh, 2, p["wood_lo"])
    r.rounded(left + 1, sy + 1, wide - 2, sh - 2, 1, p["sign_edge"])
    r.rect(left + 3, sy + 3, wide - 6, sh - 6, p["sign"], shine=1)
    if night:
        box, f = around(left, sy, wide, sh, 62, 1.6)
        lights.append((box, (0.8, 0.56, 0.28), f))

    # ---- the desk
    dx, dy, dl = L["desk"]
    if L["rug"]:
        things.rug(r, *L["rug"], p)
    if not phone:                                       # moonlight or sunlight from the window
        for shape in ([(52, 133), (84, 133), (93, 148), (58, 148)], [(88, 133), (120, 133), (134, 148), (97, 148)],
                      [(59, 150), (94, 150), (106, 168), (65, 168)], [(98, 150), (136, 150), (152, 168), (110, 168)]):
            r.brighten(shape, p["orb"] if not night else p["t_test"], 0.24 if not night else 0.15)
    if not phone:
        things.tower(r, 126, floor + 17 - 38, p)
    things.desk(r, dx, dy, dl, p, floor, drawers=not phone)
    qx, qy, qw, qh = L["dengue"]
    tx, ty, tw, th = L["terminal"]
    things.screen(r, tx, ty, tw, th, p, 20)
    things.screen(r, qx, qy, qw, qh, p, 12)
    for area, (col, row) in AREAS.items():
        r.rect(qx + 5 + (col - 1) * 7, qy + 5 + (row - 1) * 5 + 2, 6, 4, p[f"r{steps[area]}"], shine=1)
    if not phone:
        things.keyboard(r, 166, dy - 4, p)
        things.mug(r, 246, dy - 11, p)
        bulb = things.lamp(r, 122, dy, p, night)
        if night:
            box, f = cone(*bulb, 62)
            lights.append((box, (0.95, 0.66, 0.3), f))
        things.plant(r, 92, floor + 18, p)
        things.chair(r, 190, 98, p)
    things.eco_bin(r, *L["bin"], p)
    lx, ly = L["leopard"]
    things.cushion(r, lx - 6, ly + 17, 108, p)
    things.leopard(r, lx, ly, p, night)

    # ---- light
    screen_light = shade(mix(p["rug2"], p["t_test"], 0.4), 0.42 if night else 0.05)
    for box in ((tx, ty, tw, th), (qx, qy, qw, qh)):
        where, f = around(*box, 40, 1.8)
        lights.append((where, screen_light, f))
    if night and phone:                                 # a small light above the leopard
        box, f = around(lx + 10, floor - 12, 70, 1, 44, 1.2)
        lights.append((box, (0.4, 0.3, 0.17), f))
    ambient = (0.64, 0.7, 0.78) if night else (0.98, 0.98, 0.97)
    r.lit(ambient, lights)
    return r.href()


def build(p, name, commits, forecast, medals, framed, view, night, phone=False):
    """medals = how many exam certificates; framed = the icon of a project for the free place on the wall, or None;
    view = what the window shows (the phone picture has no window)."""
    L = TALL if phone else WIDE
    (W, H), size = L["size"], 54            # one pixel of these letters is as big as one pixel of the room
    a = Art(W * U + 2 * M, H * U + 2 * M, p)
    a.css.append(CSS)
    new = lambda: Canvas(W, H)

    def put(canvas, cls=None, style=None):
        a.pixels(canvas, M, M, U, cls, style)

    steps = {area: level(forecast[area]) for area in AREAS}
    wide = round(letters.width(name, "pixel", size) / U) + 20
    picture = still(tuple(p.items()), wide, tuple(steps.items()), medals, framed, night, phone)
    a.add(f'<image x="{M}" y="{M}" width="{W * U}" height="{H * U}" preserveAspectRatio="none" '
          f'image-rendering="optimizeSpeed" style="image-rendering:pixelated" href="{picture}"/>')
    (sx, sy, sh), (tx, ty, tw, _), (qx, qy, *_), (_, dy, _), (lx, ly) = (L[k] for k in ("sign", "terminal", "dengue", "desk", "leopard"))

    # ---- the view from the window
    if not phone:
        gx, gy = WINDOW[0] + 6, WINDOW[1] + 6           # the glass
        _, behind, mover, motion, front, water = window.VIEWS[view]
        clip = "".join(f"M{M + (gx + px) * U} {M + (gy + py) * U}h{pw * U}v{ph * U}h{-pw * U}z" for px, py, pw, ph in window.PANES)
        a.add(f'<clipPath id="g"><path d="{clip}"/></clipPath><g clip-path="url(#g)">')

        def glass(draw, cls=None):
            small, c = Canvas(*window.GLASS), new()
            draw(small, p, night)
            for (i, j), colour in small.px.items():
                c.dot(gx + i, gy + j, colour)
            put(c, cls)
        if night:
            for cls, dots in (("a", [(4, 4), (13, 9), (27, 3), (40, 12), (33, 18), (66, 22), (8, 26)]), ("b", [(22, 14), (45, 4), (9, 17), (30, 8), (68, 6), (48, 24), (3, 13)])):
                c = new()
                for x, y in dots:
                    c.dot(gx + x, gy + y, p["star"])
                put(c, cls)
        c = new()
        for x, y, w in ((22, 12, 15), (44, 22, 18), (-14, 20, 13)):
            c.rect(gx + x, gy + y, w, 3, p["cloud"])
            c.rect(gx + x + 3, gy + y - 2, w - 8, 2, p["cloud"])
            c.rect(gx + x + 4, gy + y - 2, w - 11, 1, tone(p["cloud"], 0.2))
            c.rect(gx + x + 1, gy + y + 2, w - 2, 1, tone(p["cloud"], -0.12))
        put(c, "cl")
        if behind:
            glass(behind)
        if mover:
            if motion == "tr":
                a.css.append(TRAIN)
            glass(mover, motion)
        if front:
            glass(front)
        if water:
            c = new()
            for x, y, w in water:
                c.rect(gx + x, gy + y, w, 1, p["glint"])
            put(c, "a")
        a.add("</g>")

    # ---- what moves in the room
    c = new()                                           # the hottest areas of the dengue map flash
    for area, (col, row) in AREAS.items():
        if steps[area] == 3:
            c.rect(qx + 5 + (col - 1) * 7, qy + 7 + (row - 1) * 5, 6, 4, p["flash"])
    put(c, "hot")
    a.text(M + sx * U, M + (sy + sh / 2) * U + size * 0.243, name, p["sign_ink"], "pixel", size, "middle")
    terminal(a, p, [c for c in commits if fits(c, wide=not phone)], M + (tx + 3) * U, M + (ty + 3) * U, (tw - 6) * U)
    if not phone:
        for cls, dots in (("s1", [(250, -14), (251, -15), (251, -16), (250, -17), (249, -18)]), ("s2", [(253, -13), (252, -14), (252, -15), (253, -16), (254, -17)])):
            c = new()
            for x, y in dots:
                c.dot(x, dy + y, p["steam"])
            put(c, cls)
    rx, ry = L["radio"]
    for ring, (far, rows) in enumerate(((6, (3, 4, 5, 6, 7)), (10, (1, 2, 3, 4, 5, 6, 7, 8, 9))), 1):
        c = new()
        for side in (-1, 1):
            for j in rows:
                c.dot(rx + 15 + side * (far - (j in (rows[0], rows[-1]))) - (side < 0), ry + j, p["accent"])
        put(c, f"w{ring}")
    c = new()
    c.rect(L["bin"][0] + 26, L["bin"][1] + 2, 2, 1, p["led"])
    put(c, "cu")
    c = new()                                           # breathing: one more row of fur along the back
    fur = mix(tone(p["fur"], 0.2), tone(p["fur"], -0.4), 0.45 if night else 0)
    c.rect(lx + 64, ly - 1, 6, 1, fur)
    c.rect(lx + 42, ly + 1, 18, 1, fur)
    put(c, "br")
    if night:
        for i, (zx, zy) in enumerate(L["z"], 1):
            c, k = new(), 3 + i
            for x in range(k):
                c.dot(lx + zx + x, ly + zy, p["ink"])
                c.dot(lx + zx + x, ly + zy + k - 1, p["ink"])
                c.dot(lx + zx + k - 1 - x, ly + zy + x, p["ink"])
            put(c, f"z{i}")
    cut_corners(a, W * U, H * U)
    return a
