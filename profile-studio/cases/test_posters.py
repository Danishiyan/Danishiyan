"""The cards under "Live demos": one huge number, the colour of the project, and the real app in its window."""
import itertools
import re
import xml.etree.ElementTree as ET

import check
from common import PAGE, Case, add, project, settings, swap
from studio import letters, palette, posters
from studio.colour import contrast, mix, rgb

CARD = 'demo = "https://example.com/"\nscreen = "pictures/photo.jpg"\nscreen_words = "The start page."\nshort = "One line"\nbig = "Maps"\nbig_words = "for everybody"\n'
SIZES = [(across, phone) for across in (2, 1) for phone in (False, True)]       # two in a row or one alone, computer or phone
FEVER, TRIPS = settings()["projects"][:2]


def draw(item=FEVER, across=2, phone=False, look="pixel", place=0, night=True, **more):
    mood = palette.moods({"look": look, "colours": "lagoon"})[not night]
    return posters.demo(mood, {"colour": "amber", **item, **more}, place, across, phone)


class Colour(Case):
    def used(self, source=PAGE, news=None):
        d, _, _, problems = self.built(source, news)
        self.assertEqual(problems, [])
        return {p["name"]: p["colour"] for p in d["projects"] if p.get("screen")}

    def test_every_project_gets_its_own(self):
        free = re.sub(r'(?m)^colour = .*\n', "", PAGE)
        for count in range(len(posters.COLOURS) - 1):
            with self.subTest(count):
                used = self.used(add("".join(project(f"App {n}", link=f"a{n}", more=CARD) for n in range(count)), text=free))
                self.assertEqual(len(set(used.values())), count + 2)

    def test_my_own_choice_counts(self):
        free = re.sub(r'(?m)^colour = .*\n', "", PAGE)
        first = self.used(free)["Fever Forecast"]
        used = self.used(swap('name = "Trip Planner"\n', f'name = "Trip Planner"\ncolour = "{first}"\n', free))
        self.assertEqual(used["Trip Planner"], first)
        self.assertNotEqual(used["Fever Forecast"], first)

    def test_it_stays_when_another_demo_is_gone(self):
        """A server that stops for a day must not paint the other cards in new colours."""
        self.assertEqual(self.used(news=dict(gone=[FEVER["demo"]])), {"Trip Planner": self.used()["Trip Planner"]})

    def test_one_that_does_not_exist(self):
        self.refused(add(project(more=CARD + 'colour = "banana"\n')), "Next Project", "banana", ", ".join(posters.COLOURS))

    def test_two_projects_with_the_same_one(self):
        self.refused(add(project(more=CARD + f'colour = "{FEVER["colour"]}"\n')), "Fever Forecast", "Next Project", FEVER["colour"], "own colour")

    def test_more_projects_than_colours(self):
        """Then some colours come back, because a page with many demos is better than none."""
        self.used(add("".join(project(f"App {n}", link=f"a{n}", more=CARD) for n in range(len(posters.COLOURS) + 1))))

    def test_words_are_easy_to_read(self):
        """On the lightest and the darkest place, and on top of the faint icon."""
        for name, (top, low, number, words) in posters.COLOURS.items():
            for back in (top, low, *(mix(place, light, posters.FAINT) for place in (top, low) for light in ("#ffffff", "#000000"))):
                with self.subTest(name, back=back):
                    self.assertGreaterEqual(min(contrast(number, back), contrast(words, back)), 4.5)
        self.assertGreaterEqual(contrast(posters.ADDRESS, posters.BAR), 4.5)

    def test_nobody_mixes_them_up(self):
        for one, two in itertools.combinations(posters.COLOURS, 2):
            far = sum(abs(a - b) for a, b in zip(rgb(posters.COLOURS[one][0]), rgb(posters.COLOURS[two][0])))
            self.assertGreater(far, 45, (one, two))


class Truth(Case):
    def test_every_number_is_in_the_text(self):
        """New results are written in the row. The poster must not keep an old number."""
        old = FEVER["big_words"]
        for words in ("error for 26 areas", "error for 26 areas, 12% lower", "26 areas."):
            with self.subTest(words):
                self.good(swap(old, words))
        for words, number in (("error for 27 areas", "27"), ("error for 6 areas", "6"), ("error for 2 areas", "2"), ("error for 2.6 areas", "2.6"), ("error for 26% of all", "26%")):
            with self.subTest(words):
                self.refused(swap(old, words), "Fever Forecast", f"says {number},")
        self.refused(swap(f'big = "{FEVER["big"]}"', 'big = "−13%"'), "Fever Forecast", "says 13%,")

    def test_the_tag_counts_too(self):
        old = f'big_words = "{TRIPS["big_words"]}"'
        self.good(swap(old, 'big_words = "built by a team of 4"'))
        self.refused(swap(old, 'big_words = "built by a team of 5"'), "Trip Planner", "says 5,")

    def test_a_team_project_says_so(self):
        """Nobody should think that I built it alone."""
        alone = swap(f'short = "{TRIPS["short"]}"', 'short = "I built the map"')
        self.refused(alone, "Trip Planner", "does not say that a team built it")
        self.good(swap(f'big_words = "{TRIPS["big_words"]}"', 'big_words = "for small groups, by our Team"', alone))
        self.good(swap('short = "I built the map"', 'short = "Team of 4. I built the map"', alone))


class Words(Case):
    def test_what_is_too_long(self):
        self.refused(add(project(more=CARD.replace('"Maps"', '"Ten letter"'))), "big", "at most 9")
        self.refused(add(project(more=CARD.replace("for everybody", "a" * 49))), "big_words", "at most 48")

    def test_letters_that_cannot_be_drawn(self):
        for old in ('"Maps"', '"for everybody"'):
            with self.subTest(old):
                self.refused(add(project(more=CARD.replace(old, '"🚀"'))), "🚀", "cannot draw")

    def test_any_words_fit_in_every_look(self):
        """Small and wide ones, few and many, in every look and in every size of the card."""
        big = ("1", "−12.1%", "2 laws", "WWWWWWWWW", "100 000")
        words = ("ok", "error, 4 weeks ahead, against the baseline", "extraordinarily internationalised recommendations", "programming " * 3 + "programming", "aa " * 15 + "a")
        for look in palette.LOOKS:
            for (across, phone), (number, text) in itertools.product(SIZES, [*((b, words[1]) for b in big), *((big[1], w) for w in words), (big[3], words[2])]):
                with self.subTest(look, across=across, phone=phone, big=number, words=text):
                    art = draw(across=across, phone=phone, look=look, big=number, big_words=text)
                    self.assertEqual(check.layout({"demo-app-night": (art, "App")}), [])
                    self.assertLessEqual(sum(line in text for *_, line in art.words), 3)

    def test_lines_break_after_a_comma(self):
        """When that needs no extra line, because it is easier to read."""
        for words, lines in (("booking platform, built by a team of 6", ["booking platform,", "built by a team of 6"]),
                             ("error at 22.5 m/s, on simulated channels", ["error at 22.5 m/s,", "on simulated channels"]),
                             ("error, 4 weeks ahead, against the baseline", ["error, 4 weeks ahead,", "against the baseline"]),
                             ("maps, tours, tests", ["maps, tours, tests"])):
            for across, phone in SIZES:
                with self.subTest(words, across=across, phone=phone):
                    found = [one for *_, one in draw(across=across, phone=phone, big_words=words).words if one in words and one != FEVER["big"]]
                    self.assertIn(found, (lines, [words]))          # a wide card may need only one line

    def test_the_description(self):
        """People who cannot see the card hear the number, what it means, and what the app shows."""
        self.good(PAGE, 'alt="Fever Forecast, live demo. −12%: error, against repeating the last count. '
                        '12% lower error than the simple method. Screenshot: a map with the forecast for every area."')


class Drawing(Case):
    def test_the_number_is_the_biggest_thing(self):
        for (across, phone), look in itertools.product(SIZES, palette.LOOKS):
            with self.subTest(look, across=across, phone=phone):
                tall = {words: low - top for _, top, _, low, words in draw(across=across, phone=phone, look=look).words}
                number = tall.pop(FEVER["big"])
                self.assertGreater(number, 2 * max(tall.values()))

    def test_the_app_fills_its_window(self):
        """The picture begins below the words, and it ends exactly where the poster ends."""
        for across, phone in SIZES:
            with self.subTest(across=across, phone=phone):
                art = draw(across=across, phone=phone)
                svg = art.svg("App")
                _, poster_top, high = map(int, re.search(r'id="poster"><path d="M(\d+) (\d+)h\d+v(\d+)', svg).groups())
                left, top, wide, tall = (float(re.search(rf'<image[^>]* {name}="([\d.]+)"', svg)[1]) for name in ("x", "y", "width", "height"))
                self.assertEqual(top + tall, poster_top + high)
                self.assertGreater(tall, 90)
                window = float(re.search(rf'fill="{posters.BAR}" d="M[\d.]+ ([\d.]+)', svg)[1])
                self.assertEqual(top - window, 13 if phone and across == 2 else 21)         # only the bar with the address stands above it
                above = [low for l, _, r, low, words in art.words if words in " ".join((FEVER["big"], FEVER["big_words"])) and l < left + wide and r > left]
                self.assertLess(max(above, default=0), top)

    def test_nothing_sticks_out_of_the_poster(self):
        """The window goes on below the poster, so everything in it is cut off there. The name stands outside of this part."""
        text = lambda nodes: sum("translate" in node.get("transform", "") for node in nodes)
        for across, phone in SIZES:
            with self.subTest(across=across, phone=phone):
                art = draw(across=across, phone=phone)
                svg = art.svg("App")
                top, high = map(int, re.search(r'id="poster"><path d="M\d+ (\d+)h\d+v(\d+)', svg).groups())
                outside = list(ET.fromstring(svg))
                card = [node for node in outside if node.get("clip-path") == "url(#card)"]
                self.assertEqual([node.get("clip-path") for node in card[0]], ["url(#poster)"])
                inside = list(card[0].iter())
                self.assertIn("image", [node.tag.split("}")[1] for node in inside])
                self.assertEqual((text(inside), text(outside)), (sum(box[3] < top + high for box in art.words), sum(box[1] > top + high for box in art.words)))
                self.assertEqual(text(inside) + text(outside), len(art.words))

    def test_the_words_stand_beside_the_middle_of_the_number(self):
        for look, phone, words in itertools.product(palette.LOOKS, (False, True), ("one line", "error at 22.5 m/s, on simulated channels", "aa " * 15 + "a")):
            with self.subTest(look, phone=phone, words=words):
                art = draw(across=1 if phone else 2, phone=phone, look=look, big_words=words)
                size = lambda box: (box[3] - box[1]) / 0.92                   # Art.text() remembers each line from 0.72 above its baseline to 0.2 below
                base = lambda box: box[1] + 0.72 * size(box)
                number, lines = art.words[0], [box for box in art.words[1:] if box[4] in words]
                rise = posters.TITLES[palette.LOOKS[look][1]][2] / posters.TITLES[palette.LOOKS[look][1]][1] * size(number)
                middle = (base(lines[0]) - 0.72 * size(lines[0]) + base(lines[-1])) / 2
                self.assertAlmostEqual(middle, base(number) - rise / 2, delta=1.5)

    def test_a_picture_of_another_shape_keeps_its_top(self):
        """The top of an app says what it is. The picture is never squeezed."""
        self.assertIn('preserveAspectRatio="xMidYMin slice"', draw().svg("App"))

    def test_a_phone_shows_the_tall_picture(self):
        tall, wide = (check.art.load(FEVER[name]) for name in ("screen_phone", "screen"))
        inside = lambda art, data: check.art.base64.b64encode(data).decode() in art.svg("App")
        self.assertTrue(inside(draw(phone=True), tall))
        self.assertTrue(inside(draw(), wide))
        without = {k: v for k, v in FEVER.items() if k != "screen_phone"}
        self.assertTrue(inside(draw(without, phone=True), wide))

    def test_day_and_night_share_the_poster(self):
        """Only the part with the name follows the page."""
        night, day = (draw(night=n).svg("App") for n in (True, False))
        for part in (r"<linearGradient.*?</linearGradient>", r'<g opacity=.*?</g>'):
            self.assertEqual(re.search(part, night)[0], re.search(part, day)[0])
        self.assertNotEqual(night, day)

    def test_the_address_of_the_app(self):
        """The window shows where the app runs. A very long address gets smaller letters."""
        for host in ("fever.example.com", "a-very-long-name-for-an-app-that-forecasts-fever.example-of-a-company.com"):
            with self.subTest(host):
                art = draw(demo=f"https://{host}/some/page")
                self.assertIn(host, [words for *_, words in art.words])
                self.assertEqual(check.layout({"demo-app-night": (art, "App")}), [])

    def test_two_in_a_row_line_up(self):
        """The outer edges of both cards stand exactly below the edges of the wide cards."""
        left, right = (draw(place=place) for place in (0, 1))
        frame = lambda art: re.search(r'd="M(\d+) \d+H(\d+)', art.svg("App"))
        self.assertEqual(int(frame(left)[1]), posters.WIDE - (left.w + int(frame(right)[2])))


class Letters(Case):
    def test_every_font(self):
        for font in letters.FONTS:
            letters.use(font)
            for across, phone in SIZES:
                with self.subTest(font, across=across, phone=phone):
                    self.assertEqual(check.layout({"demo-app-night": (draw(across=across, phone=phone), "App")}), [])
