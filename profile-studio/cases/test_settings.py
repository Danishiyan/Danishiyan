"""profile.toml: every mistake in it gets a clear message. Nothing crashes, and nothing wrong is published."""
import copy

import check
from common import PAGE, Case, add, choose, featured, project, section, settings, swap


def places(value, path=()):
    """Every place in the settings. Of blocks that look alike, only the first one."""
    if path:
        yield path
    if isinstance(value, dict):
        for key, inside in value.items():
            yield from places(inside, (*path, key))
    elif isinstance(value, list):
        for i, inside in enumerate(value):
            if i == 0 or isinstance(inside, dict) and inside.keys() - value[0].keys():
                yield from places(inside, (*path, i))


def look_up(d, path):
    for step in path:
        d = d[step]
    return d


def changed(path, new):
    """The settings with one other value; new=None takes the line out."""
    d = copy.deepcopy(settings())
    if new is None:
        del look_up(d, path[:-1])[path[-1]]
    else:
        look_up(d, path[:-1])[path[-1]] = new
    return d


class EveryLine(Case):
    """Each test goes through all lines of the example, one after the other. It has every line that the settings know."""

    ALL = list(places(settings()))

    def outcome(self, path, new):
        with self.subTest(line=" ".join(map(str, path)), new=new):
            return self.built(changed(path, new), {})[3]        # an error in here fails the test

    def test_a_line_that_is_missing(self):
        for path in self.ALL:
            for message in self.outcome(path, None) or []:
                self.assertNotIn("Error", message)

    def test_a_value_of_the_wrong_kind(self):
        for path in self.ALL:
            old = look_up(settings(), path)
            for new in ("words", 7, True, ["a", "list"], {"a": "block"}):
                alike = type(new) is type(old) or {type(new), type(old)} <= {int, float}
                if not alike and path != ("auto", "forecast"):
                    problems = self.outcome(path, new)
                    with self.subTest(line=" ".join(map(str, path)), new=new):
                        self.assertTrue(problems, "this was accepted")

    def test_an_empty_text(self):
        """A line that may be left out may also be empty. Any other line must say something."""
        for path in self.ALL:
            if isinstance(look_up(settings(), path), str):
                for nothing in ("", "  "):
                    without, empty = self.outcome(path, None), self.outcome(path, nothing)
                    with self.subTest(line=" ".join(map(str, path)), new=nothing):
                        if isinstance(path[-1], str) and not without:
                            self.assertEqual(empty, [])
                        else:
                            self.assertTrue(empty, "this was accepted")


class Typing(Case):
    """Mistakes that happen while typing, above all on a phone."""

    def test_the_message_names_the_line(self):
        number = PAGE[:PAGE.index('name = "Trip Planner"')].count("\n") + 1
        self.refused(swap('name = "Trip Planner"', 'name = "Trip Planner'), "typing mistake", f"line {number}")

    def test_curly_quotes_from_a_phone_count_as_quotes(self):
        self.good(swap('status = "Open to internships"', "status = “Open to work”"), "Open to work.")
        self.good(swap('status = "Open to internships"', 'status = "Open to work”'), "Open to work.")
        self.good(swap('tech = ["Arduino", "C++"]', "tech = [“Arduino”, “C++”]"), "<code>Arduino</code>")

    def test_curly_quotes_inside_a_text_stay(self):
        self.good(swap("Plans trips", "“Plans” trips"), "“Plans” trips for small groups")

    def test_a_mistake_beside_curly_quotes_is_still_reported(self):
        self.refused(swap('tech = ["Arduino", "C++"]', "tech = [“Arduino” “C++”]"), "typing mistake")

    def test_the_last_line(self):
        """There the message has no line number."""
        self.refused(PAGE.rstrip() + "\n[proof", "typing mistake")
        ends_here = PAGE + '[[me.links]]\nname = "Blog"\nicon = "page"\nlink = '
        self.good(ends_here + '"https://blog.example.org”', "button-blog-day.svg")
        self.good(ends_here + "“https://blog.example.org”", "button-blog-day.svg")

    def test_a_line_name_with_a_typing_mistake(self):
        self.refused(swap('demo = "https://trips.example.com/"', 'dmeo = "https://trips.example.com/"'), "Trip Planner", '"dmeo"', 'Did you mean "demo"')
        self.refused(swap('sign = "', 'sing = "'), '"sing"', 'Did you mean "sign"')

    def test_a_block_name_with_a_typing_mistake(self):
        self.refused(add('[[certificate]]\nfull = "Exam"\n\n', "[[more_certificates]]"), 'There is no block called "certificate"', 'Did you mean "certificates"')

    def test_a_block_that_is_missing(self):
        self.refused(settings(lambda d: d.pop("map")), "[map]")
        self.refused(settings(lambda d: d.pop("projects")), "[[projects]]")
        self.refused(settings(lambda d: d.update(map=5)), "[map] must be a block with a line for each of: title, cases.")
        self.refused(settings(lambda d: d.update(projects=5)), "[[projects]] must stand in double brackets")

    def test_other_ways_to_save_the_file(self):
        """Some editors add an invisible mark at the start or use another alphabet table."""
        file = self.folder() / "profile.toml"
        self.set(check, "SOURCE", file)
        file.write_text(PAGE, encoding="utf-8-sig")
        self.assertEqual(check.run()[3], [])
        file.write_text(PAGE, encoding="utf-16")
        self.assertIn("UTF-8", check.run()[3][0])
        file.unlink()
        self.assertIn("There is no file profile.toml", check.run()[3][0])


class Values(Case):
    """What may stand on a line."""

    def test_links(self):
        for link in ("example.com", "http://example.com", "https://", "https://example", "https://exam ple.com", "https://example.com/a b",
                     "https://example.com/<b>", 'https://example.com/\\"', "ftp://example.com", "javascript:alert(1)", "/home", "https://example.com/\u200b", "https://example.com/(a",
                     "https://example.com/a)b(c", "https://example.com/a(b(c))",
                     "https://example.com/(a b)", "https://example.com/(<b>)"):
            with self.subTest(link):
                self.refused(swap('tag = "in development"', f'demo = "{link}"'), "Rule Finder", "demo", "https://")
        for link in ("https://example.com", "https://example.com/", "https://a-b.example.co.uk:8080/x/y.html?q=1&r=a%20b#top", "https://en.wikipedia.org/wiki/Dengue_(film)"):
            with self.subTest(link):
                self.good(swap('tag = "in development"', f'demo = "{link}"'))

    def test_the_email_address(self):
        old = 'email = "sam@example.com"'
        for address in ("danishiyan", "a@b", "@gmail.com", "a b@gmail.com", "mailto:a@gmail.com"):
            with self.subTest(address):
                self.refused(swap(old, f'email = "{address}"'), "email", "address")
        self.good(swap(old, 'email = "first.last+jobs@mail.example.lk"'), "mailto:first.last+jobs@mail.example.lk")

    def test_picture_files_come_from_the_picture_folder(self):
        for file in ("photo.jpg", "../README.md", "pictures/../profile.toml", "/etc/hostname", "pictures/", "pictures/" + "a" * 300 + ".jpg"):
            with self.subTest(file):
                self.refused(swap('photo = "pictures/photo.jpg"', f'photo = "{file}"'), "photo")

    def test_numbers(self):
        for number in ("-1", "nan", "inf", '"57"', "true", "1" + "0" * 400, "1e300"):
            with self.subTest(number[:9]):
                self.refused(swap("Kandy = 223.9", f"Kandy = {number}"), "Kandy", "number")
        self.good(swap("Kandy = 223.9", "Kandy = 0"))
        self.refused(swap("Kandy = 223.9", "Kandy = 100000"), "Kandy", "less than 100 000")
        for number in ("0", "-5"):
            self.refused(featured("block = 5", f"block = {number}"), "block")

    def test_an_area_that_is_not_on_the_map(self):
        self.refused(swap("Kalmune = 39.7", "Kalmunai = 39.7"), '"Kalmunai"', 'Did you mean "Kalmune"')

    def test_a_text_stands_on_one_line(self):
        for sign in ("\\n", "\\n\\n# ", "\\t", "\\u0007", "\\r"):
            with self.subTest(sign):
                self.refused(swap("**First prize**, a school", f"**First prize**{sign}, a school"), "awards", "one line")

    def test_long_names_in_the_table(self):
        self.refused(add(project("A very long name for a project that nobody can read")), "name", "letters")
        self.refused(swap('tag = "team of 4"', 'tag = "a very long remark that does not fit under a name"'), "tag", "letters")
        self.refused(swap('"Arduino"', '"A programming language with an endless name"'), "tech", "letters")

    def test_the_lines_for_the_robot(self):
        self.refused(swap("photo = true", 'photo = "yes"'), "photo", "true or false")
        self.refused(swap('forecast = "https://fever.example.com/forecasts?weeks_ahead=1"', "forecast = true"), "forecast", "https://")
        self.good(swap('forecast = "https://fever.example.com/forecasts?weeks_ahead=1"', "forecast = false"))
        self.good(settings(lambda d: d.pop("auto")))


class Letters(Case):
    """Pictures can only draw the letters that my fonts have. Real text can have any alphabet."""

    def test_words_in_pictures(self):
        for old in ("Student who", "Open to internships", "I build small apps", "Now building", "Portfolio", "lower error than repeating", "An example. It is", "Average error",
                    "1 week", "weekly cases", "Dashboard", "Team of 4. I built", "Machine learning", "Started to study", "Small steps", "Careful and quick", "This is where", "Cloud Basics"):
            with self.subTest(old):
                self.refused(swap(old, "🚀 " + old), "🚀", "cannot draw")

    def test_the_description_of_a_screenshot_takes_every_letter(self):
        """It is real text, not a drawing."""
        self.good(swap("the start page with a map.", "the start page 🗺️ with a map."), "the start page 🗺️ with a map.")

    def test_the_name_sign(self):
        self.refused(swap('sign = "Sam Example"', 'sign = "Sam 🚀"'), "The sign", "🚀", "cannot draw")

    def test_names_on_a_demo_card(self):
        self.refused(swap('name = "Trip Planner"', 'name = "Trip Planner 🐆"'), "🐆", "cannot draw")

    def test_commit_messages(self):
        self.refused(swap('"feat: add a forecast map"', '"feat: add a forecast map 🚀"'), "🚀", "cannot draw")

    def test_the_table_takes_every_alphabet(self):
        self.good(add(project("சஃபாரி", text="සිංහල, தமிழ் and 🚀")), "<b>சஃபாரி</b>", "සිංහල, தமிழ் and 🚀")

    def test_the_file_names_of_pictures_stay_plain(self):
        pictures, _ = self.good(add(project("சஃபாரி") + project("සෆාරි", link="b") + project("🚀", link="c")))
        for name in pictures:
            self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Names(Case):
    """Two things with one name would share one picture, and one of them would show the wrong one."""

    def test_projects(self):
        self.refused(add(project("Sorting Bin")), "more than one project", "Sorting Bin")

    def test_buttons_and_titles(self):
        self.refused(swap('words = "Code"', 'words = "Email"'), "two buttons", "Email")
        self.refused(section('lines = ["a"]', "Projects"), "Projects")

    def test_certificates(self):
        self.refused(swap('title = "Data Basics"', 'title = "Cloud Basics"'), "more than one certificate card", "Cloud Basics")

    def test_the_big_card_and_the_parts_of_the_page(self):
        for name in ("Room", "About", "Tools"):
            with self.subTest(name):
                self.refused(featured('name = "Rule Finder"', f'name = "{name}"'), name)


class Style(Case):
    def test_names_that_do_not_exist(self):
        for key in ("colours", "look", "font", "window"):
            self.refused(choose(**{key: "banana"}), f'{key} = "banana" does not exist. Choose one of')

    def test_parts_of_the_page(self):
        short = ["about", "links", "projects", "certificates"]
        for part in short:
            self.refused(choose(order=[p for p in short if p != part]), f'always needs the part "{part}"')
        self.refused(choose(order=[*short, "about"]), "twice")
        self.refused(choose(order=[*short, "blog"]), "Use only")
        self.refused(add('[[sections]]\ntitle = "Talks"\nbefore = "tools"\nlines = ["one"]\n', "[proof]\n", choose(order=short)), "which is not in the order")

    def test_a_part_without_its_block(self):
        for part in ("results", "tools"):
            without = settings(lambda d: d.pop(part))
            self.refused(copy.deepcopy(without), f'The order contains "{part}", but there is no [[{part}]] block')
            without["style"]["order"].remove(part)
            self.good(without)
