"""The link check: which links count as broken? A small web site on this computer gives the answers."""
import http.server
import threading

import check
from common import Case, quiet


class Site(Case):
    def setUp(self):
        super().setUp()
        self.codes, self.asked = {}, []
        case = self

        class Page(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                case.asked.append(self.path)
                codes = case.codes.get(self.path, 404)
                code = codes if isinstance(codes, int) else codes.pop(0) if len(codes) > 1 else codes[0]
                self.send_response(code)
                if code == 302:
                    self.send_header("Location", "/fine")
                self.end_headers()

            def log_message(self, *_):
                pass

        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
        threading.Thread(target=site.serve_forever, daemon=True).start()
        self.addCleanup(site.server_close)
        self.addCleanup(site.shutdown)
        self.home = f"http://127.0.0.1:{site.server_port}"
        self.waited = []
        self.set(check.time, "sleep", self.waited.append)
        self.set(check, "web", lambda address: address.startswith("http"))       # this little site speaks http only


class OnePage(Site):
    def answer(self, path):
        return check.answers([self.home + path])[self.home + path]

    def test_a_page_that_works(self):
        self.codes = {"/fine": 200, "/moved": 302}
        self.assertEqual(self.answer("/fine"), "200")
        self.assertEqual(self.answer("/moved"), "200")
        self.assertEqual(self.waited, [0, 0])               # no need to wait

    def test_a_page_that_is_not_there(self):
        self.assertEqual(self.answer("/nothing"), "404")
        self.assertEqual(len(self.asked), 1)                # asking again would not help

    def test_a_demo_that_sleeps(self):
        """My free server shows a waiting page with the code 503 until it is awake. That can take some minutes."""
        self.codes = {"/demo": [503] * (len(check.WAKE) - 1) + [200]}
        self.assertEqual(self.answer("/demo"), "200")
        self.assertEqual(self.waited, list(check.WAKE))
        self.assertGreaterEqual(sum(check.WAKE), 600)       # Ceylon Trails alone needs three minutes, measured on 24 Dec 2026
        self.assertGreaterEqual(min(check.WAKE[1:]), 60)    # after many requests in a short time, Render refuses to wake a server

    def test_a_demo_that_does_not_wake_up(self):
        self.codes = {"/demo": 503}
        self.assertEqual(self.answer("/demo"), "503")
        self.assertEqual(len(self.asked), len(check.WAKE))

    def test_nobody_answers(self):
        self.assertEqual(check.answers(["http://127.0.0.1:9/"]), {"http://127.0.0.1:9/": "000"})


class AllLinks(Site):
    def broken(self, *paths, mine=()):
        d = {"projects": [{"name": "App", "demo": self.home + path} for path in mine], "featured": {"buttons": []}}
        with quiet() as said:
            found = check.links(d, "".join(f'<a href="{self.home}{path}">' for path in (*paths, *mine)) + '<a href="mailto:a@b.lk">')
        self.said = said.getvalue()
        return [url.removeprefix(self.home) for url in found]

    def test_other_sites(self):
        """Some never answer scripts, and some are down for an hour. Only "not found" is sure."""
        self.codes = {"/fine": 200, "/shy": 403, "/busy": 429, "/down": 500, "/gone": 410}
        self.assertEqual(self.broken(*self.codes, "/nothing"), ["/gone", "/nothing"])
        self.assertEqual(self.said.count("open it by hand"), 3)
        self.assertNotIn("mailto", self.said)

    def test_my_own_demos_must_answer(self):
        self.codes = {"/app": 502, "/shy": 403, "/good": 200}
        self.assertEqual(self.broken(mine=("/app", "/shy", "/good")), ["/app"])

    def test_buttons_of_the_big_card_must_answer(self):
        self.codes = {"/app": 500}
        with quiet():
            found = check.links({"projects": [], "featured": {"buttons": [{"link": self.home + "/app"}]}}, f'<a href="{self.home}/app">')
        self.assertEqual(found, [self.home + "/app"])

    def test_all_demos_wake_up_at_the_same_time(self):
        """One after the other would take half an hour."""
        self.codes = {"/a": 503, "/b": [503, 200], "/c": 200}
        self.assertEqual(self.broken(mine=("/a", "/b", "/c")), ["/a"])
        self.assertEqual((sorted(self.asked), self.waited), (["/a"] * len(check.WAKE) + ["/b"] * 2 + ["/c"], list(check.WAKE)))

    def test_every_link_is_opened_once(self):
        self.codes = {"/fine?a=1&b=2": 200}
        self.assertEqual(self.broken("/fine?a=1&amp;b=2", "/fine?a=1&amp;b=2"), [])
        self.assertEqual(self.asked, ["/fine?a=1&b=2"])

    def test_pages_on_github_must_answer(self):
        self.set(check, "code", lambda url: "500")
        with quiet():
            found = check.links({"projects": [], "featured": {"buttons": []}}, "[a](https://github.com/a/b) [b](https://example.com)")
        self.assertEqual(found, ["https://github.com/a/b"])
