"""studio/: colours, letters, icons and the pictures of the room."""
import base64
import re
import struct
import unittest
import zlib
from xml.etree import ElementTree

import build
import check
from common import EXAMPLE, Case, choose, swap
from studio import art, canvas, cards, colour, icons, letters, logos, palette, raster, room, window

NIGHT, DAY = palette.moods(dict(colours="lagoon", look="pixel"))


def read_png(data):
    """(width, height, {(x, y): "#rrggbb"}) of a PNG, read with nothing but the rules of the format."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    at, parts = 8, {}
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        inside = data[at + 8:at + 8 + size]
        assert zlib.crc32(kind + inside) == struct.unpack(">I", data[at + 8 + size:at + 12 + size])[0], kind
        parts[kind] = parts.get(kind, b"") + inside
        at += 12 + size
    w, h, *form = struct.unpack(">IIBBBBB", parts[b"IHDR"])
    assert form == [8, 2, 0, 0, 0] and b"IEND" in parts
    raw = zlib.decompress(parts[b"IDAT"])
    assert len(raw) == h * (1 + 3 * w)
    rows = [raw[y * (1 + 3 * w):(y + 1) * (1 + 3 * w)] for y in range(h)]
    assert all(row[0] == 0 for row in rows)
    return w, h, {(x, y): "#" + rows[y][1 + 3 * x:4 + 3 * x].hex() for y in range(h) for x in range(w)}


def painted(svg):
    """The pixels that a drawing made of rectangles covers: {(x, y): colour}."""
    out = {}
    for fill, d in re.findall(r'<path fill="(#\w+)" d="([^"]*)"', svg):
        for x, y, w, h, back in re.findall(r"M(\d+) (\d+)h(\d+)v(\d+)h-(\d+)z", d):
            assert w == back
            for j in range(int(y), int(y) + int(h)):
                for i in range(int(x), int(x) + int(w)):
                    assert (i, j) not in out, "two rectangles cover one pixel"
                    out[i, j] = fill
    return out


class Colours(unittest.TestCase):
    def test_contrast(self):
        """Known values of the web standard WCAG."""
        self.assertAlmostEqual(colour.contrast("#000000", "#ffffff"), 21, 2)
        self.assertAlmostEqual(colour.contrast("#ffffff", "#000000"), 21, 2)
        self.assertAlmostEqual(colour.contrast("#336699", "#336699"), 1, 2)
        self.assertAlmostEqual(colour.contrast("#767676", "#ffffff"), 4.54, 2)

    def test_mixing(self):
        self.assertEqual([colour.mix("#000000", "#ff8040", share) for share in (0, 0.5, 1)], ["#000000", "#804020", "#ff8040"])

    def test_lighter_and_darker(self):
        self.assertEqual(colour.tone("#808080", 0), "#808080")
        for amount in (0.2, 0.9):
            self.assertGreater(min(colour.rgb(colour.tone("#808080", amount))), 128)
            self.assertLess(max(colour.rgb(colour.tone("#808080", -amount))), 128)
        self.assertEqual(colour.tone("#000000", -1), "#000000")

    def test_a_logo_always_stands_out(self):
        for tool, (own, *_) in logos.SHAPES.items():
            for back in (NIGHT["chip"], DAY["chip"]):
                self.assertGreaterEqual(colour.contrast(colour.visible(own, back, 3.6), back), 3.6, tool)
        self.assertEqual(colour.visible("#ffffff", "#000000"), "#ffffff")        # a good colour stays as it is


class Words(Case):
    TEXT = "Forecasts weekly dengue cases 1, 2 and 4 weeks ahead for all 26 health areas of Sri Lanka"

    def test_lines_fit(self):
        for font in letters.FONTS:
            letters.use(font)
            for room_ in (120, 200, 390):
                lines = letters.wrap(self.TEXT, "body", 15, room_)
                self.assertEqual(" ".join(lines), self.TEXT)
                self.assertTrue(all(letters.width(line, "body", 15) <= room_ for line in lines))

    def test_a_short_word_never_stands_alone_at_the_end(self):
        words = "one two three four five six seven eight a"
        full = letters.width("one two three four five six seven eight", "body", 16)
        self.assertEqual(letters.wrap(words, "body", 16, full + 1), ["one two three four five six seven", "eight a"])

    def test_a_word_that_is_wider_than_the_card(self):
        self.assertEqual(letters.wrap("a " + "b" * 200 + " c", "body", 16, 100), ["a", "b" * 200, "c"])

    def test_the_width_grows_with_the_size(self):
        self.assertAlmostEqual(letters.width("Danishiyan", "body", 32), 2 * letters.width("Danishiyan", "body", 16))
        self.assertEqual(letters.width("", "body", 16), 0)

    def test_where_a_line_starts(self):
        wide = letters.width("Verify", "bold", 20)
        starts = [float(re.search(r"translate\(([\d.-]+)", letters.path("Verify", 100, 50, "#000000", "bold", 20, anchor))[1]) for anchor in ("start", "middle", "end")]
        for found, wanted in zip(starts, (100, 100 - wide / 2, 100 - wide)):
            self.assertAlmostEqual(found, wanted, 1)

    def test_every_font_has_the_same_letters(self):
        for font in letters.FONTS:
            letters.use(font)
            self.assertEqual(set(letters.DATA["body"]["glyphs"]), set(letters.DATA["bold"]["glyphs"]), font)
            self.assertLessEqual(set("abcxyzABCXYZ0123456789 .,:;!?%&()'\"’“”–—…·+-/@#"), set(letters.DATA["body"]["glyphs"]) & set(letters.DATA["mono"]["glyphs"]), font)


class Icons(unittest.TestCase):
    def test_the_automatic_icon(self):
        """It is always the same for one name, different for other names, and the same on both sides."""
        draw = lambda name: icons.project("auto", name, NIGHT).px
        self.assertEqual(draw("App"), draw("App"))
        self.assertEqual(len({frozenset(draw(f"App {n}").items()) for n in range(50)}), 50)
        for n in range(50):
            self.assertTrue(draw(f"App {n}"))
            for (x, y), c in draw(f"App {n}").items():
                self.assertEqual(draw(f"App {n}").get((15 - x, y)), c)

    def test_an_automatic_icon_never_changes(self):
        """A project keeps the icon that visitors know. Every pixel of this small pattern is a square of 2 x 2."""
        wanted = [".##.##.", "#.....#", "#o#.#o#", ".#o.o#.", ".oo.oo.", "..###..", ".##o##."]
        signs = {"#": NIGHT["base"], "o": NIGHT["accent"]}
        squares = {(x, y): signs[sign] for y, row in enumerate(wanted) for x, sign in enumerate(row) if sign != "."}
        self.assertEqual(icons.project("auto", "App", NIGHT).px,
                         {(1 + 2 * x + i, 1 + 2 * y + j): c for (x, y), c in squares.items() for i in (0, 1) for j in (0, 1)})

    def test_every_project_icon_fits_its_tile(self):
        for name in icons.PROJECT:
            with self.subTest(name):
                self.assertGreater(len(icons.project(name, "", NIGHT).px), 40)
        for name, (drawing, _) in icons.PROJECT.items():
            self.assertLessEqual((len(drawing), max(map(len, drawing))), (16, 16), name)

    def test_a_tool_without_a_logo(self):
        self.assertEqual(logos.draw("Zorglub", 0, 0, 18, "#ffffff"), "")
        self.assertIn("<path", logos.draw("Python", 0, 0, 18, "#ffffff"))


class Pixels(unittest.TestCase):
    def test_rectangles_show_the_same_pixels(self):
        """Neighbours of one colour are joined to keep the files small. Nothing may be lost or covered twice."""
        for name in icons.PROJECT:
            c = icons.project(name, "", NIGHT)
            self.assertEqual(painted(c.paths(1)), c.px, name)

    def test_the_place_and_size_of_a_pixel(self):
        c = canvas.Canvas(4, 4)
        c.rect(1, 1, 2, 1, "#ff0000")
        self.assertEqual(c.paths(4, 10, 20), '<path fill="#ff0000" d="M14 24h8v4h-8z"/>')

    def test_nothing_is_painted_outside(self):
        c, r = canvas.Canvas(3, 3), raster.Raster(3, 3, "#000000")
        for paper in (c, r):
            paper.rect(-2, -2, 20, 3, "#ffffff")
            paper.sprite(2, 2, ["aa", "aa"], {"a": "#ffffff"})
        white = {(0, 0), (1, 0), (2, 0), (2, 2)}
        self.assertEqual(set(c.px), white)
        self.assertEqual({(i % 3, i // 3) for i, one in enumerate(r.px) if one == "#ffffff"}, white)

    def test_twice_the_size(self):
        self.assertEqual(raster.double(["ab"]), ["aabb", "aabb"])
        big = raster.double(["a..", ".a.", "..a"])
        self.assertEqual((len(big), {len(row) for row in big}), (6, {6}))
        self.assertEqual(raster.double(["aa", "aa"], full=True), ["aaaa"] * 4)


class Painting(unittest.TestCase):
    """The room is painted on a Raster and stored as a PNG."""

    def test_the_png_shows_what_was_painted(self):
        r = raster.Raster(300, 90, "#102030")               # more than 65,535 bytes: two blocks
        r.rect(10, 20, 5, 4, "#ff8000")
        r.dot(299, 89, "#ffffff")
        w, h, px = read_png(r.png())
        self.assertEqual((w, h), (300, 90))
        self.assertEqual({at: c for at, c in px.items() if c != "#102030"},
                         {**{(x, y): "#ff8000" for x in range(10, 15) for y in range(20, 24)}, (299, 89): "#ffffff"})

    def test_a_lamp_makes_it_lighter_and_a_shadow_darker(self):
        r = raster.Raster(30, 10, "#808080")
        r.shadow([(20, 0), (30, 0), (30, 10), (20, 10)], 0.5)
        r.dot(0, 0, "#123456", shine=1)
        r.lit((1, 1, 1), [((0, 0, 10, 10), (0.5, 0.5, 0.5), lambda x, y: 1.0)])
        at = lambda x, y: colour.rgb(r.px[y * 30 + x])[0]
        self.assertGreater(at(5, 5), at(15, 5))
        self.assertGreater(at(15, 5), at(25, 5))
        self.assertEqual(r.px[0], "#123456")                # what gives light itself does not change
        self.assertEqual(at(15, 5), 128)

    def test_a_new_thing_covers_an_old_shadow(self):
        r = raster.Raster(4, 1, "#808080")
        r.shadow([(0, 0), (4, 0), (4, 1), (0, 1)], 1)
        r.dot(1, 0, "#808080")
        r.lit((1, 1, 1), [])
        self.assertEqual(r.px, ["#000000", "#808080", "#000000", "#000000"])

    def test_shapes(self):
        r = raster.Raster(20, 20, "#000000")
        r.ellipse(10, 10, 4, 4, "#ffffff")
        area = r.px.count("#ffffff")
        self.assertAlmostEqual(area, 3.1416 * 16, delta=4)
        for x in range(20):
            for y in range(20):
                self.assertEqual(r.px[y * 20 + x], r.px[(19 - y) * 20 + x])
        r = raster.Raster(20, 20, "#000000")
        r.poly([(2, 2), (12, 2), (12, 8), (2, 8)], "#ffffff")
        self.assertEqual(r.px.count("#ffffff"), 60)
        r = raster.Raster(20, 20, "#000000")
        r.line(0, 0, 9, 9, "#ffffff")
        self.assertEqual([i for i, c in enumerate(r.px) if c == "#ffffff"], [21 * n for n in range(10)])


class Photos(unittest.TestCase):
    def test_the_size_is_read_from_the_file(self):
        size = lambda name: art.photo_size((EXAMPLE / "pictures" / name).read_bytes())
        self.assertEqual(size("photo.jpg"), (384, 384))
        self.assertEqual(size("fever.jpg"), (782, 470))
        self.assertEqual(size("fever-phone.jpg"), (360, 453))
        self.assertEqual(size("badge.png"), (200, 200))

    def test_a_jpg_with_extra_blocks(self):
        """Cameras write a small picture and other data before the size."""
        extra = b"\xff\xe1\x00\x0a" + b"\xff\xc0\0\0\0\0\0\0"          # looks like a size, but belongs to the extra block
        real = b"\xff\xc2\x00\x11\x08" + struct.pack(">HH", 480, 640) + b"\x03" + b"\0" * 9
        self.assertEqual(art.photo_size(b"\xff\xd8" + extra + real + b"\0" * 20), (640, 480))
        for kind in (0xC4, 0xC8, 0xCC):                                       # their numbers are close to the ones with a size
            other = bytes([0xFF, kind, 0, 10]) + b"\1" * 8
            self.assertEqual(art.photo_size(b"\xff\xd8" + other + real + b"\0" * 20), (640, 480), hex(kind))

    def test_a_damaged_jpg(self):
        self.assertEqual(art.photo_size(b"\xff\xd8\xff"), (4, 3))

    def test_kinds(self):
        self.assertEqual([art.photo_kind(d) for d in (b"\xff\xd8\xff\xe0", b"\x89PNG\r\n\x1a\n", b"GIF89a", b"RIFF1234WEBP", b"", b"\0\0\0\x18ftypheic")],
                         ["jpeg", "png", None, None, None, None])


class Room(Case):
    @classmethod
    def setUpClass(cls):
        cls.d, cls.pictures, *_ = check.run(news={})

    def svg(self, name="room-night"):
        return self.pictures[name][0].svg("Room")

    def pixels(self, name="room-night"):
        return read_png(base64.b64decode(re.search(r'href="data:image/png;base64,([^"]+)"', self.svg(name))[1]))

    def test_the_size(self):
        self.assertEqual(self.pixels()[:2], (420, 168))
        self.assertEqual(self.pixels("room-phone")[:2], (162, 234))

    def test_the_small_screen_shows_the_forecast(self):
        """Every area has a tile in one of four colours, from few cases to many."""
        for name, screen in (("room-night", (261, 38)), ("room-phone", (117, 104))):
            px = self.pixels(name)[2]
            for area, cases in self.d["map"]["cases"].items():
                column, row = room.AREAS[area]
                wanted = NIGHT["r3" if cases >= 299.5 else "r2" if cases >= 99.5 else "r1" if cases >= 19.5 else "r0"]
                self.assertEqual(px[screen[0] + 5 + (column - 1) * 7 + 3, screen[1] + 7 + (row - 1) * 5 + 2], wanted, area)

    def test_the_areas_with_most_cases_flash(self):
        many = sum(cases >= 299.5 for cases in self.d["map"]["cases"].values())
        flashing = re.search(r'<g shape-rendering="crispEdges" class="hot">(.*?)</g>', self.svg())[1]
        self.assertEqual(flashing.count("M"), many)
        self.assertGreater(many, 0)

    def test_the_big_screen_shows_the_commits(self):
        said = " ".join(w[4] for w in self.pictures["room-night"][0].words)
        for message in self.d["room"]["commits"]:
            for part in message.split(": "):
                self.assertIn(part, said)

    def test_the_phone_leaves_out_long_commits(self):
        long = "feat: a message of thirty-six letters"[:36]
        self.assertTrue(room.fits(long, wide=True) and not room.fits(long, wide=False))
        pictures = self.good(swap("commits = [\n", f'commits = [\n  "{long}",\n'), news={})[0]
        on = lambda name: any(long.split(": ")[1] in w[4] for w in pictures[name][0].words)
        self.assertEqual((on("room-night"), on("room-phone")), (True, False))

    def test_the_sign_shows_the_name(self):
        self.assertIn(self.d["me"]["sign"], [w[4] for w in self.pictures["room-day"][0].words])

    def test_the_wall_has_room_for_six_medals(self):
        self.assertGreaterEqual(len(room.WIDE["medals"]), 6)

    def test_every_window_is_different(self):
        views = [self.good(choose(window=name), news={})[0]["room-night"][0].svg("") for name in window.VIEWS]
        self.assertEqual(len(set(views)), len(window.VIEWS))


class Lamps(unittest.TestCase):
    def test_two_lamps_share_one_rule(self):
        for look in palette.LOOKS:
            a = art.Art(100, 40, palette.moods(dict(colours="lagoon", look=look))[0])
            for x in (10, 60):
                cards.lamp(a, x, 20, "#33aa66")
            self.assertEqual((a.svg("").count("@keyframes on"), a.svg("").count('class="on"')), (1, 2), look)


class Files(Case):
    """What every picture of the page has in common."""

    @classmethod
    def setUpClass(cls):
        cls.pictures = {name: picture.svg(title) for name, (picture, title) in check.run()[1].items()}

    def test_every_picture_is_complete(self):
        for name, svg in self.pictures.items():
            top = ElementTree.fromstring(svg)
            self.assertEqual(top.get("viewBox"), f"0 0 {top.get('width')} {top.get('height')}", name)
            self.assertTrue(top[0].tag.endswith("title") and top[0].text, name)

    def test_movement_stops_when_the_visitor_wants_that(self):
        moving = {name: svg for name, svg in self.pictures.items() if "animation" in svg}
        self.assertGreater(len(moving), 10)
        for name, svg in moving.items():
            style = re.search("<style>(.*)</style>", svg)[1]
            self.assertTrue(style.endswith("@media(prefers-reduced-motion:reduce){*{animation:none!important}}"), name)

    def test_a_name_with_signs_that_mean_something_in_svg(self):
        pictures, _ = self.good(swap('name = "Sorting Bin"', 'name = "Sorting <Bin> & more"'))
        for name in ("icon-sorting-bin-more-day", "icon-sorting-bin-more-night"):
            picture, title = pictures[name]
            self.assertEqual(ElementTree.fromstring(picture.svg(title))[0].text, "Sorting <Bin> & more")

    def test_day_and_night_are_different(self):
        for name, svg in self.pictures.items():
            if name.endswith("-day"):
                self.assertNotEqual(svg, self.pictures[name.removesuffix("day") + "night"], name)

    def test_the_same_page_gets_the_same_number(self):
        d, pictures, text, _ = check.run()
        number = build.fingerprint(text, pictures)
        self.assertRegex(number, "^[0-9a-f]{8}$")
        self.assertEqual(build.fingerprint(text, dict(reversed(pictures.items()))), number)
        self.assertNotEqual(build.fingerprint(text + " ", pictures), number)
        other = check.run(swap("Plans trips", "plans trips"))
        self.assertNotEqual(build.fingerprint(other[2], other[1]), number)


class Rounding(unittest.TestCase):
    """My page and my live dashboard show the same numbers. JavaScript rounds 10.5 up, Python would round it down."""

    def test_like_the_dashboard(self):
        self.assertEqual([room.whole(n) for n in (10.5, 11.5, 19.4, 19.6, 0.2, 0)], [11, 12, 19, 20, 0, 0])

    def test_the_four_colours(self):
        self.assertEqual([room.level(n) for n in (0, 19.4, 19.5, 99.4, 99.5, 299.4, 299.5, 5000)], [0, 0, 1, 1, 2, 2, 3, 3])
