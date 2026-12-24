"""A tiny pixel canvas that turns into compact SVG paths."""


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = {}

    def dot(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = c

    def rect(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.dot(i, j, c)

    def sprite(self, x, y, rows, colours):
        """Draw text art: every character is looked up in `colours`; '.' is empty."""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != "." and ch != " ":
                    self.dot(x + i, y + j, colours[ch])

    def paths(self, unit=4, ox=0, oy=0):
        """Merge pixels of one colour into rectangles, then one <path> per colour."""
        todo = dict(self.px)
        by_colour = {}
        for (x, y) in sorted(self.px, key=lambda p: (p[1], p[0])):
            if (x, y) not in todo:
                continue
            c = todo[(x, y)]
            w = 1
            while todo.get((x + w, y)) == c:
                w += 1
            h = 1
            while all(todo.get((x + i, y + h)) == c for i in range(w)):
                h += 1
            for j in range(h):
                for i in range(w):
                    del todo[(x + i, y + j)]
            by_colour.setdefault(c, []).append((x, y, w, h))
        out = []
        f = lambda v: f"{v:g}"
        for c, rects in by_colour.items():
            d = "".join(
                f"M{f(ox + x * unit)} {f(oy + y * unit)}h{f(w * unit)}v{f(h * unit)}h{f(-w * unit)}z"
                for x, y, w, h in rects
            )
            out.append(f'<path fill="{c}" d="{d}"/>')
        return "".join(out)
