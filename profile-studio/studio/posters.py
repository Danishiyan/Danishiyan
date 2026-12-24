"""The cards under "Live demos": a small poster for each running app.

One huge number, what it means, and below it the real app in a browser window. A visitor understands it in two seconds,
also on a phone, and the app is the proof. The whole card opens it.
"""
import re
from itertools import chain, cycle

from . import icons, letters
from .art import TITLES, Art, outline, title_width
from .cards import M, PHONE, WIDE, lamp
from .colour import mix
from .palette import NIGHT

COLOURS = {     # one for each project: (the poster at its top, at its lower edge, the number, the words). The same by day and by night.
    "amber": ("#4a2607", "#170a01", "#ffb834", "#fff4e0"),
    "blue": ("#18389a", "#0a1748", "#a9d6ff", "#f0f5ff"),
    "green": ("#0b5943", "#04261c", "#ffdc63", "#effaf3"),
    "violet": ("#45209c", "#150838", "#d9c6ff", "#f6f1ff"),
    "red": ("#7a1a27", "#28060b", "#ffb9ac", "#fff1ee"),
    "teal": ("#0a4f68", "#03202c", "#8ff0e4", "#ecfbfa"),
    "pink": ("#7a1d56", "#2a0620", "#ffbce0", "#fff0f8"),
    "slate": ("#364559", "#121a26", "#ffd98a", "#f1f5fa"),
}
FAINT = 0.12                            # how strong the icon of the project shines through behind the words
BAR, ADDRESS = "#eef3f4", "#3f5358"     # the top of the browser window, and the address in it


def paint(projects):
    """Every card gets a colour: the one I chose, or the next free one."""
    shown = [p for p in projects if p.get("screen")]
    chosen = {p.get("colour") for p in shown}
    free = chain([name for name in COLOURS if name not in chosen], cycle(COLOURS))
    for p in shown:
        p["colour"] = p.get("colour") or next(free)


def demo(p, item, place, across, phone=False):
    """The card of one app. p = colours and look of the page, place = position in the row, across = cards in that row (1 or 2)."""
    top, low, bright, ink = COLOURS[item["colour"]]
    pair = across == 2
    if phone:       # the card, and the height of the poster in it
        a, x, w, h, high = (Art(PHONE // 2, 296, p), M, 159, 290, 216) if pair else (Art(PHONE, 290, p), M, 324, 284, 214)
    else:
        a, x, w, h, high = (Art(WIDE // 2, 342, p), (3, 9)[place], 411, 336, 262) if pair else (Art(WIDE, 292, p), M, 840, 286, 212)
    end, dots, shadow = M + high, mix(top, "#ffffff", 0.25), mix(low, "#000000", 0.4)
    a.panel(x, M, w, h, p["card"], mix(top, p["line"], 0.35))
    a.add(f'<linearGradient id="colour" x1="0" y1="0" x2=".35" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{low}"/></linearGradient>'
          f'<clipPath id="card"><path d="{outline(x, M, w, h, 4, p["corners"], inside=2)}"/></clipPath>'
          f'<clipPath id="poster"><path d="M{x} {M}h{w}v{high}h{-w}z"/></clipPath>'
          f'<g clip-path="url(#card)"><g clip-path="url(#poster)"><path fill="url(#colour)" d="M{x} {M}h{w}v{high}h{-w}z"/>')

    def faint(right, y, unit):
        """The icon of the project, large, in the upper right corner. It is there for the eye, not to be read."""
        drawn = icons.project(item["icon"], item["name"], NIGHT).paths(unit, right - 16 * unit, y)
        a.add(f'<g opacity="{FAINT}" shape-rendering="crispEdges">{drawn}</g>')

    # one after the other: the number with its words, the window, the name
    if phone and pair:
        faint(x + w + 4, M - 8, 4)
        number(a, item, x + 10, M + 14, w - 20, 3.7, bright)
        y = meaning(a, item["big_words"], x + 10, M + 61, w - 18, ink, 11, 14)
        window(a, item, x + 10, y - 3, 139, end, dots, shadow, small=True)
        lamp(a, x + 9, end + 16.5, p["good"])
        y = a.para(x + 22, end + 21, item["name"], p["ink"], w - 29, "bold", 12, 15)
        a.para(x + 9, y + 2, item["short"], p["soft"], w - 16, "body", 11, 14)
    elif pair or phone:
        left, middle, unit, size, lead, up = (14, 40, 5.2, 12.5, 16, 76) if phone else (18, 49, 6.5, 14.5, 20, 94)
        faint(x + w + 2, M - (14 if phone else 22), 6 if phone else 8)
        words = x + left + number(a, item, x + left, M + middle, round(w * (0.45 if phone else 0.52)), unit, bright, centred=True) + left
        meaning(a, item["big_words"], words, M + middle, x + w - 12 - words, ink, size, lead, centred=True)
        window(a, item, x + left, M + up, w - 2 * left - (0 if phone else 4), end, dots, shadow)
        live(a, x + w - 16, end + (26 if phone else 30))
        a.text(x + left - 2, end + (26 if phone else 30), item["name"], p["ink"], "bold", 15 if phone else 17.5)
        a.para(x + left - 2, end + (45 if phone else 52), item["short"], p["soft"], w - 2 * left + 4, "body", 12.5 if phone else 13.5, 16 if phone else 18)
    else:
        faint(x + 392, M - 16, 10)
        number(a, item, x + 26, M + 34, 340, 8, bright)
        meaning(a, item["big_words"], x + 26, M + 128, 330, ink, 17, 24)
        window(a, item, x + 392, M + 30, 424, end, dots, shadow)
        live(a, x + w - 26, end + 32)
        a.text(x + 26, end + 32, item["name"], p["ink"], "bold", 20)
        a.para(x + 26, end + 55, item["short"], p["soft"], w - 52, "body", 14.5, 20)
    return a


def number(a, item, x, y, room, unit, colour, centred=False):
    """The huge number, as large as the room allows. y = the top of the letters, or their middle. Returns the width."""
    unit = min(unit, room / title_width(a.p, item["big"]) * 2)
    return a.title(x, y - TITLES[a.p["titles"]][2] * unit / 2 * centred, item["big"], colour, unit)


def lines(words, size, room):
    """Break after a comma when that needs no extra line, because it is easier to read."""
    wrapped, calm = letters.wrap(words, "bold", size, room), [""]
    for part in re.split("(?<=,) ", words):
        longer = f"{calm[-1]} {part}".strip()
        calm = [*calm[:-1], longer] if letters.width(longer, "bold", size) <= room else [*filter(None, calm), part]
    fits = all(letters.width(line, "bold", size) <= room for line in calm)
    return calm if fits and len(calm) <= len(wrapped) else wrapped


def meaning(a, words, x, y, room, colour, size, lead, centred=False):
    """What the number means, on two lines if possible and never on more than three; for that the letters may get smaller.
    y = the first baseline, or the middle of all lines. Returns the next free baseline."""
    sizes = [size - n / 2 for n in range(int(2 * size) - 19)]
    needs = {s: len(lines(words, s, room)) for s in sizes}
    best = next((s for s in sizes[:4] if needs[s] < 3), None) or next((s for s in sizes if needs[s] < 4), sizes[-1])
    lead *= best / size
    if centred:
        y += best * 0.36 - (needs[best] - 1) * lead / 2
    for line in lines(words, best, room):
        a.text(x, y, line, colour, "bold", best)
        y += lead
    return y


def window(a, item, x, y, w, end, dots, shadow, small=False):
    """The real app in a browser window. The poster ends before the window does, so it looks as if it goes on below."""
    bar = 13 if small else 21
    a.panel(x + (4 if small else 6), y + (6 if small else 8), w, end - y, shadow, step=3)
    a.panel(x, y, w, end - y + 14, BAR, step=2 if small else 3)
    for i in range(3):
        a.panel(x + 6 + i * 8, y + 4, 5, 5, dots, step=1) if small else a.panel(x + 10 + i * 11, y + 7, 7, 7, dots, step=1)
    if not small:
        host = item["demo"].split("://")[1].split("/")[0]
        size = 9.5 * min(1, (w - 58) / letters.width(host, "mono", 9.5))
        a.text(x + 48, y + 14.2, host, ADDRESS, "mono", size)
    a.photo(small and item.get("screen_phone") or item["screen"], x, y + bar, w, end - y - bar, cut=True)
    a.add("</g></g>")           # the poster ends here; what follows stands on the card below it


def live(a, right, y):
    a.text(right, y, "Live", a.p["good"], "bold", 13, "end")
    lamp(a, right - letters.width("Live", "bold", 13) - 15, y - 4.5, a.p["good"])
