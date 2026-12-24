"""refresh.py: the robot's morning tour. A pretend internet gives the answers, in the same form as the real sites."""
import datetime
import http.client
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

import check
import refresh
from common import EXAMPLE, PAGE, STUDIO, Case, add, choose, featured, project, quiet, settings, swap
from studio import art, letters, room

try:
    import prepare_picture
    from PIL import Image
except (ImportError, SystemExit):
    prepare_picture = None

ME = settings()["me"]["github"]
PHOTO = f"https://github.com/{ME}.png?size=460"
REPOS = f"https://api.github.com/users/{ME}/repos?per_page=100&sort=pushed"
FORECAST = settings()["auto"]["forecast"]
DEMOS = [p["demo"] for p in settings()["projects"] if p.get("demo")]


class Internet:
    """Unknown pages are 404. A tuple gives another answer each time."""

    def __init__(self):
        self.pages, self.asked = {}, []

    def __call__(self, request, timeout=None):
        assert timeout, "without a limit a silent site would stop the robot"
        self.asked.append(request)
        answer = self.pages.get(request.full_url, 404)
        if isinstance(answer, tuple):
            answer, self.pages[request.full_url] = answer[0], answer[1:] or answer
        if isinstance(answer, int):
            raise urllib.error.HTTPError(request.full_url, answer, "no", {}, io.BytesIO(b"no"))
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(answer if isinstance(answer, bytes) else json.dumps(answer).encode())

    def urls(self):
        return [request.full_url for request in self.asked]


def repo(name, private=False):
    return dict(id=1, name=name, full_name=f"{ME}/{name}", private=private, owner=dict(login=ME), fork=False, default_branch="main")


def commits_of(name):
    return f"https://api.github.com/repos/{ME}/{name}/commits?author={ME}&per_page=100"


def commit(message, when="2027-01-02T10:00:00Z"):
    who = dict(name="Sam", email=f"{ME}@users.noreply.github.com", date=when)
    return dict(sha="0" * 40, commit=dict(author=who, committer=who, message=message), author=dict(login=ME), parents=[])


def forecasts(week="2027-01-04", cases=1.5):
    return dict(weeks_ahead=1, based_on_week="2026-12-28", forecast_week_starting=week, data_last_week="2026-12-28", data_age_weeks=0, stale=False,
                warning=None, model_version="v1", areas=[dict(district=area, cases_that_week=3, forecast_cases=cases) for area in sorted(room.AREAS)])


SIX = ["feat: add a map", "docs: add a guide", "test: add a test", "fix: round late", "ci: add a check", "build: pin versions"]


def a_photo(size=(460, 460), colour="#336699", form="JPEG", **more):
    data = io.BytesIO()
    Image.new("RGB", size, colour).save(data, form, **more)
    return data.getvalue()


class Robot(Case):
    def setUp(self):
        super().setUp()
        self.net = Internet()
        self.set(refresh.urllib.request, "urlopen", self.net)
        self.waited = []
        self.set(refresh.time, "sleep", self.waited.append)
        self.news = {}
        self.enterContext(quiet())
        self.today(datetime.date(2027, 1, 4))                       # a Monday

    def today(self, day):
        self.now = day
        self.set(refresh, "date", type("Day", (datetime.date,), {"today": classmethod(lambda cls: day)}))

    def tomorrow(self):
        self.today(self.now + datetime.timedelta(days=1))


class Fetch(Robot):
    def test_a_page(self):
        self.net.pages["https://example.com/"] = b"hello"
        self.assertEqual(refresh.fetch("https://example.com/"), b"hello")

    def test_a_site_that_answers_at_the_third_try(self):
        self.net.pages["https://example.com/"] = (502, urllib.error.URLError("no way"), b"hello")
        self.assertEqual(refresh.fetch("https://example.com/"), b"hello")
        self.assertLess(sum(self.waited), 60)                       # GitHub is asked for eight projects, so this must not take long

    def test_a_site_that_does_not_answer(self):
        """Every way to fail means the same: no news."""
        for trouble in (500, 503, 429, urllib.error.URLError("no way"), TimeoutError(), ConnectionResetError(), http.client.IncompleteRead(b"half"), http.client.RemoteDisconnected()):
            with self.subTest(trouble):
                self.net.asked.clear()
                self.net.pages["https://example.com/"] = trouble
                self.assertIsNone(refresh.fetch("https://example.com/"))
                self.assertEqual(len(self.net.asked), 3)

    def test_an_answer_that_will_not_change(self):
        """A page that does not exist, or an empty repository. Waiting would not help."""
        for code in (400, 401, 403, 404, 409, 410, 422):
            with self.subTest(code):
                self.net.asked.clear()
                self.waited.clear()
                self.net.pages["https://example.com/"] = code
                self.assertIsNone(refresh.fetch("https://example.com/"))
                self.assertEqual((len(self.net.asked), sum(self.waited)), (1, 0))

    def test_the_key_goes_only_to_github(self):
        with mock.patch.dict(os.environ, GITHUB_TOKEN="secret-key"):
            for url in ("https://api.github.com/users/x", "https://github.com/x.png", "https://example.com/", "https://api.github.com.example.com/"):
                refresh.fetch(url)
                self.assertEqual("secret-key" in str(self.net.asked[-1].headers), url == "https://api.github.com/users/x", url)

    def test_an_answer_that_is_no_data(self):
        self.net.pages["https://example.com/"] = b"<html>Service starting</html>"
        self.assertIsNone(refresh.data("https://example.com/"))


@unittest.skipUnless(prepare_picture, "needs Pillow")
class Photo(Robot):
    def setUp(self):
        super().setUp()
        self.set(prepare_picture, "PICTURES", self.folder())
        self.file = prepare_picture.PICTURES / "photo.jpg"

    def test_a_new_photo(self):
        self.net.pages[PHOTO] = a_photo()
        self.assertTrue(refresh.photo(ME, self.news))
        self.assertEqual(art.photo_size(self.file.read_bytes()), (384, 384))
        first = self.file.read_bytes()
        self.assertFalse(refresh.photo(ME, self.news))              # the same photo the next morning
        self.net.pages[PHOTO] = a_photo(colour="#996633")
        self.assertTrue(refresh.photo(ME, self.news))
        self.assertNotEqual(self.file.read_bytes(), first)

    def test_the_small_photo_passes_the_checks(self):
        noise = Image.effect_noise((460, 460), 120).convert("RGB")  # the hardest picture to store
        data = io.BytesIO()
        noise.save(data, "PNG")
        self.net.pages[PHOTO] = data.getvalue()
        self.assertTrue(refresh.photo(ME, self.news))
        self.assertLess(self.file.stat().st_size, 150 * 1024)

    def test_private_data_is_removed(self):
        exif = Image.Exif()
        exif[0x010F] = "MyPhone"
        self.net.pages[PHOTO] = a_photo(exif=exif)
        self.assertIn(b"MyPhone", self.net.pages[PHOTO])
        refresh.photo(ME, self.news)
        self.assertNotIn(b"MyPhone", self.file.read_bytes())

    def test_anything_else_keeps_the_old_photo(self):
        for answer in (404, b"", b"<html>", b"GIF89a....", b"\xff\xd8\xff but broken", a_photo()[:300]):
            with self.subTest(answer[:20] if isinstance(answer, bytes) else answer):
                self.net.pages[PHOTO] = answer
                self.assertFalse(refresh.photo(ME, self.news))
                self.assertEqual((self.news, self.file.exists()), ({}, False))

    def test_any_trouble_with_the_photo(self):
        """A tool can fail in its own way, for example a Pillow that lacks a part. The tour goes on, and the log says why."""
        self.net.pages[PHOTO] = a_photo()
        for trouble in (ImportError("The _imagingcms C module is not installed"), struct.error("unpack requires 2 bytes"), MemoryError()):
            with self.subTest(trouble), mock.patch.object(prepare_picture, "photo", side_effect=trouble), quiet() as said:
                self.assertFalse(refresh.photo(ME, self.news))
                self.assertEqual(self.news, {})
                self.assertIn(type(trouble).__name__, said.getvalue())


class NoPillow(Robot):
    def test_the_other_news_still_arrive(self):
        """Without Pillow the photo has to wait, and nothing else."""
        self.net.pages[PHOTO] = b"\xff\xd8\xff a new photo"
        with mock.patch.dict(sys.modules, {"PIL": None}), quiet() as said:
            sys.modules.pop("prepare_picture", None)
            self.assertFalse(refresh.photo(ME, self.news))
        self.assertEqual(self.news, {})
        self.assertIn("pip install pillow", said.getvalue())


class Commits(Robot):
    def found(self, *messages, **repos):
        """The messages on the screen, when the repository "app" has these ones."""
        self.net.pages[REPOS] = [repo("app")]
        self.net.pages[commits_of("app")] = [commit(m, f"2027-01-02T10:{59 - n:02}:00Z") for n, m in enumerate(messages)]
        self.news = {}
        return self.news.get("commits") if not refresh.commits(ME, self.news) else self.news["commits"]

    def test_the_newest_ones(self):
        self.assertEqual(self.found(*SIX), SIX)
        self.assertFalse(refresh.commits(ME, self.news))            # the same ones a week later

    def test_only_the_first_line(self):
        self.assertEqual(self.found("feat: add a map\n\nA long explanation.\nMore.", *SIX[1:]), SIX)

    def test_what_stays_off_the_wall(self):
        for message in ("wip", "feat: wip map", "fix: typo in readme", "Merge branch 'main'", "Update README.md", "feat:", "feat: ", "Feat: add", "feature: add",
                        "feat: " + "x" * 60, "feat: add 🚀", "", "\n\n", "   ", "chore: release v1.7.0 (#29)", "docs: write release notes", "build: bump numpy"):
            with self.subTest(message):
                self.assertEqual(self.found(message, *SIX), SIX)

    def test_all_ways_to_write_a_type(self):
        for message in ("feat(api): add x", "fix!: drop y", "refactor(a/b)!: move z", "perf: faster", "chore: tidy"):
            with self.subTest(message):
                self.assertEqual(self.found(message, *SIX)[0], message)

    def test_the_same_message_twice(self):
        self.assertEqual(self.found(SIX[0], *SIX), SIX)

    def test_not_enough_messages(self):
        self.assertIsNone(self.found(*SIX[:5]))
        self.assertIsNone(self.found(*(f"feat: a message of thirty-six letter{n}" for n in range(9))))       # the phone needs 3 short ones

    def test_at_most_nine_with_short_ones_among_them(self):
        long = [f"feat: a message of thirty-six letter{n}" for n in range(9)]
        chosen = self.found(*long, *SIX)
        self.assertEqual(len(chosen), 9)
        self.assertEqual(sum(room.fits(m, wide=False) for m in chosen), 4)
        self.assertEqual(chosen[:5], long[:5])                      # the newest stay on top

    def test_long_messages_become_short(self):
        """Only the main part of the sentence stays."""
        for message, words in {
            "feat: add a map (#12)": "feat: add a map",
            "feat: redeploy automatically when the source publishes new data (#28)": "feat: redeploy automatically",
            "fix: turn off early stopping so training is deterministic": "fix: turn off early stopping",
            "fix: scale inside each CV fold and choose the best model by CV accuracy": "fix: scale inside each CV fold",
            "feat: add web form and result pages for non-developers": "feat: add web form and result pages",
            "test: check the page before a visitor opens it with a phone": "test: check the page",
            "fix: keep the old map when offline while the server starts": "fix: keep the old map when offline",
        }.items():
            with self.subTest(message):
                self.assertEqual(self.found(message, *SIX)[0], words)

    def test_messages_without_a_good_place_to_cut(self):
        """Half a sentence would look like a mistake, so they stay off the wall."""
        for message in ("feat: add engineering tasks to EU and Sri Lanka rules", "feat: record data, code and environment provenance for every model",
                        "feat: add the legal-text corpus built from official PDFs", "fix: treat a week with a missing daily value as missing",
                        "fix: move the numbers in the table to the first page", "fix: wait for the server that answers late every morning"):
            with self.subTest(message):
                self.assertEqual(self.found(message, *SIX), SIX)

    def test_work_comes_before_notes(self):
        """Documents and chores only fill up the screen."""
        notes = [f"{kind}: note {n}" for n in range(9) for kind in ("docs", "chore")]
        chosen = self.found(*notes, *SIX)
        self.assertEqual([m for m in chosen if m in SIX and "docs" not in m], [m for m in SIX if "docs" not in m])
        self.assertEqual(chosen[:4], ["docs: note 0", "chore: note 0", "docs: note 1", "chore: note 1"])
        self.assertEqual(len(chosen), 9)

    def test_projects_and_kinds_take_turns(self):
        """One busy project does not fill the whole screen, and neither does one kind of work."""
        def many(name, month, number, *kinds):
            return [commit(f"{kind}: {name} {n}", f"{month}-{29 - n:02}T{20 - hour}:00:00Z") for n in range(number) for hour, kind in enumerate(kinds)]
        self.net.pages[REPOS] = [repo("busy"), repo("calm"), repo("old")]
        self.net.pages[commits_of("busy")] = many("busy", "2027-01", 20, "test", "feat", "fix")
        self.net.pages[commits_of("calm")] = many("calm", "2026-12", 5, "build", "feat")
        self.net.pages[commits_of("old")] = many("old", "2026-11", 1, "docs", "feat")
        self.assertTrue(refresh.commits(ME, self.news))
        self.assertEqual(self.news["commits"], ["test: busy 0", "feat: busy 0", "fix: busy 0", "feat: busy 1",
                                                "build: calm 0", "feat: calm 0", "build: calm 1", "feat: calm 1", "feat: old 0"])

    def test_which_repositories(self):
        names = [f"r{n}" for n in range(12)]
        self.net.pages[REPOS] = [repo("secret", private=True), repo(ME), *map(repo, names)]
        for n, name in enumerate(names):
            self.net.pages[commits_of(name)] = [commit(f"feat: idea {n}", f"2027-01-{n + 1:02}T10:00:00Z")]
        self.net.pages[commits_of("r3")] = 409                      # an empty repository
        refresh.commits(ME, self.news)
        self.assertEqual(self.news["commits"], [f"feat: idea {n}" for n in (7, 6, 5, 4, 2, 1, 0)])
        asked = " ".join(self.net.urls())
        self.assertNotIn("secret", asked)
        self.assertNotIn(f"/{ME}/{ME}/", asked)

    def test_strange_answers(self):
        for answer in ({"message": "API rate limit exceeded"}, [], None, "words", [{"name": "app"}], [None]):
            with self.subTest(answer):
                self.net.pages[REPOS] = answer if answer is not None else b"null"
                self.assertFalse(refresh.commits(ME, self.news))
        for answer in ({"message": "Git Repository is empty."}, [{}], [{"commit": {}}], [{"commit": {"message": None, "author": None}}]):
            with self.subTest(answer):
                self.net.pages.update({REPOS: [repo("app")], commits_of("app"): answer})
                self.assertFalse(refresh.commits(ME, self.news))
        self.assertEqual(self.news, {})


class Forecast(Robot):
    def test_a_new_one(self):
        self.net.pages[FORECAST] = forecasts()
        self.assertTrue(refresh.forecast(FORECAST, self.news))
        self.assertEqual(self.news["forecast"]["week"], "4 Jan 2027")
        self.assertEqual(self.news["forecast"]["cases"], dict.fromkeys(sorted(room.AREAS), 1.5))
        self.assertFalse(refresh.forecast(FORECAST, self.news))
        self.net.pages[FORECAST] = forecasts("2027-01-11")
        self.assertTrue(refresh.forecast(FORECAST, self.news))

    def test_a_server_that_sleeps(self):
        """It answers 503 until it is awake, or 429 when it was asked too often. It gets some minutes, and no quick second request."""
        self.net.pages[FORECAST] = (503, 429, urllib.error.URLError("no way"), 502, forecasts())
        self.assertTrue(refresh.forecast(FORECAST, self.news))
        self.assertEqual(self.waited, list(check.WAKE))

    def test_strange_answers(self):
        """The old map stays until a complete forecast arrives."""
        def without(change):
            answer = forecasts()
            change(answer)
            return answer
        wrong = {
            "nothing": b"null", "a list": [], "an error": {"detail": "Internal Server Error"}, "no areas": {"areas": None},
            "an area less": without(lambda a: a["areas"].pop()),
            "another area": without(lambda a: a["areas"][0].update(district="Atlantis")),
            "no date": without(lambda a: a.pop("forecast_week_starting")),
            "a strange date": without(lambda a: a.update(forecast_week_starting="soon")),
            **{f"cases {cases}": forecasts(cases=cases) for cases in (None, "12", -1, float("nan"), float("inf"), True)}, "a number without end": forecasts(cases=10 ** 400), "more than a city can have": forecasts(cases=100_000),
        }
        for name, answer in wrong.items():
            with self.subTest(name):
                self.net.pages[FORECAST] = answer
                self.assertFalse(refresh.forecast(FORECAST, self.news))
                self.assertEqual(self.news, {})


class Demos(Robot):
    def setUp(self):
        super().setUp()
        self.codes = {"https://github.com/" + ME: "200"}
        self.asked = []
        self.set(check, "code", lambda url: self.asked.append(url) or self.codes.get(url, "200"))
        self.projects = [dict(name="App", demo="https://app.example.com/"), dict(name="Tool"), dict(name="Map", demo="https://map.example.com/")]

    def day(self, **codes):
        """The tour of the next day."""
        self.tomorrow()
        return self.again(**codes)

    def again(self, **codes):
        """One more tour on the same day, for example when I start it by hand."""
        self.codes.update({f"https://{name}.example.com/": code for name, code in codes.items()})
        return refresh.demos(ME, self.projects, self.news)

    def test_all_is_well(self):
        self.assertEqual(self.day(), (False, []))
        self.assertEqual(self.asked.count("https://app.example.com/"), 1)

    def test_sleeping_demos_wake_up_together(self):
        """Every round asks only the ones that still sleep, and nobody is asked twice in a minute."""
        app, page = ("https://app.example.com/", "https://map.example.com/")
        answers = {app: ["503", "502", "200"], page: ["503", "200"]}
        self.set(check, "code", lambda url: self.asked.append(url) or answers[url].pop(0))
        self.assertEqual(self.day(), (False, []))
        self.assertEqual((self.news["missed"], self.asked, self.waited), ({}, [app, page, app, page, app], list(check.WAKE[:3])))

    def test_one_bad_day_changes_nothing_on_the_page(self):
        self.assertEqual(self.day(app="502"), (True, []))
        self.assertEqual(self.news["gone"], [])
        self.assertEqual(self.day(app="200"), (True, []))
        self.assertEqual(self.day(app="502"), (True, []))           # counting starts again
        self.assertEqual(self.news["gone"], [])

    def test_two_bad_days(self):
        self.day(app="502")
        self.assertEqual(self.day(), (True, ["App"]))               # one email
        self.assertEqual(self.news["gone"], ["https://app.example.com/"])
        self.assertEqual(self.day(), (False, []))                   # and not one every morning
        self.assertEqual(self.day(app="200"), (True, []))
        self.assertEqual(self.news["gone"], [])

    def test_two_tours_on_one_day(self):
        """An hour without an answer is not two days."""
        self.day(app="502")
        for _ in range(3):
            self.assertEqual(self.again(), (False, []))
        self.assertEqual(self.news["gone"], [])
        self.assertEqual(self.day(), (True, ["App"]))

    def test_a_day_without_a_tour(self):
        """GitHub leaves one out when it is very busy."""
        self.day(app="502")
        self.tomorrow()
        self.assertEqual(self.day(), (True, ["App"]))

    def test_which_answers_count(self):
        for code in ("404", "410", "500", "502", "503", "000", ""):
            with self.subTest(code):
                self.news = {}
                self.day(app=code)
                self.assertEqual(self.news["missed"], {"https://app.example.com/": f"{self.now}"})
        for code in ("200", "204", "403", "429"):
            with self.subTest(code):
                self.news = {}
                self.day(app=code)
                self.assertEqual(self.news["missed"], {})

    def test_a_new_address_starts_from_zero(self):
        self.day(app="502")
        self.day()
        self.projects[0]["demo"] = "https://new.example.com/"
        self.day(new="502")
        self.assertEqual((self.news["gone"], self.news["missed"]), ([], {"https://new.example.com/": f"{self.now}"}))

    def test_when_my_own_connection_is_down(self):
        """If not even GitHub answers, the demos are not the problem."""
        self.codes["https://github.com/" + ME] = "000"
        for _ in range(3):
            self.assertEqual(self.day(app="000", map="000"), (False, []))
        self.assertEqual(self.news.get("gone", []), [])


class Tour(Robot):
    """The whole morning, from the first step to a finished page."""

    def setUp(self):
        super().setUp()
        self.home = self.folder()
        self.set(check, "AUTO", self.home / "auto.json")
        self.codes = {}
        self.set(check, "code", lambda url: self.codes.get(url, "200"))
        self.net.pages.update({REPOS: [repo("app")], commits_of("app"): [commit(m, f"2027-01-02T10:{59 - n:02}:00Z") for n, m in enumerate(SIX)], FORECAST: forecasts()})
        if prepare_picture:
            self.set(prepare_picture, "PICTURES", self.home)

    def use(self, text):
        file = self.home / "profile.toml"
        file.write_text(text, encoding="utf-8")
        self.set(check, "SOURCE", file)

    def go(self):
        """Returns what the next steps of the workflow read, and what stands in the log."""
        out = self.home / "out"
        out.unlink(missing_ok=True)
        with mock.patch.dict(os.environ, GITHUB_OUTPUT=str(out), GITHUB_TOKEN="secret-key"), redirect_stdout(io.StringIO()) as said:
            refresh.main()
        self.said = said.getvalue()
        return dict(line.split("=", 1) for line in out.read_text(encoding="utf-8").splitlines())

    def found(self):
        return json.loads(check.AUTO.read_text(encoding="utf-8"))

    def test_the_first_morning(self):
        self.assertEqual(self.go(), dict(news="commit messages, forecast", lost=""))
        self.assertEqual(self.said, "New: commit messages, forecast.\n")
        self.assertEqual((self.found()["commits"], self.found()["forecast"]["week"]), (SIX, "4 Jan 2027"))
        d, pictures, text, problems = check.run()
        self.assertEqual(problems, [])
        self.assertEqual(d["room"]["commits"], SIX)
        self.assertIn("week of 4 Jan 2027", text)

    @unittest.skipUnless(prepare_picture, "needs Pillow")
    def test_a_new_photo(self):
        self.net.pages[PHOTO] = a_photo()
        self.assertEqual(self.go()["news"], "photo, commit messages, forecast")

    def test_a_morning_without_news(self):
        self.go()
        before = check.AUTO.read_bytes()
        self.assertEqual(self.go(), dict(news="", lost=""))
        self.assertEqual((self.said, check.AUTO.read_bytes()), ("Nothing new.\n", before))

    def test_commits_change_only_on_mondays(self):
        self.go()
        self.net.pages[commits_of("app")].insert(0, commit("feat: a new idea", "2027-01-03T10:00:00Z"))
        self.today(datetime.date(2027, 1, 5))
        self.assertEqual(self.go()["news"], "")
        self.today(datetime.date(2027, 1, 11))
        self.assertEqual(self.go()["news"], "commit messages")
        self.assertEqual(self.found()["commits"][0], "feat: a new idea")

    def test_a_monday_without_a_tour(self):
        """GitHub leaves one out when it is very busy. Then the next tour brings the messages, and still only one change a week."""
        self.go()
        for day, message, news in ((12, "feat: a new idea", "commit messages"), (13, "feat: one more idea", ""), (18, "feat: a third idea", "commit messages")):
            self.net.pages[commits_of("app")].insert(0, commit(message, f"2027-01-{day}T00:00:00Z"))
            self.today(datetime.date(2027, 1, day))
            self.assertEqual(self.go()["news"], news, day)
        self.assertEqual(self.found()["commits"][0], "feat: a third idea")

    def test_nobody_answers(self):
        """The old facts stay."""
        self.go()
        before = self.found()
        self.net.pages.clear()
        self.assertEqual(self.go()["news"], "")
        self.assertEqual(self.found(), before)

    def test_a_demo_goes_and_comes_back(self):
        page = lambda: check.run()[2]
        everything = page()
        for gone in (DEMOS[:1], DEMOS[1:], DEMOS):
            with self.subTest(len(gone)):
                self.codes = dict.fromkeys(gone, "502")
                self.assertEqual(self.go()["lost"], "")
                self.assertTrue(all(url in page() for url in DEMOS))
                self.tomorrow()
                self.assertEqual(len(self.go()["lost"].split(", ")), len(gone))
                self.assertIn("::error::These demos have not answered for two days", self.said)
                self.assertEqual([url for url in DEMOS if url in page()], [url for url in DEMOS if url not in gone])
                self.assertEqual(check.run()[3], [])
                self.codes = {}
                self.go()
                self.assertTrue(all(url in page() for url in DEMOS))
        self.assertEqual(re.sub("week of [^:]+: highest.*?\\. ", "", everything).count("Live demo"), re.sub("week of [^:]+: highest.*?\\. ", "", page()).count("Live demo"))

    def test_everything_switched_off(self):
        self.use(PAGE.replace("photo = true", "photo = false").replace("commits = true", "commits = false").replace("demos = true", "demos = false")
                 .replace(f'forecast = "{FORECAST}"', "forecast = false"))
        self.set(check, "code", lambda url: self.net.asked.append(url) or "502")
        for _ in range(2):
            self.assertEqual(self.go(), dict(news="", lost=""))
        self.assertEqual((self.net.asked, check.AUTO.exists()), ([], False))

    def test_switched_off_after_the_first_morning(self):
        """My own words come back at once."""
        self.go()
        self.use(PAGE.replace("commits = true", "commits = false").replace(f'forecast = "{FORECAST}"', "forecast = false"))
        d, _, text, problems = check.run()
        self.assertEqual(problems, [])
        self.assertEqual(d["room"]["commits"], settings()["room"]["commits"])
        self.assertIn(settings()["map"]["title"], text)

    def test_the_forecast_comes_after_the_demos(self):
        """The tour of the demos wakes my server up, so the forecast does not find it asleep. A second request at the same moment would only annoy it."""
        order = []
        self.set(check, "code", lambda url: order.append(url) or "200")
        self.set(refresh.urllib.request, "urlopen", lambda request, timeout: order.append(request.full_url) or self.net(request, timeout))
        self.go()
        self.assertLess(max(order.index(url) for url in DEMOS), order.index(FORECAST))

    def test_a_damaged_file(self):
        """Git writes such lines when two changes meet. The page builds without the news, and the next tour writes a new file."""
        for damage in (*(json.dumps(dict(forecast=dict(week=week, cases=settings()["map"]["cases"]))) for week in ("soon", "\\1", "4 Jan 2027 \\g<9>", "")),
                       "<<<<<<< HEAD\n{}\n=======\n", "", "[1, 2]", '{"commits": 5}', '{"commits": ["no type"], "forecast": {"week": 3}}',
                       '{"gone": "x", "missed": [], "photo": 1}', '{"missed": {"https://a.example.com/": "yesterday"}}', '{"missed": {"https://a.example.com/": 1}}'):
            with self.subTest(damage):
                check.AUTO.write_text(damage, encoding="utf-8")
                d, _, _, problems = check.run()
                self.assertEqual(problems, [])
                self.assertEqual(d["room"]["commits"], settings()["room"]["commits"])
                self.go()
                self.assertEqual(self.found()["commits"], SIX)
                self.assertEqual(check.run()[3], [])

    def test_a_damaged_day(self):
        """It must not make a demo leave after its first bad morning."""
        check.AUTO.write_text(json.dumps(dict(missed={DEMOS[0]: "0"})), encoding="utf-8")
        self.codes = {DEMOS[0]: "502"}
        self.assertEqual(self.go()["lost"], "")
        self.assertEqual(self.found()["missed"], {DEMOS[0]: "2027-01-04"})

    def test_wrong_settings(self):
        """The log says what is wrong, in the same words as the build."""
        self.use(swap('github = "octocat"\n', ""))
        with self.assertRaises(SystemExit) as stop:
            self.go()
        self.assertIn("github", str(stop.exception.code))
        self.assertEqual(self.net.asked, [])

    def test_the_key_is_never_written_down(self):
        self.go()
        self.assertNotIn("secret-key", self.said + check.AUTO.read_text(encoding="utf-8"))

    def test_the_command_without_internet(self):
        """python3 profile-studio/refresh.py"""
        shutil.copytree(STUDIO, self.home / "studio-copy", ignore=shutil.ignore_patterns("__pycache__", "looks", "*.html", "cases", "auto.json"))
        shutil.copy(EXAMPLE / "profile.toml", self.home / "studio-copy")
        nobody = dict.fromkeys(("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"), "http://127.0.0.1:9")
        quick = "import runpy, time; time.sleep = lambda s: None; runpy.run_path('refresh.py', run_name='__main__')"
        done = subprocess.run([sys.executable, "-c", quick], cwd=self.home / "studio-copy", capture_output=True, text=True,
                              env={**os.environ, **nobody, "no_proxy": "", "NO_PROXY": "", "GITHUB_OUTPUT": "", "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual((done.returncode, done.stdout.splitlines()[-1]), (0, "Nothing new."), done.stderr)
        self.assertFalse((self.home / "studio-copy/auto.json").exists())

    def test_on_a_computer_without_github(self):
        with mock.patch.dict(os.environ), redirect_stdout(io.StringIO()):
            os.environ.pop("GITHUB_OUTPUT", None)
            refresh.main()
        self.assertTrue(check.AUTO.exists())


class NewsOnThePage(Case):
    def test_the_other_test_cases_do_not_depend_on_the_news(self):
        """After the robot's first morning auto.json exists. It must not change what the test cases say."""
        news = self.folder() / "auto.json"
        news.write_text(json.dumps(dict(commits=SIX, forecast=dict(week="4 Jan 2027", cases=dict.fromkeys(room.AREAS, 2.0)))), encoding="utf-8")
        self.set(check, "AUTO", news)
        self.assertEqual(check.run()[0]["room"]["commits"], SIX)
        self.assertEqual(self.built(PAGE)[0]["room"]["commits"], settings()["room"]["commits"])

    def test_a_neighbour_of_a_demo_that_is_gone(self):
        """Its address starts with the same letters, but it is another app."""
        two = add(project("App One", link="one", more='demo = "https://me.example.com/app{0}"\ndocs = "https://me.example.com/app/docs"')
                  + project("App Two", link="two", more='demo = "https://me.example.com/app-two/"'))
        for end in ("", "/"):
            with self.subTest(end):
                text = self.good(two.replace("{0}", end), '"https://me.example.com/app-two/"', news=dict(gone=[f"https://me.example.com/app{end}"]))[1]
                self.assertNotIn("https://me.example.com/app" + end + '"', text)
                self.assertNotIn("https://me.example.com/app/docs", text)

    def test_when_all_buttons_of_the_big_card_are_gone(self):
        """A button that leads nowhere is worse than none. The card itself still opens the code."""
        page = featured('link = "https://example.com", main = true', 'link = "https://rules.example.com/start", main = true')
        _, text = self.good(page, news=dict(gone=["https://rules.example.com/"]))
        self.assertNotIn("rules.example.com", text)
        self.assertNotIn('<div align="center"></div>', text)
        self.assertIn('<a href="https://github.com/octocat/rule-finder"><picture>', text)

    def test_no_live_demo_is_left(self):
        """My demos share the free hours of one company. When these run out, all of them stop on the same day."""
        text = self.good(PAGE, "Fever: 12%", "People: 4", news=dict(gone=DEMOS))[1]
        self.assertNotIn("Live demo", text)
        number = PAGE[PAGE.index("[[results]]"):PAGE.index("[featured]")]
        self.good(PAGE.replace(number, '[[results]]\nvalue = "demos"\nname = "Live demos"\nnote = "open them in your browser"\n\n'), news=dict(gone=DEMOS))

    def test_a_mistake_is_reported_while_a_demo_is_gone(self):
        page = add(project(more='screen = "pictures/photo.jpg"\nscreen_words = "The start page."\nshort = "One line"\nbig = "Maps"\nbig_words = "for everybody"'))
        for news in ({}, dict(gone=DEMOS[:1])):
            with self.subTest(news):
                self.assertIn("a screenshot but no demo", " ".join(self.built(page, news)[3]))

    def test_only_the_date_in_the_title_changes(self):
        page = swap("Example forecast, week of 17 Aug 2026", "Forecast (week of 17 Aug 2026)")
        self.good(page, "Forecast (week of 4 Jan 2027): highest", news=dict(forecast=dict(week="4 Jan 2027", cases=settings()["map"]["cases"])))

    def test_every_number_fits_on_every_tile(self):
        """The robot brings these numbers, and nobody is there to make one of them shorter."""
        numbers = (0, 8, 88, 444, 888, 999.4, 999.5, 1100, 2400, 4400, 8800, 9949, 9950, 44_444, 88_888, 99_999)
        for font in letters.FONTS:
            for first in range(0, len(numbers), 3):
                with self.subTest(font=font, first=first):
                    cases = {area: numbers[(first + n) % len(numbers)] for n, area in enumerate(room.AREAS)}
                    self.good(choose(font=font), news=dict(forecast=dict(week="4 Jan 2027", cases=cases)))

    def test_a_terrible_week_still_fits_on_the_map(self):
        cases = dict.fromkeys(room.AREAS, 0) | {"Colombo": 12345.6, "Gampaha": 999.6, "Kandy": 1234, "Galle": 999.4, "Matara": 9949, "Kegalle": 9950}
        pictures, _ = self.good(None, "highest in Colombo (12346) and Kegalle (9950)", news=dict(forecast=dict(week="4 Jan 2027", cases=cases)))
        shown = [w[4] for w in pictures["fever-forecast-day"][0].words]
        for area, number in (("COL", "12k"), ("GAM", "1.0k"), ("KAN", "1.2k"), ("GAL", "999"), ("MTR", "9.9k"), ("KEG", "10k")):
            self.assertEqual(shown[shown.index(area) + 1], number, area)

