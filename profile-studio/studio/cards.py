"""The cards under the room. Each function draws one card and returns an Art.

p     = the colours and the look (from palette.moods)
phone = True draws the narrow layout

A full-width card is drawn from the top down. finish() then puts a frame of exactly the
right height behind the words, so longer or shorter text never leaves a hole.
"""
from . import icons, letters, logos
from .art import Art, load, photo_size, title_width
from .canvas import Canvas
from .colour import mix
from .room import AREAS, M, level, medal, whole

WIDE, PHONE = 846, 330      # full-width pictures, in screen pixels
PULSE = ".on{animation:on 2s ease-in-out infinite}@keyframes on{50%{opacity:.35}}"


def start(p, phone):
    """An empty full-width card. Returns (art, left edge, top edge, inner width)."""
    w, side, top = (PHONE, 16, 18) if phone else (WIDE, 28, 28)
    return Art(w, 0, p), M + side, M + top, w - 2 * (M + side)


def finish(a, bottom, phone):
    """`bottom` is where the last words end."""
    a.h = round(bottom + (18 if phone else 28) + M)
    words = a.parts
    a.parts = []
    a.panel(M, M, a.w - 2 * M, a.h - 2 * M, a.p["card"], a.p["line"])
    a.parts += words
    return a


def lamp(a, x, y, colour):
    """A small light that pulses slowly: something is on right now. y = the middle."""
    if PULSE not in a.css:
        a.css.append(PULSE)
    if a.p["corners"] == "round":
        a.add(f'<circle class="on" cx="{x + 4:g}" cy="{y:g}" r="4" fill="{colour}"/>')
    else:
        a.add(f'<path class="on" shape-rendering="crispEdges" fill="{colour}" d="M{x + 2:g} {y - 4:g}h4v2h2v4h-2v2h-4v-2h-2v-4h2z"/>')


def chips(a, tools, x, y, width, phone=False):
    """Tools as labels with their logo, on as many lines as needed. Returns the lower edge."""
    p, left = a.p, x
    size, tall, gap, pad, logo = (12.5, 28, 6, 8, 15) if phone else (14, 34, 7, 10, 18)
    for tool in tools:
        words = letters.width(tool, "body", size)
        has = logos.key(tool) in logos.SHAPES or logos.key(tool) in logos.PLAIN
        wide = round(words + 2 * pad + (logo + 7 if has else 0))
        if x + wide > left + width:
            x, y = left, y + tall + gap
        a.panel(x, y, wide, tall, p["chip"], step=2)
        if has:
            a.logo(tool, x + pad, y + (tall - logo) / 2, logo, p["chip"])
        a.text(x + wide - pad - words, y + tall / 2 + size * 0.34, tool, p["ink"], "body", size)
        x += wide + gap
    return y + tall


# --------------------------------------------------------------------------- about
def about(p, me, phone=False):
    """Who I am, next to my real photo. Without a photo the words use the whole card."""
    a, x, top, w = start(p, phone)
    side, gap = (0, 0) if not me.get("photo") else (100, 14) if phone else (222, 30)
    beside = w - side - gap                         # room for words next to the photo
    if phone:
        y = a.para(x, top + 16, me["name"], p["ink"], beside, "bold", 20, 24)
        y = a.para(x, y + 1, me["role"], p["accent"], beside, "bold", 13.5, 18)
        y, size, lead, room = top + side + 18 if side else y - 4, 13, 18, w
    else:
        a.text(x, top + 23, me["name"], p["ink"], "bold", 32)
        a.text(x, top + 53, me["role"], p["accent"], "bold", 18)
        y, size, lead, room = top + 70, 14, 20, beside
    if me.get("status"):                            # for example: open to internships
        words = letters.width(me["status"], "bold", size)
        a.panel(x, y, round(words + 40), 28, p["card"], mix(p["good"], p["card"], 0.55), step=2)
        lamp(a, x + 12, y + 14, p["good"])
        a.text(x + 27, y + 14 + size * 0.34, me["status"], p["good"], "bold", size)
        y += 28 + (26 if phone else 28)
    else:
        y += 14
    y = a.para(x, y, me["about"], p["ink"], room, "body", *((14, 20) if phone else (15.5, 23))) + (8 if phone else 9)
    for fact in me["facts"]:
        now = fact["icon"] == "bolt"                # what I am working on stands out
        a.icon(fact["icon"], x - 2, round(y - size * 0.36 - 12), p["good" if now else "accent"])
        y = a.para(x + 32, y, fact["text"], p["ink" if now else "soft"], room - 32, "body", size, lead) + 7
    bottom = max(y - lead - 7 + 4, top + side)
    if not side:
        return finish(a, bottom, phone)
    left = x + w - side
    up = top if phone else round((top + bottom - side) / 2)     # in the middle of the card
    a.panel(left, up, side, side, p["paper"], p["line"])
    a.photo(me["photo"], left + 6, up + 6, side - 12, side - 12, 4)
    return finish(a, bottom, phone)


# --------------------------------------------------------------------------- results
def results(p, items, phone=False):
    a, x, top, w = start(p, phone)
    cols, gap = (2, 14) if phone else (len(items), 22)
    each = (w - gap * (cols - 1)) / cols
    unit, size, lead = (3, 12, 16) if phone else (4, 13.5, 19)
    y = bottom = top
    for i, r in enumerate(items):
        if i and i % cols == 0:
            y = bottom + 24
        cx = round(x + (i % cols) * (each + gap))
        a.title(cx, y, r["value"], p["ink"], unit)
        name = y + round(7.5 * unit) + (13 if phone else 15)
        a.title(cx, name, r["name"], p["accent"])
        end = a.para(cx, name + (33 if phone else 37), r["note"], p["soft"], each, "body", size, lead)
        bottom = max(bottom, end - lead)
    return finish(a, bottom, phone)


# --------------------------------------------------------------------------- featured project
CODES = {"Matale": "MTL", "Matara": "MTR", "Kalmune": "KMN", "Kalutara": "KLT"}     # the others use their first 3 letters
TILE_W, TILE_H, TILE_GAP = 55, 30, 3
MAP_W = 5 * TILE_W + 4 * TILE_GAP
MAP_H = 14 + 9 * TILE_H + 8 * TILE_GAP + 26


def is_file(picture):
    """ "map" and "robot" are drawn here; "pictures/app.png" is a real picture."""
    return "." in picture


def featured(p, f, dengue, phone=False):
    """The big card: words and an optional bar chart, next to the dengue map, a large icon or a real screenshot.
    An optional last row shows step by step how the project runs."""
    a, x, top, w = start(p, phone)
    is_map, real = f["picture"] == "map", is_file(f["picture"])
    side = 176 if phone else 240            # size of the large icon
    pic_w, pic_h = (MAP_W, MAP_H) if is_map else (side, side)
    if real:
        wide, tall = photo_size(load(f["picture"]))
        pic_w = w if phone else 330
        pic_h = round(min((pic_w - 12) * tall / wide, pic_w * 1.2)) + 12
    left = w if phone else w - pic_w - 36
    a.title(x, top, "Featured project", p["accent"])
    a.text(x, top + (43 if phone else 51), f["name"], p["ink"], "bold", 20 if phone else 26)
    y = a.para(x, top + (68 if phone else 81), f["text"], p["ink"], left, "body", *((14, 20) if phone else (15, 22)))
    if "errors" in f:
        y = bars(a, p, f, x, y + (6 if phone else 12), left, phone)
    else:
        y += 8
    size, lead = (12, 16) if phone else (13, 18)
    y = a.para(x, y, f["note"], p["soft"], left, "body", size, lead) - lead
    if not f.get("flow"):
        y = chips(a, f["tech"], x, y + 14, left, phone)
    first = 10 if is_map else 0             # the map starts with a line of text, the icon with its frame
    if phone:
        px, py, bottom = x + (w - pic_w) // 2, y + 24 + first, y + 24 + first + pic_h
    else:
        bottom = max(y, top + first + pic_h)
        px, py = x + w - pic_w, round(top + first + (bottom - top - first - pic_h) / 2)
    if is_map:
        tile_map(a, p, dengue, px, py)
    elif real:
        a.panel(px, py, pic_w, pic_h, p["paper"], p["line"])
        a.photo(f["picture"], px + 6, py + 6, pic_w - 12, pic_h - 12, 4)
    else:
        icon_tile(a, p, dict(icon=f["picture"], name=f["name"]), px, py, side, 10 if phone else 14, step=4)
    if f.get("flow"):
        bottom = flow(a, f, x, bottom + (24 if phone else 28), w, phone)
    return finish(a, bottom, phone)


def flow(a, f, x, y, w, phone):
    """How the project runs: one step after another, with a small packet that travels along. Returns the lower edge."""
    p, steps = a.p, f["flow"]
    a.add(f'<path shape-rendering="crispEdges" fill="{p["line"]}" d="M{x} {round(y)}h{w}v2h{-w}z"/>')
    y = round(y) + (30 if phone else 34)
    a.text(x, y, f["flow_title"], p["ink"], "bold", 12.5 if phone else 15)
    y += 16 if phone else 20
    side, each = (40, w) if phone else (56, w / len(steps))
    turn = 1.1                              # seconds for one stretch
    whole = turn * (len(steps) - 1) + 1.6
    share = 100 * turn / whole
    bottom = y
    for i, step in enumerate(steps):
        left = x if phone else round(x + each * i + (each - side) / 2)
        a.panel(left, y, side, side, p["tile"], p["line"], step=2 if phone else 4)
        pic = 24 if phone else 36
        a.icon(step["icon"], left + (side - pic) / 2, y + (side - pic) / 2, p["accent"], pic)
        if phone:
            a.text(x + 54, y + 16, step["name"], p["ink"], "bold", 13)
            end = a.para(x + 54, y + 33, step["note"], p["soft"], w - 54, "body", 12, 16) - 16
            reach = max(side, end - y + 4) + 22
            path, go, at = f"M{x + 18} {{}}h4v4h-4z", "Y", range(y + side + 4, round(y + reach) - 6, 6)
        else:
            mid = left + side / 2
            a.text(mid, y + side + 22, step["name"], p["ink"], "bold", 14, "middle")
            end = a.para(mid, y + side + 41, step["note"], p["soft"], each - 12, "body", 12.5, 17, "middle") - 17
            path, go, at = f"M{{}} {y + side // 2 - 2}h4v4h-4z", "X", range(left + side + 10, round(left + each) - 12, 10)
        bottom = max(bottom, end)
        if i < len(steps) - 1:
            dots, name = list(at), f"p{i}"
            a.add(f'<path shape-rendering="crispEdges" fill="{p["base"]}" d="{"".join(path.format(d) for d in dots)}"/>')
            a.css.append(f".{name}{{opacity:0;animation:{name} {whole:.1f}s steps({len(dots) - 1 or 1}) {i * turn:.1f}s infinite}}"
                         f"@keyframes {name}{{0%{{opacity:1;transform:none}}{share:.1f}%{{opacity:1;transform:translate{go}({dots[-1] - dots[0]}px)}}"
                         f"{share + 0.01:.2f}%,to{{opacity:0;transform:none}}}}")
            a.add(f'<path class="{name}" shape-rendering="crispEdges" fill="{p["accent"]}" d="{path.format(dots[0])}"/>')
        if phone:
            y = round(y + reach)
    return bottom


def bars(a, p, f, x, y, w, phone):
    """Bars made of blocks: my model, below the simple method when there is one. Returns the next baseline."""
    size, unit = 12 if phone else 13, f.get("unit", "")
    series = [("baseline", p["base"]), ("model", p["model"])] if "baseline" in f else [("model", p["model"])]
    a.text(x, y, f["chart_title"], p["ink"], "bold", 12.5 if phone else 14)
    y += 20
    key = x
    for name, colour in series:
        a.add(f'<rect x="{key:.1f}" y="{y - 10}" width="10" height="10" fill="{colour}"/>')
        key += 16 + a.text(key + 16, y, f[name], p["soft"], "body", size) + 18
    y += 18
    step, thick, label = (11, 11, 56) if phone else (16, 13, 74)        # step = one block, gap included
    group = len(series) * (thick + 2) + (11 if phone else 12)
    label = max(label, *(round(letters.width(e["label"], "bold", size)) + 10 for e in f["errors"]))
    ends = [(e[name] / f["block"], letters.width(f"{e[name]}{unit}", "bold", size)) for e in f["errors"] for name, _ in series]
    step = max(4, min([step, *(int((w - label - 6 - number) / blocks) for blocks, number in ends if blocks)]))      # narrower blocks when a long bar needs it
    for e in f["errors"]:
        a.text(x, y + len(series) * (thick + 2) / 2 + 4, e["label"], p["ink"], "bold", size)
        for row, (name, colour) in enumerate(series):
            value, top, mine = e[name], y + row * (thick + 2), name == "model"
            d, bx, rest = "", x + label, value / f["block"]
            while rest > 0.04:
                part = min(rest, 1)
                d += f"M{bx} {top}h{(step - 2) * part:.1f}v{thick}h{-(step - 2) * part:.1f}z"
                bx, rest = bx + step, rest - 1
            a.add(f'<path shape-rendering="crispEdges" fill="{colour}" d="{d}"/>')
            a.text(x + label + value / f["block"] * step + 6, top + thick - 1.5, f"{value}{unit}",
                   p["ink" if mine else "soft"], "bold" if mine else "body", size)
        y += group
    a.text(x, y + 4, f["chart_note"], p["soft"], "body", size)
    return y + (25 if phone else 28)


def tile_map(a, p, dengue, x, y):
    """Sri Lanka as tiles: one tile for each health area. y is the baseline of the title."""
    a.text(x, y, dengue["title"], p["ink"], "bold", 14)
    y += 14
    for area, (col, row) in AREAS.items():
        cases = whole(dengue["cases"][area])
        step = level(cases)
        tx, ty = x + (col - 1) * (TILE_W + TILE_GAP), y + (row - 1) * (TILE_H + TILE_GAP)
        a.add(f'<rect x="{tx}" y="{ty}" width="{TILE_W}" height="{TILE_H}" fill="{p[f"m{step}"]}"/>')
        free = TILE_W - 14 - a.text(tx + 6, ty + 19, CODES.get(area, area[:3].upper()), p[f"on_m{step}"], "mono", 9)
        shown = f"{cases}" if cases < 1000 else f"{cases / 1000:.1f}k" if cases < 9950 else f"{cases / 1000:.0f}k"
        size = 12.5 * min(1, free / letters.width(shown, "bold", 12.5))         # a wide number such as 4.4k gets a little smaller
        a.text(tx + TILE_W - 6, ty + 19.5, shown, p[f"on_m{step}"], "bold", size, "end")
    y += 9 * TILE_H + 8 * TILE_GAP + 14
    for i, words in enumerate(("under 20", "20+", "100+", "300+ cases")):
        a.add(f'<rect x="{x:.1f}" y="{y}" width="12" height="12" fill="{p[f"m{i}"]}"/>')
        x += 17 + a.text(x + 17, y + 10.5, words, p["soft"], "body", 12) + 14


# --------------------------------------------------------------------------- projects table
def heading(p, words, note, phone=False):
    """A title, for example above the projects table. It stands directly on the page. Only phones put it on a card:
    they always get the night colours, and these would be pale on a white page."""
    if phone:
        a, x, top, w = start(p, phone)
        a.title(x, top, words, p["accent"])
        return finish(a, a.para(x, top + 34, note, p["soft"], w, "body", 12.5, 17) - 17 if note else top + 15, phone)
    a = Art(WIDE, 46, p)
    a.title(M + 1, 21, words, p["accent"])
    if note:
        a.text(WIDE - M - 1, 34, note, p["soft"], "body", 13.5, "end")
    return a


def table_icon(p, item):
    a = Art(40, 40, p)
    icon_tile(a, p, item, 0, 0, 40, 2)
    return a


def icon_tile(a, p, item, x, y, side, unit, step=None):
    a.panel(x, y, side, side, p["tile"], step=step or unit)
    gap = (side - 16 * unit) // 2
    a.pixels(icons.project(item["icon"], item["name"], p), x + gap, y + gap, unit)


# --------------------------------------------------------------------------- extra sections
def points(p, s, phone=False):
    """Short points with small icons, in two columns on a computer."""
    a, x, top, w = start(p, phone)
    a.title(x, top, s["title"], p["accent"])
    cols, size, lead = (1, 13, 18) if phone else (2, 14.5, 21)
    each, y = (w - 32 * (cols - 1)) / cols, top + (42 if phone else 48)
    for i in range(0, len(s["points"]), cols):
        ends = []
        for col, point in enumerate(s["points"][i:i + cols]):
            left = round(x + col * (each + 32))
            a.icon(point["icon"], left - 2, round(y - size * 0.36 - 12), p["accent"])
            ends.append(a.para(left + 32, y, point["text"], p["ink"], each - 32, "body", size, lead))
        y = max(ends) + 9
    return finish(a, y - 9 - lead, phone)


def timeline(p, s, phone=False):
    """Dates on a line. The date "Now" stands out."""
    a, x, top, w = start(p, phone)
    a.title(x, top, s["title"], p["accent"])
    size, lead = (13, 18) if phone else (14.5, 21)
    line = x + round(max(letters.width(t["date"], "bold", size) for t in s["timeline"])) + 16
    y, dots = top + (42 if phone else 48), []
    for t in s["timeline"]:
        now = t["date"].lower() == "now"
        a.text(x, y, t["date"], p["good" if now else "accent"], "bold", size)
        dots.append((round(y - 9), p["good" if now else "accent"]))
        end = a.para(line + 26, y, t["text"], p["ink"], w - (line + 26 - x), "body", size, lead)
        y = end + 8
    path = f'<path fill="{p["line"]}" d="M{line + 3} {dots[0][0]}h2V{dots[-1][0]}h-2z"/>'
    path += "".join(f'<path fill="{colour}" d="M{line} {at}h8v8h-8z"/>' for at, colour in dots)
    a.add(f'<g shape-rendering="crispEdges">{path}</g>')
    return finish(a, y - 8 - lead, phone)


def quote(p, s, phone=False):
    """What somebody else wrote about me."""
    a, x, top, w = start(p, phone)
    a.title(x, top, s["title"], p["accent"])
    size, lead, side = (14.5, 21, 30) if phone else (17, 26, 46)
    y = top + (44 if phone else 52)
    a.text(x, y + (18 if phone else 26), "\u201c", p["accent"], "bold", 48 if phone else 72)
    y = a.para(x + side, y, s["quote"], p["ink"], w - side, "body", size, lead)
    y = a.para(x + side, y + 4, s["by"], p["soft"], w - side, "bold", 13 if phone else 14, 18)
    return finish(a, y - 18, phone)


def wide_picture(p, s, phone=False):
    """A real picture over the whole width, with a sentence below it."""
    a, x, top, w = start(p, phone)
    a.title(x, top, s["title"], p["accent"])
    wide, tall = photo_size(load(s["picture"]))
    y, h = top + (28 if phone else 34), round((w - 12) * tall / wide) + 12
    a.panel(x, y, w, h, p["paper"], p["line"])
    a.photo(s["picture"], x + 6, y + 6, w - 12, h - 12, 4)
    if not s.get("text"):
        return finish(a, y + h, phone)
    size, lead = (13, 18) if phone else (14.5, 21)
    return finish(a, a.para(x, y + h + lead + 4, s["text"], p["ink"], w, "body", size, lead) - lead, phone)


SECTIONS = {"points": points, "timeline": timeline, "quote": quote, "picture": wide_picture}       # drawn as one card


def drawn(section):
    """Which kind of card is this section? None if it is a title above lines of real text."""
    return next((kind for kind in SECTIONS if kind in section), None)


# --------------------------------------------------------------------------- tools
def tools(p, groups, phone=False):
    """My tools with their logos, in two columns on a computer."""
    a, x, top, w = start(p, phone)
    a.title(x, top, "Tech stack", p["accent"])
    cols, gap = (1, 0) if phone else (2, 34)
    each, y = (w - gap * (cols - 1)) / cols, top + (36 if phone else 40)
    for i in range(0, len(groups), cols):
        ends = []
        for col, group in enumerate(groups[i:i + cols]):
            left = round(x + col * (each + gap))
            a.text(left, y + 11, group["name"], p["soft"], "bold", 13 if phone else 14)
            ends.append(chips(a, group["items"], left, y + (20 if phone else 22), each, phone))
        y = max(ends) + (16 if phone else 20)
    return finish(a, y - (16 if phone else 20), phone)


# --------------------------------------------------------------------------- live demos
def demo(p, item, place, across, phone=False):
    """A real screenshot of a running app in a browser window. The whole card opens the app."""
    if phone:
        a = Art(PHONE // 2 if across == 2 else PHONE, 282, p)
        a.panel(M, M, a.w - 2 * M, 276, p["card"], p["line"])
        x, w = M + 8, a.w - 2 * M - 16
        a.panel(x - 1, M + 7, w + 2, 182, p["line"], step=2)
        a.photo(item.get("screen_phone" if across == 2 else "screen") or item["screen"], x, M + 8, w, 180, 2)
        lamp(a, x + 1, M + 203, p["good"])
        y = a.para(x + 14, M + 207.5, item["name"], p["ink"], w - 14, "bold", 12.5, 15)
        a.para(x, y + 3, item["short"], p["soft"], w, "body", 11, 14)
        return a
    a = Art(WIDE // across, 342 if across == 2 else 292, p)
    x, w = ((3, 9)[place], 411) if across == 2 else (3, 840)
    a.panel(x, M, w, a.h - 2 * M, p["card"], p["line"])
    for i in range(3):                      # the bar of the window
        a.panel(x + 14 + i * 13, M + 13, 8, 8, p["line"], step=1)
    host = item["demo"].split("://")[1].split("/")[0]
    a.text(x + 60, M + 21, host, p["soft"], "mono", 10.5)
    a.panel(x + 9, M + 33, 393, 237, p["line"])
    a.photo(item["screen"], x + 10, M + 34, 391, 235, 4)
    if across == 2:
        left, y = x + 14, M + 296
        a.text(x + w - 14, y, "Live", p["good"], "bold", 13, "end")
        lamp(a, x + w - 14 - letters.width("Live", "bold", 13) - 15, y - 4.5, p["good"])
        a.text(left, y, item["name"], p["ink"], "bold", 17)
        a.para(left, y + 22, item["short"], p["soft"], w - 28, "body", 13.5, 18)
        return a
    left, room = x + 430, w - 460           # one card alone: the words stand next to the picture
    a.text(left, M + 100, item["name"], p["ink"], "bold", 24)
    end = a.para(left, M + 128, item["short"], p["soft"], room, "body", 15, 22)
    lamp(a, left + 1, end + 1, p["good"])
    a.text(left + 16, end + 5.5, "Live", p["good"], "bold", 14)
    return a


# --------------------------------------------------------------------------- certificates
def rows_of(n):
    """How many certificate cards stand in each row: never one card alone below others."""
    if n < 4:
        return [n]
    return [3] * (n // 3 - 1) + [2, 2] if n % 3 == 1 else [3] * (n // 3) + [2] * (n % 3 == 2)


def certificate(p, item, place, across, phone=False):
    """The official badge with its name. place = position in the row, across = cards in that row (1 to 3)."""
    across = max(across, 2)                 # a single card is as wide as one of two
    if phone:
        a = Art(PHONE // across, 206, p)
        a.panel(M, M, a.w - 2 * M, 200, p["card"], p["line"])
        mid = a.w // 2
        seal(a, p, item, mid - 36, M + 12, 72)
        a.para(mid, M + 101, item["short"], p["ink"], a.w - 18, "bold", 12, 15, "middle")
        more = len(letters.wrap(item["issuer"], "body", 11, a.w - 18)) - 1          # a long name needs two lines
        y = a.para(mid, M + 148 - 11 * more, item["issuer"], p["soft"], a.w - 18, "body", 11, 14, "middle")
        a.text(mid, y, item["date"], p["soft"], "body", 11, "middle")
        a.text(mid, M + 185 + 3 * more, "Verify", p["accent"], "bold", 12, "middle")
        return a
    a = Art(WIDE // across, 134, p)
    x0, wide = ((3, 5, 7)[place], 272) if across == 3 else ((3, 9)[place], 411)
    a.panel(x0, M, wide, 128, p["card"], p["line"])
    seal(a, p, item, x0 + 12, M + 14, 100)
    x = x0 + 122
    a.para(x, M + 34, item["title"], p["ink"], wide - 132, "bold", 14.5, 18.5)
    maker, after = f'{item["issuer"]} · {item["date"]}', 0
    if letters.width(maker, "body", 12.5) > wide - 134:       # a long name gets the line for itself, and the date moves down
        maker, after = item["issuer"], 10 + a.text(x, M + 111, item["date"], p["soft"], "body", 12.5)
    a.text(x, M + 92, maker, p["soft"], "body", 12.5)
    a.text(x + after, M + 111, "Verify", p["accent"], "bold", 13)
    return a


def seal(a, p, item, x, y, side):
    """The official badge picture, or a pixel medal when there is none."""
    if item.get("badge"):
        a.photo(item["badge"], x, y, side, side)
    else:
        c, unit = Canvas(7, 13), side // 18
        medal(c, 0, 0, p)
        a.pixels(c, x + (side - 7 * unit) // 2, y + (side - 13 * unit) // 2, unit)


# --------------------------------------------------------------------------- buttons
def button(p, words, icon, main=False):
    wide = 64 + round(title_width(p, words))
    a = Art(wide + 8, 48, p)
    a.panel(4, 4, wide, 40, p["accent" if main else "card"], None if main else p["line"])
    ink = p["on_accent" if main else "ink"]
    a.icon(icon, 17, 12, ink)
    a.title(50, 17, words, ink)
    return a
