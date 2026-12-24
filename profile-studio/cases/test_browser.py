"""look.py: the finished page in a real browser, and whether look.py notices when something is wrong."""
import importlib
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build
import check
from common import STUDIO, Case, quiet
from studio import choices, preview

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
    for name in ("playwright", "playwright.sync_api"):          # the parts without a browser can be tested anyway
        sys.modules[name] = mock.MagicMock()
look = importlib.import_module("look")
CHROME = look.chrome()


def seen(**change):
    """What a good page looks like on a computer in dark mode."""
    card = lambda name, share, left, right, top=100: dict(name=f"{name}-night.svg", share=share, left=left, right=right, top=top)
    page = dict(left=0, right=846, sideways=0, broken=[], icons=["icon-app-night.svg"],
                rows=[[card("room", 100, 0, 846)], [card("button-linkedin", 0, 300, 440), card("button-email", 0, 440, 560)],
                      [card("demo-a", 49.9, 0, 422), card("demo-b", 49.9, 422, 844)]])
    return {**page, **change}


class Problems(Case):
    """Every kind of defect, planted in the measurements of a good page."""

    def said(self, page, window=1440, shown="dark"):
        return " ".join(look.problems(page, window, shown))

    def test_a_good_page(self):
        self.assertEqual(self.said(seen()), "")

    def test_a_picture_that_does_not_load(self):
        self.assertIn("does not load: room-night.svg", self.said(seen(broken=["room-night.svg"])))

    def test_the_wrong_colours(self):
        self.assertIn("wrong version: room-night.svg (wanted -day.svg)", self.said(seen(), shown="light"))
        self.assertIn("wrong version: icon-app-night.svg", self.said(seen(), shown="light"))

    def test_the_wide_picture_on_a_phone(self):
        said = self.said(seen(), window=390)
        self.assertIn("wrong version: room-night.svg (wanted -phone.svg)", said)
        self.assertNotIn("button", said)                        # buttons have no phone version

    def test_a_tablet_counts_as_a_phone(self):
        """There the sidebar of my profile leaves only a narrow column."""
        for window, narrow in ((640, True), (641, False), (767, False), (768, True), (980, True), (981, False)):
            self.assertEqual("-phone.svg" in self.said(seen(), window=window), narrow, window)

    def test_cards_that_do_not_fit_side_by_side(self):
        page = seen()
        page["rows"][2][1]["top"] = 500
        self.assertIn("do not fit side by side: demo-a-night.svg, demo-b-night.svg", self.said(page))

    def test_a_card_that_sticks_out(self):
        page = seen()
        page["rows"][0][0]["right"] = 900
        self.assertIn("sticks out: room-night.svg", self.said(page))

    def test_a_page_that_scrolls_sideways(self):
        self.assertIn("scrolls sideways by 12 px", self.said(seen(sideways=12)))


class Computers(Case):
    def test_where_chrome_is(self):
        """On a Mac it is an app and not a command."""
        mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        for there in ("google-chrome", "chromium", mac, None):
            with self.subTest(there):
                self.set(shutil, "which", lambda name: name if name == there else None)
                self.assertEqual(look.chrome(), there)


class Themes(Case):
    """A visitor can choose dark or light on GitHub. GitHub then rewrites the rules for the pictures."""

    def test_the_rules(self):
        rules = lambda setting: set(re.findall(r'media="([^"]+)"', look.page("dark", setting, 846)))
        width = {"(max-width: 640px)", "(min-width: 768px) and (max-width: 980px)"}
        self.assertEqual(rules("dark"), width | {"all"})
        self.assertEqual(rules("light"), width | {"not all"})
        self.assertIn("main{width:308px;", look.page("dark", "auto", 308))


@unittest.skipUnless(sync_playwright and CHROME, "needs Playwright and Chrome")
class Browser(Case):
    """The example page as files, like in a repository."""

    @classmethod
    def setUpClass(cls):
        home = tempfile.TemporaryDirectory()
        cls.addClassCleanup(home.cleanup)
        cls.home = Path(home.name).resolve()
        with quiet(), mock.patch.object(sys, "argv", ["build.py", "--out", str(cls.home)]):
            build.main()
        (cls.home / "profile-studio").mkdir()

    def setUp(self):
        super().setUp()
        self.set(look, "HERE", self.home / "profile-studio")
        self.set(look, "OUT", self.home / "looks")
        self.set(look, "SETTLE", 0)
        look.OUT.mkdir(exist_ok=True)


class Chrome(Browser):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        play = sync_playwright().start()
        cls.addClassCleanup(play.stop)
        cls.browser = play.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-background-networking"])
        cls.addClassCleanup(cls.browser.close)

    def tab(self, window=1440, **more):
        """The example page in a new tab."""
        tab = self.browser.new_page(viewport={"width": window, "height": 900}, color_scheme="dark", **more)
        self.addCleanup(tab.close)
        file = look.OUT / "case.html"
        file.write_text(look.page("dark", "auto", look.SIZES[window]), encoding="utf-8")
        tab.goto(file.as_uri())
        tab.wait_for_function("[...document.images].every(i => i.complete)")
        return tab

    VIEWS = ((1440, "dark", "auto"), (1440, "light", "auto"), (390, "dark", "auto"), (360, "light", "auto"), (915, "dark", "light"), (1280, "light", "dark"))

    def test_the_example_page(self):
        for window, device, setting in self.VIEWS:
            with self.subTest(window=window, device=device, github=setting):
                self.assertEqual(look.look(self.browser, window, device, setting), [])

    def test_my_page(self):
        self.set(look, "HERE", STUDIO)
        for window, device, setting in self.VIEWS:
            with self.subTest(window=window, device=device, github=setting):
                self.assertEqual(look.look(self.browser, window, device, setting), [])

    def test_a_missing_picture_is_noticed(self):
        home = self.folder()
        shutil.copytree(self.home / "assets", home / "assets")
        shutil.copy(self.home / "README.md", home)
        (home / "assets/pixel/tools-night.svg").unlink()
        self.set(look, "HERE", home / "profile-studio")
        self.assertIn("does not load: tools-night.svg", " ".join(look.look(self.browser, 1440, "dark")))

    def test_a_phone_shows_what_every_project_does(self):
        """Without swiping: the name and the text fit next to each other, on narrow phones too."""
        for window in (390, 412):
            tab = self.tab(window)
            wide = tab.evaluate("""() => { const pen = document.createElement("canvas").getContext("2d"); pen.font = "16px " + getComputedStyle(document.body).fontFamily;
                return pen.measureText("Forecasts weekly fever cases").width; }""")
            if wide > 226:                                      # Roboto on Android phones needs 208, Arial 210, Inter 224
                self.skipTest("the letters of this computer are much wider than the ones of a phone")
            table, text = tab.evaluate("""() => { const cell = document.querySelector("tbody tr td:nth-child(2)"), range = document.createRange();
                range.selectNodeContents(cell); return [document.querySelector("table").getBoundingClientRect().right, range.getBoundingClientRect().right]; }""")
            self.assertLessEqual(text, table + 5, window)

    def test_phone_pictures_look_the_same_on_a_white_page(self):
        """Phones always get the night colours. A white page may not shine through behind any words."""
        tab = self.browser.new_page(viewport={"width": 400, "height": 900}, reduced_motion="reduce")
        self.addCleanup(tab.close)
        for name, (picture, title) in check.run()[1].items():
            if name.endswith("-phone"):
                left, top, right, low = (pick(box[i] for box in picture.words) for i, pick in enumerate((min, min, max, max)))
                looks = []
                for back in ("#ffffff", "#0d1117"):
                    tab.set_content(f'<body style="margin:0;background:{back}">{picture.svg(title)}</body>')
                    looks.append(tab.screenshot(full_page=True, clip=dict(x=left, y=top, width=right - left, height=low - top)))
                with self.subTest(name):
                    self.assertTrue(looks[0] == looks[1], "the page shines through")

    def test_movement_stops_when_the_visitor_wants_that(self):
        room = (self.home / "assets/pixel/room-night.svg").read_text(encoding="utf-8")
        moving = []
        for motion in ("no-preference", "reduce"):
            tab = self.browser.new_page(reduced_motion=motion)
            self.addCleanup(tab.close)
            tab.set_content(room)
            tab.wait_for_timeout(100)
            moving.append(tab.evaluate("document.getAnimations().length"))
        self.assertGreater(moving[0], 5)
        self.assertEqual(moving[1], 0)

    def test_every_picture_can_be_clicked(self):
        links = self.tab().evaluate("""[...document.querySelectorAll("main > div a")].map(a => { const picture = a.firstElementChild.lastElementChild;
            scrollTo(0, picture.getBoundingClientRect().top + scrollY - 200); const box = picture.getBoundingClientRect();
            return [a.href, document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)?.closest("a")?.href]; })""")
        self.assertGreater(len(links), 10)
        for wanted, found in links:
            self.assertEqual(found, wanted)

    def test_the_preview_and_the_choices_open_without_errors(self):
        self.set(preview.webbrowser, "open", lambda url: None)
        d, pictures, text, _ = check.run()
        with quiet():
            preview.show(text, self.home, self.home / "preview.html")
            choices.show(d, build.pictures, self.home / "choices.html")
        for address, wanted in (("preview.html#phone-light", "iframe"), ("choices.html", "section#small .icon")):
            tab, errors = self.browser.new_page(), []
            self.addCleanup(tab.close)
            tab.on("pageerror", lambda e: errors.append(str(e)))
            tab.goto(self.home.as_uri() + "/" + address)
            tab.wait_for_timeout(400)
            self.assertEqual(errors, [])
            self.assertGreater(tab.locator(wanted).count(), 0)
        self.assertEqual(tab.evaluate("[...document.images].filter(i => !i.naturalWidth).length"), 0)


class Commands(Browser):
    """python3 profile-studio/look.py"""

    def look(self, *words):
        """Returns (exit code, what it said, the names of the pictures)."""
        self.set(look, "OUT", self.folder() / "looks")
        self.set(sys, "argv", ["look.py", *words])
        with quiet() as said:
            try:
                code = look.main() or 0
            except SystemExit as e:
                code = int(e.code or 0)
        return code, said.getvalue(), sorted(file.name for file in look.OUT.iterdir())

    def test_the_four_pictures(self):
        code, said, files = self.look()
        self.assertEqual((code, files), (0, ["computer-dark.png", "computer-light.png", "phone-dark.png", "phone-light.png"]))
        self.assertTrue(said.startswith("No problems.\nOpened the page 4 times."), said)

    def test_all_combinations(self):
        """Every window size, in both device themes and all three GitHub themes. Two sizes are enough to try it."""
        self.assertEqual(len(look.SIZES), 19)
        self.set(look, "SIZES", {390: 308, 1440: 846})
        code, said, _ = self.look("--all")
        self.assertEqual(code, 0)
        self.assertIn("Opened the page 16 times.", said)

    def test_a_problem(self):
        home = self.folder()
        (home / "README.md").write_text((self.home / "README.md").read_text(encoding="utf-8"), encoding="utf-8")       # without any picture
        self.set(look, "HERE", home / "profile-studio")
        code, said, _ = self.look()
        self.assertEqual(code, 1)
        self.assertIn("window 1440, device dark, GitHub theme auto: does not load: room-night.svg", said)

    def test_the_choices(self):
        self.set(preview.webbrowser, "open", lambda url: None)
        with quiet():
            choices.show(check.run()[0], build.pictures, look.HERE / "choices.html")
        code, _, files = self.look("--choices")
        parts = re.findall(r'<section id="(\w+)"', (look.HERE / "choices.html").read_text(encoding="utf-8"))
        self.assertEqual((code, files), (0, sorted(f"choices-{part}.png" for part in parts)))
        self.assertGreater(len(parts), 5)
