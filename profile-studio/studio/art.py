"""One finished picture: a list of SVG pieces with a size and a description."""
import base64
from pathlib import Path
from xml.sax.saxutils import escape

from . import icons, letters, logos

STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
HOME = Path(__file__).parent.parent         # paths in profile.toml start here

# Titles: the style of the letters, their size for one unit, and how far below the top of the letters the line stands.
TITLES = {"pixel": ("pixel", 13.5, 7.5), "plain": ("bold", 8.5, 6.4), "code": ("mono", 7.6, 6.4)}


def load(path):
    """A picture file that profile.toml names, for example "pictures/photo.jpg"."""
    return (HOME / path).read_bytes()


def photo_kind(data):
    """The type of a photo file, read from its first bytes; None if browsers may not show it."""
    return "jpeg" if data[:3] == b"\xff\xd8\xff" else "png" if data[:8] == b"\x89PNG\r\n\x1a\n" else None


def photo_size(data):
    """(width, height) of a JPG or PNG, read from the file itself."""
    if photo_kind(data) == "png":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    i = 2
    while i < len(data) - 9:            # a JPG is a chain of blocks; one of them holds the size
        kind = data[i + 1]
        if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return 4, 3


def steps(x, y, w, h, s):
    """Outline of a box whose corners are cut in pixel steps of size s."""
    right, low = x + w, y + h
    return (f"M{x + 2*s} {y}H{right - 2*s}v{s}h{s}v{s}h{s}V{low - 2*s}h{-s}v{s}h{-s}v{s}"
            f"H{x + 2*s}v{-s}h{-s}v{-s}h{-s}V{y + 2*s}h{s}v{-s}h{s}z")


def outline(x, y, w, h, step, corners, inside=0):
    """The edge of a box. Its corners are pixel steps of size `step`, round, or nearly square. `inside` moves the edge inwards."""
    x, y, w, h = x + inside, y + inside, w - 2 * inside, h - 2 * inside
    if corners == "pixel":
        return steps(x, y, w, h, step)
    r = max(step * (3 if corners == "round" else 1) - inside, 0)
    return (f"M{x + r} {y}H{x + w - r}a{r} {r} 0 0 1 {r} {r}V{y + h - r}a{r} {r} 0 0 1 {-r} {r}"
            f"H{x + r}a{r} {r} 0 0 1 {-r} {-r}V{y + r}a{r} {r} 0 0 1 {r} {-r}z")


def title_width(p, words, unit=2):
    """How wide Art.title() will draw these words."""
    style, size, _ = TITLES[p["titles"]]
    return letters.width(words, style, unit * size)


class Art:
    def __init__(self, w, h, p):
        self.w, self.h, self.p = w, h, p
        self.parts, self.css = [], []
        self.words = []     # where every line of text sits, so check.py can find overlaps

    # ---- pieces -------------------------------------------------------
    def add(self, svg):
        self.parts.append(svg)

    def pixels(self, canvas, x=0, y=0, unit=4, cls=None, style=None):
        """Place a pixel drawing; one art pixel becomes unit x unit screen pixels."""
        attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
        self.add(f'<g shape-rendering="crispEdges"{attrs}>{canvas.paths(unit, x, y)}</g>')

    def title(self, x, y, words, colour, unit=2, anchor="start"):
        """Words that stand out, in the letters of the chosen look. y is the top of the letters. Returns the width."""
        style, size, rise = TITLES[self.p["titles"]]
        return self.text(x, y + round(rise * unit), words, colour, style, unit * size, anchor)

    def icon(self, name, x, y, colour, size=24):
        """A small icon. 24, 36 and 48 pixels keep its edges sharp."""
        scale = f'scale({size / 24:g})' if size != 24 else ""
        self.add(f'<path shape-rendering="crispEdges" fill="{colour}" transform="translate({x:g} {y:g}){scale}" d="{icons.SMALL[name]}"/>')

    def logo(self, tool, x, y, size, background):
        """The logo of a tool, or the small icon that stands for it."""
        drawn = logos.draw(tool, x, y, size, background)
        if drawn:
            self.add(drawn)
        else:
            self.icon(logos.PLAIN[logos.key(tool)], x, y, self.p["soft"], size)

    def text(self, x, y, text, colour, style="body", size=16, anchor="start"):
        """One line of readable text. y is the baseline. Returns its width."""
        self.add(letters.path(text, x, y, colour, style, size, anchor))
        w = letters.width(text, style, size)
        left = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
        self.words.append((left, y - 0.72 * size, left + w, y + 0.2 * size, text))
        return w

    def para(self, x, y, text, colour, width, style="body", size=16, leading=24, anchor="start"):
        """Wrapped text. y is the first baseline; returns the next free baseline."""
        for line in letters.wrap(text, style, size, width):
            self.text(x, y, line, colour, style, size, anchor)
            y += leading
        return y

    def panel(self, x, y, w, h, fill, line=None, step=4):
        """A box with an optional thin line around it. The chosen look decides about its corners."""
        corners = self.p["corners"]
        pixel = corners == "pixel"
        out = f'<path fill="{line or fill}" d="{outline(x, y, w, h, step, corners)}"/>'
        if line:
            out += f'<path fill="{fill}" d="{outline(x, y, w, h, step, corners, inside=2 if pixel else 1.5)}"/>'
        self.add(f'<g shape-rendering="crispEdges">{out}</g>' if pixel else out)

    def photo(self, path, x, y, w, h, step=0, cut=False):
        """A real picture from a file, stored inside the drawing. The whole picture stays visible. With `step` it fills the box,
        which gets the corners of the look, and anything that sticks out is cut off. `cut` does the same without corners, from the top."""
        data = load(path)
        clip, fit = "", "xMidYMin slice" if cut else "xMidYMid meet"
        if step:
            fit, clip = "xMidYMid slice", ' clip-path="url(#photo)"'
            self.add(f'<clipPath id="photo"><path d="{outline(x, y, w, h, step, self.p["corners"])}"/></clipPath>')
        self.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="{fit}"{clip} '
                 f'href="data:image/{photo_kind(data)};base64,{base64.b64encode(data).decode()}"/>')

    # ---- finish ---------------------------------------------------------
    def svg(self, title):
        """The finished file. preserveAspectRatio="none" lets it fill its place exactly: Safari rounds some heights down by
        one pixel and would otherwise shrink the whole card to keep its proportions."""
        css = "".join(self.css)
        style = f"<style>{css}{STILL}</style>" if css else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'preserveAspectRatio="none" role="img"><title>{escape(title)}</title>{style}{"".join(self.parts)}</svg>\n')
