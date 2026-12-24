"""check.py: does each check notice the defect it is there for? Every test plants one."""
import json
import re
import subprocess
import sys

import check
from common import PAGE, STUDIO, Case, quiet, section, swap
from studio import art, palette

NIGHT = palette.moods(dict(colours="lagoon", look="pixel"))[0]


def picture(*pieces, texts=(), size=(200, 100)):
    a = art.Art(*size, NIGHT)
    for piece in pieces:
        a.add(piece)
    for x, y, words in texts:
        a.text(x, y, words, "#ffffff")
    return a


class Layout(Case):
    def said(self, *texts, name="card-night"):
        return check.layout({name: (picture(texts=texts), "Card")})

    def test_words_in_their_place(self):
        self.assertEqual(self.said((20, 40, "First line"), (20, 64, "Second line")), [])

    def test_words_that_leave_the_card(self):
        for x, y in ((190, 40), (-10, 40), (20, 6), (20, 99)):
            with self.subTest(x=x, y=y):
                self.assertIn('"Outside" does not fit in the picture card-night', " ".join(self.said((x, y, "Outside"))))

    def test_words_on_top_of_each_other(self):
        self.assertIn('"One" and "Two" overlap', " ".join(self.said((20, 40, "One"), (30, 44, "Two"))))

    def test_a_title_may_stand_at_the_edge(self):
        """It has no card around it, except on phones."""
        self.assertEqual(self.said((4, 20, "Projects"), name="heading-projects-night"), [])
        self.assertIn("does not fit", " ".join(self.said((4, 20, "Projects"), name="heading-projects-phone")))

    def test_nothing_stands_directly_on_the_page_of_a_phone(self):
        """Phones always get the night colours, also on a white page. Without a card of its own, a title would be pale on white."""
        for name, (picture, _) in check.run(section("lines = [\"one\"]\n"))[1].items():
            if name.endswith("-phone") and not name.startswith("room"):
                with self.subTest(name):
                    self.assertIn(f'fill="{picture.p["card"]}"', picture.parts[0])

    def test_the_big_screen_may_scroll(self):
        self.assertEqual(self.said((20, 40, "One"), (20, 40, "Two"), name="room-night"), [])


class Files(Case):
    def said(self, *pieces, title="Card"):
        return " ".join(check.files({"card-night": (picture(*pieces), title)}))

    def test_a_good_picture(self):
        self.assertEqual(self.said('<path d="M0 0h1v1z"/>'), "")

    def test_a_tag_that_is_not_closed(self):
        self.assertIn("is not valid", self.said("<g>"))

    def test_a_shape_without_its_numbers(self):
        """The file is valid, but a line or a card would be missing in the picture."""
        for piece in ('<path d="None"/>', '<path d="M3 nanh4"/>', '<circle cx="inf" r="2"/>', '<g transform="translate(None 4)"/>'):
            with self.subTest(piece):
                self.assertIn("a shape without its numbers", self.said(piece))
        self.assertEqual(self.said('<path d="M0 0h1"/>', title="None of my nan breads"), "")          # words may say anything

    def test_things_that_github_does_not_load(self):
        for piece in ('<image href="https://example.com/a.png"/>', '<image href="a.png"/>', "<script>1</script>", "<foreignObject/>",
                      "<style>@import 'a.css'</style>", "<style>@font-face{}</style>"):
            with self.subTest(piece):
                self.assertIn("would not load on GitHub", self.said(piece))

    def test_a_photo_inside_the_picture_is_fine(self):
        self.assertEqual(self.said('<image href="data:image/jpeg;base64,/9j/4AAQ=="/>'), "")

    def test_a_picture_that_is_too_big(self):
        self.assertIn("too big", self.said(f"<desc>{'a' * 460_000}</desc>"))


class Page(Case):
    @classmethod
    def setUpClass(cls):
        _, cls.pictures, cls.text, _ = check.run(news={})

    def said(self, old, new):
        self.assertIn(old, self.text)
        return " ".join(check.page(self.text.replace(old, new, 1), self.pictures))

    def test_a_good_page(self):
        self.assertEqual(check.page(self.text, self.pictures), [])

    def test_a_picture_that_does_not_exist(self):
        self.assertIn("needs the picture nothing-day, which does not exist", self.said("assets/pixel/room-day.svg", "assets/pixel/nothing-day.svg"))

    def test_a_picture_that_nobody_uses(self):
        said = " ".join(check.page(self.text, {**self.pictures, "old-day": self.pictures["room-day"]}))
        self.assertIn("old-day is not used", said)

    def test_a_picture_without_a_description(self):
        self.assertIn("no description", self.said('alt="LinkedIn"', 'alt=""'))
        self.assertIn("no description", self.said('alt="LinkedIn"', ""))

    def test_screen_width_and_dark_mode_in_one_rule(self):
        self.assertIn("mixes screen width and dark mode", self.said('media="(max-width: 640px)"', 'media="(max-width: 640px) and (prefers-color-scheme: dark)"'))

    def test_a_space_between_two_pictures(self):
        self.assertIn("space between two pictures", self.said("</picture></a><a", "</picture></a> <a"))

    def test_an_unsafe_link(self):
        for link in ("http://example.com", "javascript:alert(1)", "docs/page.md"):
            with self.subTest(link):
                self.assertIn("does not start with https://", self.said("https://www.linkedin.com/in/example", link))


class Colours(Case):
    def test_every_theme_is_easy_to_read(self):
        self.assertEqual(check.colours(), [])

    def test_a_theme_that_is_hard_to_read(self):
        night, day = next(iter(palette.THEMES.values()))
        self.set(palette, "THEMES", {"fog": ({**night, "soft": NIGHT["card"]}, day)})
        said = " ".join(check.colours())
        self.assertIn("fog: the colour soft is hard to read", said)
        self.assertNotIn("fog: the colour ink", said)


class Outdated(Case):
    """Does the page on GitHub still say what profile.toml says?"""

    def setUp(self):
        super().setUp()
        _, self.pictures, self.text, _ = self.built()
        self.home = self.folder()
        (self.home / "assets/pixel").mkdir(parents=True)
        for name, (one, title) in self.pictures.items():
            (self.home / f"assets/pixel/{name}.svg").write_text(one.svg(title), encoding="utf-8")
        (self.home / "README.md").write_text(self.text, encoding="utf-8")

    def said(self):
        return " ".join(check.outdated(self.home, self.pictures, self.text))

    def test_everything_matches(self):
        self.assertEqual(self.said(), "")

    def test_a_readme_changed_by_hand(self):
        (self.home / "README.md").write_text(self.text + "one more line", encoding="utf-8")
        self.assertIn("Different: README.md.", self.said())

    def test_a_readme_in_another_alphabet_table(self):
        (self.home / "README.md").write_bytes("café".encode("latin-1"))
        self.assertIn("Different: README.md.", self.said())

    def test_a_missing_readme(self):
        (self.home / "README.md").unlink()
        self.assertIn("Different: README.md.", self.said())

    def test_pictures(self):
        (self.home / "assets/pixel/room-day.svg").write_text("<svg/>")
        (self.home / "assets/pixel/about-day.svg").unlink()
        (self.home / "assets/pixel/old.svg").write_text("<svg/>")
        said = self.said()
        for name in ("room-day", "about-day", "old"):
            self.assertIn(f"assets/pixel/{name}.svg", said)

    def test_many_files(self):
        for file in (self.home / "assets/pixel").glob("*.svg"):
            file.unlink()
        said = self.said()
        self.assertIn(f"and {len(self.pictures) - 4} more", said)
        self.assertEqual(said.count("assets/pixel/"), 4)


class PictureFiles(Case):
    def test_kind_and_size(self):
        home = self.folder()
        self.set(art, "HOME", home)
        (home / "phone.jpg").write_bytes(b"\0\0\0\x18ftypheic" + b"x" * 99)
        (home / "big.jpg").write_bytes(b"\xff\xd8\xff" + b"x" * 200_000)
        (home / "good.jpg").write_bytes(b"\xff\xd8\xff" + b"x" * 150_000)
        self.assertIn("no picture file", check.photo("none.jpg")[0])
        self.assertIn("not a JPG or PNG", check.photo("phone.jpg")[0])
        self.assertIn("at most 150 KB", check.photo("big.jpg")[0])
        self.assertEqual(check.photo("good.jpg"), [])

    def test_small_and_capital_letters(self):
        """A Mac finds photo.jpg also as Photo.JPG, but GitHub does not, and the page would fail there."""
        home = self.folder()
        self.set(art, "HOME", home)
        (home / "app.jpg").write_bytes(b"\xff\xd8\xff" + b"x" * 99)
        mac = lambda file: any(one.name.lower() == file.name.lower() for one in file.parent.iterdir())
        self.set(type(home), "is_file", mac)
        self.assertEqual(check.photo("app.jpg"), [])
        said = check.photo("App.JPG")
        self.assertIn("app.jpg", said[0])
        self.assertIn("capital", said[0])

    def test_a_folder_is_not_a_picture(self):
        home = self.folder()
        self.set(art, "HOME", home)
        (home / "old").mkdir()
        self.assertIn("is a folder", check.photo("old")[0])
        self.assertIn("no picture file", check.photo("nothing/app.jpg")[0])


class Messages(Case):
    """The other messages of the build."""

    def test_the_room(self):
        self.refused(swap("commits = [\n", 'commits = [\n  "add a file",\n'), "needs a type")
        self.refused(swap("commits = [\n", 'commits = [\n  "docs: a message that is much too long for this small screen",\n'), "too long for the screen")
        only = lambda *messages: re.sub(r"commits = \[.*?\n\]", f"commits = {json.dumps(messages)}", PAGE, flags=re.S)
        self.refused(only("feat: one", "fix: two", "docs: a message of thirty-six letter"), "at least 3 short commit messages")
        self.good(only("feat: one", "fix: two", "ci: three"))
        self.refused(re.sub("Kandy = .*\n", "", PAGE), "cases", "Kandy")

    def test_icons(self):
        self.refused(swap('icon = "antenna"', 'icon = "banana"'), "no icon called")
        self.refused(swap('icon = "cap"', 'icon = "hat"'), "no small icon called")

    def test_lists(self):
        self.refused(swap('tech = ["Arduino", "C++"]', 'tech = "Arduino, C++"'), "Sorting Bin", "tech", "a list")
        self.refused(swap('tech = ["Arduino", "C++"]\n', ""), "Sorting Bin", 'has no line "tech')
        self.refused(PAGE + "\n[[projects]]\n", "has no line")


class Command(Case):
    """python3 profile-studio/check.py"""

    def test_the_answer(self):
        self.assertEqual(self.command(), (0, "All checks passed.\n"))
        file = self.folder() / "profile.toml"
        file.write_text(swap('icon = "antenna"', 'icon = "banana"'), encoding="utf-8")
        self.set(check, "SOURCE", file)
        code, said = self.command()
        self.assertEqual(code, 1)
        self.assertIn("no icon called", said)

    def test_in_a_terminal(self):
        """There it checks my real page."""
        done = subprocess.run([sys.executable, str(STUDIO / "check.py")], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout), (0, "All checks passed.\n"), done.stderr)

    def test_with_the_links(self):
        self.set(check, "code", lambda url: "200")
        code, said = self.command("--links")
        self.assertEqual(code, 0)
        self.assertIn("No broken links.", said)
        self.set(check, "code", lambda url: "404" if "verify" in url else "200")
        code, said = self.command("--links")
        self.assertEqual(code, 1)
        self.assertIn("4 broken: https://www.example.org/verify/1, ", said)

    def command(self, *words):
        with quiet() as said:
            code = check.main([*words])
        return code, said.getvalue()
