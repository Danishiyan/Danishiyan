"""prepare_picture.py: my photo, badges and screenshots get the right shape and size, without private data."""
import itertools
import re
import shutil
import subprocess
import sys
import unittest
from unittest import mock

import form
from common import EXAMPLE, STUDIO, Case, add, project, quiet, swap
from studio import art

try:
    import prepare_picture as tool
    from PIL import Image, ImageCms, ImageDraw
except (ImportError, SystemExit):
    tool = None

LIMIT = 150 * 1024


@unittest.skipUnless(tool, "needs Pillow")
class Pictures(Case):
    def setUp(self):
        super().setUp()
        self.made = self.folder()
        self.set(tool, "PICTURES", self.made)

    def file(self, picture, name="input.png", **more):
        file = self.folder() / name
        picture.save(file, **more)
        return str(file)

    def run_it(self, *words):
        """Returns (exit code or message, what it said)."""
        with quiet() as said:
            try:
                tool.main(list(words))
                code = 0
            except SystemExit as e:
                code = e.code
        return code, said.getvalue()

    def one(self):
        files = list(self.made.iterdir())
        self.assertEqual(len(files), 1)
        return files[0]


class Shapes(Pictures):
    def test_every_kind(self):
        wide, tall = Image.new("RGB", (2400, 1500), "#336699"), Image.new("RGB", (1170, 2532), "#336699")
        for words, name, size in ((("photo",), "photo.jpg", (384, 384)), (("demo", "app"), "live-app.jpg", (742, 294)),
                                  (("phone", "app"), "live-app-phone.jpg", (360, 308)), (("screen", "app"), "app.jpg", (960, 600))):
            for picture in (wide, tall):
                with self.subTest(words[0], size=picture.size):
                    self.assertEqual(self.run_it(words[0], self.file(picture), *words[1:])[0], 0)
                    found = art.photo_size((self.made / name).read_bytes())
                    self.assertEqual(found, size if (words[0], picture) != ("screen", tall) else (444, 960))

    def test_a_photo_keeps_the_face(self):
        """From a tall photo the upper middle is used, not the chest."""
        tall = Image.new("RGB", (300, 600), "#0000ff")
        ImageDraw.Draw(tall).rectangle((0, 110, 300, 400), fill="#ff0000")
        self.run_it("photo", self.file(tall))
        made = Image.open(self.one())
        for y in (12, 190, 370):
            red, _, blue = made.getpixel((190, y))
            self.assertGreater(red, blue, y)

    def test_a_screenshot_keeps_the_top(self):
        page = Image.new("RGB", (1000, 4000), "#0000ff")
        ImageDraw.Draw(page).rectangle((0, 0, 1000, 620), fill="#ff0000")
        self.run_it("demo", self.file(page), "app")
        made = Image.open(self.one())
        self.assertGreater(made.getpixel((370, 5))[0], 200)
        self.assertGreater(made.getpixel((370, 285))[0], 200)

    def test_the_part_that_says_the_most(self):
        """left, top and width choose a part of the screenshot; the height follows from the shape of the window."""
        page = Image.new("RGB", (2000, 1800), "#0000ff")
        ImageDraw.Draw(page).rectangle((400, 1000, 1400, 1400), fill="#ff0000")
        for kind, part in (("demo", "400,1000,1000"), ("phone", "500, 1010, 450")):
            with self.subTest(kind):
                self.assertEqual(self.run_it(kind, self.file(page), "app", part)[0], 0)
                made = Image.open(max(self.made.iterdir(), key=lambda file: file.stat().st_mtime_ns))
                for x, y in itertools.product((3, made.width - 4), (3, made.height - 4)):
                    self.assertGreater(made.getpixel((x, y))[0], 200, (x, y))

    def test_a_part_that_is_not_there(self):
        photo = self.file(Image.new("RGB", (1000, 800), "#336699"))
        for part in ("900,0,400", "0,700,900", "-5,0,300", "0,0,0", "10,20", "a,b,c", "all"):
            with self.subTest(part):
                code, _ = self.run_it("demo", photo, "app", part)
                self.assertIn("left,top,width", str(code))
        self.assertEqual(list(self.made.iterdir()), [])

    def test_even_the_hardest_picture_stays_small(self):
        """check.py refuses files over 150 KB, so this tool must never make one."""
        noise = Image.merge("RGB", [Image.effect_noise((1600, 1600), 160) for _ in range(3)])
        for kind in ("photo", "demo", "phone", "screen"):
            with self.subTest(kind):
                self.run_it(kind, self.file(noise), "app")
        for file in self.made.iterdir():
            self.assertLessEqual(file.stat().st_size, LIMIT, file.name)

    def test_a_photo_that_lies_on_its_side(self):
        """Phones store the picture as the sensor saw it, with a note how to turn it."""
        lying = Image.new("RGB", (400, 400), "#0000ff")
        ImageDraw.Draw(lying).rectangle((0, 0, 199, 400), fill="#ff0000")       # red on the left
        exif = Image.Exif()
        exif[0x0112] = 6                                                          # turn it clockwise: left becomes top
        self.run_it("photo", self.file(lying, "me.jpg", exif=exif))
        made = Image.open(self.one())
        self.assertGreater(made.getpixel((190, 40))[0], 200)
        self.assertGreater(made.getpixel((190, 350))[2], 200)

    def test_a_window_of_a_mac(self):
        """A Mac photographs a window with a shadow on see-through ground. JPG has no see-through, and this part would turn black."""
        shot = Image.new("RGBA", (1240, 900), (0, 0, 0, 0))
        ImageDraw.Draw(shot).rounded_rectangle((40, 40, 1199, 859), 60, fill=(0, 0, 0, 90))
        ImageDraw.Draw(shot).rounded_rectangle((120, 90, 1119, 789), 8, fill="#336699")
        for kind in ("photo", "demo", "phone", "screen"):
            with self.subTest(kind):
                self.run_it(kind, self.file(shot), "app")
                made = Image.open(max(self.made.iterdir(), key=lambda file: file.stat().st_mtime_ns))
                for x, y in ((made.width // 2, 1), (1, made.height // 2), (made.width // 2, made.height - 2)):     # the window fills the picture
                    self.assertLess(abs(made.getpixel((x, y))[2] - 0x99), 12, (x, y))
                self.assertGreater(min(made.getpixel((0, 0))), 0x33 - 12)                                       # and no corner is black

    def test_one_see_through_colour(self):
        """GIF and small PNG files mark one of their colours as see-through."""
        few = Image.new("P", (600, 600), 0)
        few.putpalette([0, 0, 0, 0x33, 0x66, 0x99])
        ImageDraw.Draw(few).rectangle((100, 100, 499, 499), fill=1)
        self.run_it("photo", self.file(few, transparency=0))
        made = Image.open(self.one())
        for spot in ((1, 1), (190, 1), (382, 382)):
            self.assertLess(abs(made.getpixel(spot)[2] - 0x99), 12, spot)

    def test_a_picture_with_few_colours(self):
        """GIF and small PNG files store a list of colours. They must become as smooth as every other picture."""
        few = Image.radial_gradient("L").resize((900, 900)).convert("RGB").quantize(64)
        made = []
        for picture in (few, few.convert("RGB")):
            self.run_it("photo", self.file(picture))
            made.append(self.one().read_bytes())
        self.assertEqual(*made)

    def test_a_picture_with_its_own_colour_rules(self):
        """Phones and Macs store how their colours are meant. Without these rules, all of them would look a little wrong.
        These rules here are extreme: what the file calls red is meant as blue."""
        rules = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
        places = {bytes(rules[at:at + 4]): at + 4 for at in range(132, 132 + 12 * rules[131], 12)}
        red, blue = (slice(places[name], places[name] + 8) for name in (b"rXYZ", b"bXYZ"))
        rules[red], rules[blue] = rules[blue], rules[red]
        for mode in ("RGB", "RGBA"):
            with self.subTest(mode):
                self.run_it("photo", self.file(Image.new(mode, (500, 500), "#ff0000"), icc_profile=bytes(rules)))
                made = Image.open(self.one())
                self.assertGreater(made.getpixel((190, 190))[2], 240)
                self.assertLess(made.getpixel((190, 190))[0], 15)
        for note, trouble in ((b"damaged", None), (bytes(rules), ImportError("The _imagingcms C module is not installed"))):       # not every Pillow has this part
            with self.subTest(trouble), mock.patch.object(ImageCms, "profileToProfile", side_effect=trouble, wraps=ImageCms.profileToProfile):
                self.run_it("photo", self.file(Image.new("RGB", (500, 500), "#ff0000"), icc_profile=note))
                self.assertGreater(Image.open(self.one()).getpixel((190, 190))[0], 240)


class Privacy(Pictures):
    def test_no_private_data_is_left(self):
        """The place, the time and the phone stand in most photos."""
        exif = Image.Exif()
        exif[0x010F] = "SecretPhone"
        exif.get_ifd(0x8825)[1] = "N"
        me = Image.new("RGB", (900, 900), "#336699")
        ImageDraw.Draw(me).ellipse((200, 200, 700, 700), fill="#ffcc99")
        photo = self.file(me, "me.jpg", exif=exif)
        self.assertIn(b"SecretPhone", open(photo, "rb").read())
        for kind in ("photo", "demo", "phone", "screen", "badge"):
            self.run_it(kind, photo, "app")
        self.assertEqual(len(list(self.made.iterdir())), 5)
        for file in self.made.iterdir():
            self.assertNotIn(b"SecretPhone", file.read_bytes(), file.name)
            self.assertFalse(Image.open(file).getexif(), file.name)


class Badges(Pictures):
    def test_a_badge_in_a_box(self):
        """The flat box around it goes, the badge stays."""
        badge = Image.new("RGB", (400, 300), "#ffffff")
        ImageDraw.Draw(badge).ellipse((100, 50, 300, 250), fill="#c74634")
        self.run_it("badge", self.file(badge), "aws-ai")
        made = Image.open(self.made / "aws-ai.png").convert("RGBA")
        self.assertAlmostEqual(made.width, 200, delta=2)
        self.assertAlmostEqual(made.height, 200, delta=2)
        self.assertEqual(made.getpixel((2, 2))[3], 0)
        self.assertGreater(made.getpixel((100, 100))[3], 250)

    def test_a_badge_without_a_box(self):
        badge = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
        ImageDraw.Draw(badge).ellipse((0, 0, 299, 299), fill="#ffffff")           # white, but not a box
        self.run_it("badge", self.file(badge), "white")
        made = Image.open(self.one()).convert("RGBA")
        self.assertEqual(made.getpixel((3, 3))[3], 0)
        self.assertGreater(made.getpixel((100, 100))[3], 250)

    def test_a_picture_of_one_colour(self):
        code, said = self.run_it("badge", self.file(Image.new("RGB", (100, 100), "#ffffff")), "empty")
        self.assertIn("empty", str(code))


class Answers(Pictures):
    def test_the_line_for_the_settings_works(self):
        line = self.run_it("photo", self.file(Image.new("RGB", (500, 500), "#336699")))[1].strip().splitlines()[-1]
        self.assertEqual(line, 'photo = "pictures/photo.jpg"')
        self.good(swap('photo = "pictures/photo.jpg"', line))

    def test_the_lines_for_a_demo_card_work(self):
        said = self.run_it("demo", self.file(Image.new("RGB", (1000, 700), "#336699")), "app")[1]
        said += self.run_it("phone", self.file(Image.new("RGB", (390, 800), "#336699")), "app")[1]
        lines = re.findall(r"(?m)^\w+ = .*$", said)
        self.assertEqual([line.split(" = ")[0] for line in lines], ["screen", "screen_words", "short", "big", "big_words", "screen_phone"])
        home = self.folder()
        self.set(art, "HOME", home)
        for pictures in (EXAMPLE / "pictures", self.made):
            shutil.copytree(pictures, home / "pictures", dirs_exist_ok=True)
        self.good(add(project(more='demo = "https://example.com/"\n' + "\n".join(lines))), "Screenshot: Write here what the screenshot shows.")

    def test_any_name_becomes_a_good_file_name(self):
        photo = self.file(Image.new("RGB", (500, 500), "#336699"))
        for name, file in (("My App", "my-app"), ("R&D/Lab", "r-d-lab"), ("../x", "x"), ("App v2.1", "app-v2-1"), ("oracle-oci", "oracle-oci"), ("சஃபாரி", "picture")):
            with self.subTest(name):
                code, said = self.run_it("demo", photo, name)
                self.assertEqual(code, 0)
                self.assertIn(f'screen = "pictures/live-{file}.jpg"', said)
                self.assertTrue((self.made / f"live-{file}.jpg").is_file())
                self.assertIsNone(form.file(f"pictures/live-{file}.jpg"))

    def test_wrong_words(self):
        photo = self.file(Image.new("RGB", (50, 50)))
        for words in ((), ("photo",), ("banana", photo, "x"), ("badge", photo), ("demo", photo)):
            with self.subTest(words):
                code, _ = self.run_it(*words)
                self.assertIn("prepare_picture.py photo", str(code))
        self.assertEqual(list(self.made.iterdir()), [])

    def test_in_a_terminal(self):
        done = subprocess.run([sys.executable, str(STUDIO / "prepare_picture.py"), "photo", "none.jpg"], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (1, "There is no file none.jpg.\n"))

    def test_a_file_that_cannot_be_read(self):
        home = self.folder()
        (home / "notes.txt").write_text("hello")
        (home / "IMG_1.HEIC").write_bytes(b"\0\0\0\x18ftypheic" + b"\0" * 50)
        for name, words in (("notes.txt", "not a picture"), ("IMG_1.HEIC", "JPG"), ("none.jpg", "no file")):
            with self.subTest(name):
                code, _ = self.run_it("photo", str(home / name))
                self.assertIn(words, str(code))


class WithoutPillow(Case):
    def test_it_says_what_to_install(self):
        without = "import runpy, sys; sys.modules['PIL'] = None; runpy.run_path(sys.argv[1], run_name='__main__')"
        done = subprocess.run([sys.executable, "-c", without, str(STUDIO / "prepare_picture.py")], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (1, "Please run this first:  python3 -m pip install pillow\n"))
