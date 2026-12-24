"""A picture made of small pixels, with real light and shadow. It is stored as a PNG inside the drawing.

Shapes are painted in flat colours first. lit() then lets lamps, screens and the moon shine on them.
"""
import base64
import math
import struct
import zlib

from .colour import mix, rgb, tone

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]       # breaks up the edges between two steps of light


def double(rows, full=False):
    """Text art at twice the size, with smooth instead of blocky diagonals (the Scale2x method).
    full = the art fills its whole box, so its edges and corners stay straight."""
    h, w = len(rows), max(map(len, rows))

    def at(x, y):
        if full:
            x, y = min(max(x, 0), w - 1), min(max(y, 0), h - 1)
        return rows[y][x] if 0 <= y < h and 0 <= x < len(rows[y]) else "."
    out = []
    for y in range(h):
        top, low = "", ""
        for x in range(w):
            p, up, right, left, down = at(x, y), at(x, y - 1), at(x + 1, y), at(x - 1, y), at(x, y + 1)
            top += up if left == up != down and up != right else p
            top += right if up == right != left and right != down else p
            low += left if down == left != right and left != up else p
            low += down if right == down != up and down != left else p
        out += [top, low]
    return out


class Raster:
    def __init__(self, w, h, colour=None):
        self.w, self.h = w, h
        self.px = [colour] * (w * h)
        self.shine = bytearray(w * h)       # 1 = gives light itself, so lamps and shadows do not change it
        self.dark = [0.0] * (w * h)         # how much of the light a shadow takes away here

    # ---- painting -----------------------------------------------------
    def dot(self, x, y, colour, shine=0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = y * self.w + x
            self.px[i], self.shine[i], self.dark[i] = colour, shine, 0.0       # a new thing covers the old shadow

    def rect(self, x, y, w, h, colour, shine=0):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.dot(i, j, colour, shine)

    def frame(self, x, y, w, h, colour, t=1):
        self.rect(x, y, w, t, colour)
        self.rect(x, y + h - t, w, t, colour)
        self.rect(x, y, t, h, colour)
        self.rect(x + w - t, y, t, h, colour)

    def box(self, x, y, w, h, colour, edge=1):
        """A box with light on its upper edge and shade on its lower and right edge."""
        self.rect(x, y, w, h, colour)
        self.rect(x + w - edge, y, edge, h, tone(colour, -0.18))
        self.rect(x, y + h - edge, w, edge, tone(colour, -0.3))
        self.rect(x, y, w, edge, tone(colour, 0.22))

    def rounded(self, x, y, w, h, r, colour, shine=0):
        for j in range(h):
            k = max(r - 1 - j, r - h + j, 0)
            cut = r - round(math.sqrt(max(r * r - (k + 0.5) ** 2, 0))) if k or j in (0, h - 1) else 0
            self.rect(x + cut, y + j, w - 2 * cut, 1, colour, shine)

    def ellipse(self, cx, cy, rx, ry, colour, shine=0):
        for j in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            half = 1 - ((j + 0.5 - cy) / ry) ** 2
            if half > 0:
                half = rx * math.sqrt(half)
                left = round(cx - half)
                self.rect(left, j, round(cx + half) - left, 1, colour, shine)

    def poly(self, points, colour, shine=0):
        for j in range(math.floor(min(y for _, y in points)), math.ceil(max(y for _, y in points)) + 1):
            for left, right in self.spans(points, j + 0.5):
                self.rect(left, j, right - left, 1, colour, shine)

    @staticmethod
    def spans(points, y):
        """Where a shape begins and ends in one row."""
        cuts = sorted(x1 + (y - y1) * (x2 - x1) / (y2 - y1)
                      for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]) if (y1 <= y) != (y2 <= y))
        return [(round(a), round(b)) for a, b in zip(cuts[::2], cuts[1::2])]

    def line(self, x1, y1, x2, y2, colour, thick=1, shine=0):
        n = max(abs(x2 - x1), abs(y2 - y1), 1)
        for i in range(n + 1):
            self.rect(round(x1 + (x2 - x1) * i / n), round(y1 + (y2 - y1) * i / n), thick, thick, colour, shine)

    def sprite(self, x, y, rows, colours, shine=0):
        """Text art: every character is looked up in `colours`; '.' is empty."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    self.dot(x + i, y + j, colours[ch], shine)

    # ---- light --------------------------------------------------------
    def shadow(self, points, amount):
        """A shape that takes light away."""
        for j in range(max(math.floor(min(y for _, y in points)), 0), min(math.ceil(max(y for _, y in points)) + 1, self.h)):
            for left, right in self.spans(points, j + 0.5):
                for i in range(max(left, 0), min(right, self.w)):
                    self.dark[j * self.w + i] = max(self.dark[j * self.w + i], amount)

    def brighten(self, points, colour, share):
        """Moonlight or sunlight on the floor: mixes a colour into everything painted so far inside the shape."""
        for j in range(max(math.floor(min(y for _, y in points)), 0), min(math.ceil(max(y for _, y in points)) + 1, self.h)):
            for left, right in self.spans(points, j + 0.5):
                for i in range(max(left, 0), min(right, self.w)):
                    k = j * self.w + i
                    self.px[k] = mix(self.px[k], colour, share)

    def lit(self, ambient, lights):
        """Let the lights shine. ambient = (red, green, blue) everywhere; a light = (box, colour, function)
        where box = (left, top, right, bottom) and function(x, y) tells how strong the light is there (0 to 1)."""
        w, h, steps = self.w, self.h, 14
        total = [list(ambient) for _ in range(w * h)]
        haze = [0.0] * (w * h * 3)          # bright air near a lamp
        for (left, top, right, bottom), (lr, lg, lb), strength in lights:
            for y in range(max(top, 0), min(bottom, h)):
                bayer, row = BAYER[y % 4], y * w
                for x in range(max(left, 0), min(right, w)):
                    s = strength(x + 0.5, y + 0.5)
                    if s > 0:
                        s = math.floor(s * steps + (bayer[x % 4] + 0.5) / 16) / steps
                        i = row + x
                        cell = total[i]
                        cell[0] += lr * s
                        cell[1] += lg * s
                        cell[2] += lb * s
                        haze[3 * i] += lr * s * 26
                        haze[3 * i + 1] += lg * s * 26
                        haze[3 * i + 2] += lb * s * 26
        seen = {}
        for i, colour in enumerate(self.px):
            if colour and not self.shine[i]:
                r, g, b = seen.get(colour) or seen.setdefault(colour, rgb(colour))
                keep = 1 - self.dark[i]
                a, c, d = total[i]
                self.px[i] = "#%02x%02x%02x" % (min(255, int((r * a + haze[3 * i]) * keep)), min(255, int((g * c + haze[3 * i + 1]) * keep)),
                                                min(255, int((b * d + haze[3 * i + 2]) * keep)))

    # ---- finish -------------------------------------------------------
    def png(self):
        """The picture as a PNG file. It is stored without compression, so every computer writes exactly the same file."""
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            for colour in self.px[y * self.w:(y + 1) * self.w]:
                raw += bytes.fromhex(colour[1:])
        blocks = b"".join(struct.pack("<BHH", i + 65535 >= len(raw), len(part), 65535 - len(part)) + part
                          for i in range(0, len(raw), 65535) for part in (bytes(raw[i:i + 65535]),))
        packed = b"\x78\x01" + blocks + struct.pack(">I", zlib.adler32(bytes(raw)))

        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", packed) + chunk(b"IEND", b""))

    def href(self):
        return "data:image/png;base64," + base64.b64encode(self.png()).decode()
