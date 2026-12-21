"""What has to hold before the app faces the internet: request limits, the static folder, the image proxy, and the
shared caches under several threads. Offline; temp folders."""
import collections
import http.client
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from pcb import net
from pcb.audit import store
from tests import helpers

app = helpers.app()

IMG_OPENER = net._IMG_OPENER  # the real one: Images swaps in a mock


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        self.echo = mock.Mock(side_effect=lambda body: {"got": body})
        p = mock.patch.dict(app.ROUTES_POST, {"/api/echo": self.echo})
        p.start()
        self.addCleanup(p.stop)

    def ask(self, method, path, body=None, headers=None):
        con = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        self.addCleanup(con.close)
        con.putrequest(method, path)
        for k, v in (headers or {}).items():
            con.putheader(k, v)
        con.endheaders()
        if body:
            try:
                con.send(body)
            except OSError:
                pass  # the server may hang up on a body it refused
        r = con.getresponse()
        return r.status, r.read()

    def test_a_normal_post_still_works(self):
        raw = json.dumps({"a": 1}).encode()
        code, out = self.ask("POST", "/api/echo", raw, {"Content-Length": str(len(raw))})
        self.assertEqual((code, json.loads(out)), (200, {"got": {"a": 1}}))
        code, out = self.ask("POST", "/api/echo", None, {"Content-Length": "0"})
        self.assertEqual((code, json.loads(out)), (200, {"got": {}}))

    def test_an_oversized_post_is_refused_unread(self):
        code, out = self.ask("POST", "/api/echo", None, {"Content-Length": str(app.MAX_BODY + 1)})
        self.assertEqual(code, 413)
        self.assertIn("too much", json.loads(out)["error"])
        self.echo.assert_not_called()
        raw = b" " * (app.MAX_BODY - 2) + b"{}"  # exactly at the limit is fine
        self.assertEqual(self.ask("POST", "/api/echo", raw, {"Content-Length": str(len(raw))})[0], 200)

    def test_a_bad_length_is_refused(self):
        for bad in ("-1", "abc", "1e3", "12 13"):
            with self.subTest(length=bad):
                self.assertEqual(self.ask("POST", "/api/echo", None, {"Content-Length": bad})[0], 400)
        self.assertEqual(self.ask("POST", "/api/echo", None, {"Transfer-Encoding": "chunked"})[0], 400)
        self.echo.assert_not_called()

    def test_a_body_that_is_not_a_json_object_is_refused(self):
        for raw in (b"{nope", b"[1, 2]", b'"text"', b"\xff\xfe"):
            with self.subTest(body=raw):
                code, out = self.ask("POST", "/api/echo", raw, {"Content-Length": str(len(raw))})
                self.assertEqual(code, 400)
                self.assertIn("JSON", json.loads(out)["error"])
        self.echo.assert_not_called()

    def test_static_files_stay_inside_web(self):
        with tempfile.TemporaryDirectory() as d:
            web = os.path.join(d, "dist")
            os.makedirs(os.path.join(web, "assets"))
            os.makedirs(os.path.join(d, "dist_backup"))
            for name in ("dist/index.html", "dist/assets/app.js", "dist_backup/x.js", "secret.py"):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write("x")
            with mock.patch.object(app, "WEB", web):
                self.assertEqual(self.ask("GET", "/")[0], 200)
                self.assertEqual(self.ask("GET", "/assets/app.js")[0], 200)
                for path in ("/../secret.py", "/..%2fsecret.py", "/../dist_backup/x.js", "//etc/passwd", "/nope.js"):
                    with self.subTest(path=path):
                        self.assertEqual(self.ask("GET", path)[0], 404)

    def test_without_a_built_frontend_the_front_page_says_how_to_get_one(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(app, "WEB", os.path.join(d, "dist")):
            code, out = self.ask("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn(b"npm run", out if isinstance(out, bytes) else out.encode())


class Factory(unittest.TestCase):
    def test_importing_the_app_loads_nothing(self):
        code = ("import app\n"
                "assert app.CDB is None and app.ACCOUNTS is None and app.DECKS is None and app.FEED is None and app.SITE == ''\n"
                "print('quiet')")
        env = dict(os.environ, ONESHOT_URL="https://set.example", PYTHONPATH=app.ROOT)
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=app.ROOT, timeout=60)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, "quiet"), out.stderr)

    def test_create_app_sets_everything_up(self):
        was = {k: getattr(app, k) for k in ("MODEL", "CDB", "COMMANDERS", "CARD_NAMES", "FEED", "AUDIT_CDB", "AUDITS",
                                            "DECKS", "ACCOUNTS", "MAIL", "PUBLIC", "SITE")}
        self.addCleanup(lambda: [setattr(app, k, v) for k, v in was.items()])
        with tempfile.TemporaryDirectory() as d:
            env = os.path.join(d, ".env")
            with open(env, "w", encoding="utf-8") as f:
                f.write("ONESHOT_URL=https://one.example/\n")
            with mock.patch.dict(os.environ), mock.patch.object(app, "AUDIT_POOLS", collections.OrderedDict(old=1)):
                os.environ.pop("ONESHOT_URL", None)
                handler = app.create_app(public=True, cards=helpers.cdb(), model=helpers.model(), env=env, quiet=True)
                self.assertEqual(len(app.AUDIT_POOLS), 0)
        self.assertIs(handler, app.Handler)
        self.assertIs(app.CDB, helpers.cdb())
        self.assertEqual((app.PUBLIC, app.SITE), (True, "https://one.example"))
        self.assertTrue(app.COMMANDERS and app.CARD_NAMES == sorted(app.CARD_NAMES))
        for name in ("FEED", "AUDITS", "DECKS", "ACCOUNTS", "MAIL"):
            self.assertIsNotNone(getattr(app, name), name)
            self.assertIsNot(getattr(app, name), was[name], name)


class Inside(unittest.TestCase):
    def test_a_sibling_folder_with_the_same_prefix_is_outside(self):
        with tempfile.TemporaryDirectory() as d:
            web = os.path.join(d, "web")
            self.assertTrue(app.inside(web, os.path.join(web, "app.js")))
            self.assertTrue(app.inside(web, os.path.join(web, "img", "a.png")))
            self.assertFalse(app.inside(web, os.path.join(d, "web_backup", "app.js")))
            self.assertFalse(app.inside(web, os.path.join(d, "web2")))
            self.assertFalse(app.inside(web, d))


class _Reply(io.BytesIO):
    def __init__(self, data, kind="image/jpeg"):
        super().__init__(data)
        self.headers = mock.Mock(get_content_type=lambda: kind)


class Images(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.opener = mock.Mock()
        for p in (mock.patch.object(net, "IMG_CACHE", tmp.name), mock.patch.object(net, "_IMG_OPENER", self.opener)):
            p.start()
            self.addCleanup(p.stop)
        self.dir = tmp.name

    def test_only_https_scryfall_is_asked(self):
        for bad in ("http://cards.scryfall.io/a.jpg", "ftp://cards.scryfall.io/a.jpg", "//cards.scryfall.io/a.jpg",
                    "https://cards.scryfall.io:8443/a.jpg", "https://user@cards.scryfall.io/a.jpg",
                    "https://cards.scryfall.io.evil.example/a.jpg", "https://evil.example/cards.scryfall.io/a.jpg",
                    "file:///etc/passwd", "https://[bad/a.jpg", ""):
            with self.subTest(url=bad), self.assertRaises(ValueError):
                net.cached_image(bad)
        self.opener.open.assert_not_called()

    def test_an_image_is_fetched_once_then_served_from_disk(self):
        self.opener.open.return_value = _Reply(b"jpeg bytes")
        url = "https://cards.scryfall.io/normal/front/a/b/x.jpg?1"
        self.assertEqual(net.cached_image(url), b"jpeg bytes")
        self.assertEqual(net.cached_image(url), b"jpeg bytes")
        self.assertEqual(self.opener.open.call_count, 1)
        self.assertEqual([f for f in os.listdir(self.dir) if f.endswith(".tmp")], [])

    def test_too_large_or_not_an_image_is_refused_and_not_cached(self):
        url = "https://cards.scryfall.io/normal/front/a/b/x.jpg"
        with mock.patch.object(net, "IMG_MAX", 10):
            self.opener.open.return_value = _Reply(b"x" * 11)
            with self.assertRaises(ValueError):
                net.cached_image(url)
        self.opener.open.return_value = _Reply(b"<html>", "text/html")
        with self.assertRaises(ValueError):
            net.cached_image(url)
        self.assertEqual(os.listdir(self.dir), [])

    def test_the_type_served_is_the_images_own(self):
        self.assertEqual(net.image_type(b"RIFF\x10\x00\x00\x00WEBPVP8 "), "image/webp")
        self.assertEqual(net.image_type(b"\x89PNG\r\n\x1a\nrest"), "image/png")
        self.assertEqual(net.image_type(b"\xff\xd8\xff\xe0"), "image/jpeg")

    def test_redirects_are_not_followed(self):
        req = net.urllib.request.Request("https://cards.scryfall.io/a.jpg")
        self.assertIsNone(net._NoRedirect().redirect_request(req, None, 302, "Found", {}, "http://169.254.169.254/"))
        self.assertTrue(any(isinstance(h, net._NoRedirect) for h in IMG_OPENER.handlers))


class Threads(unittest.TestCase):
    def run_all(self, fn, n=16):
        errors = []

        def safe(i):
            try:
                fn(i)
            except Exception as e:  # noqa: BLE001
                errors.append(e)
        threads = [threading.Thread(target=safe, args=(i,)) for i in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(30)
        self.assertEqual(errors, [])

    def test_the_rate_limiter_spaces_requests_from_many_threads(self):
        clock = {"now": 100.0}
        slept = []
        with mock.patch.object(net, "_next_slot", {}), mock.patch.object(net.time, "time", lambda: clock["now"]), \
                mock.patch.object(net.time, "sleep", slept.append):
            self.run_all(lambda i: net._throttle("json.edhrec.com"), 8)
        self.assertEqual(sorted(round(s, 3) for s in slept), [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5])  # the first goes at once

    def test_the_json_cache_is_never_half_written(self):
        big = {"k": ["x" * 50] * 4000}

        class Page(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        with tempfile.TemporaryDirectory() as d, mock.patch.object(net, "CACHE", d), \
                mock.patch.object(net, "_throttle", lambda host: None), \
                mock.patch.object(net.urllib.request, "urlopen", lambda *a, **k: Page(json.dumps(big).encode())):
            url = "https://api.scryfall.com/pages/x.json"
            stop = threading.Event()
            seen = []

            def read():
                while not stop.is_set():
                    if os.path.exists(net.cache_file(url)):
                        with open(net.cache_file(url), encoding="utf-8") as f:
                            seen.append(json.load(f) == big)  # raises on a torn file
            reader = threading.Thread(target=read)
            reader.start()
            try:
                self.run_all(lambda i: self.assertEqual(net.get_json(url, cache_days=0.0000001), big), 12)
            finally:
                stop.set()
                reader.join(30)
            self.assertTrue(all(seen))
            self.assertEqual([f for f in os.listdir(os.path.dirname(net.cache_file(url))) if f.endswith(".tmp")], [])

    def test_a_damaged_cache_file_is_fetched_again(self):
        class Page(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        with tempfile.TemporaryDirectory() as d, mock.patch.object(net, "CACHE", d), \
                mock.patch.object(net, "_throttle", lambda host: None), \
                mock.patch.object(net.urllib.request, "urlopen", lambda *a, **k: Page(b'{"ok": true}')):
            url = "https://api.scryfall.com/pages/y.json"
            net.write_atomic(net.cache_file(url), '{"ok": tr')
            self.assertEqual(net.get_json(url), {"ok": True})
            with open(net.cache_file(url), encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"ok": True})

    def test_the_audit_pool_cache_holds_under_many_threads(self):
        built = []

        def pool(cards, model, deck, bracket):
            built.append(bracket)
            return ["pool", bracket]
        with mock.patch.object(app, "AUDIT_POOLS", collections.OrderedDict()), \
                mock.patch.object(app.fixes, "commander_pool", pool), \
                mock.patch.object(app.fixes, "flavor_notes", lambda cards, deck: "notes"), \
                mock.patch.object(app, "audit_cards", lambda: None):
            def ask(i):
                for k in range(200):
                    where = (("c%d" % ((i * 7 + k) % 45),), 3)
                    self.assertEqual(app._audit_pool(where, None), (["pool", 3], "notes"))
            self.run_all(ask)
            self.assertLessEqual(len(app.AUDIT_POOLS), app.MAX_AUDIT_POOLS)
            app.AUDIT_POOLS.clear()
            del built[:]
            for name in ("a", "b", "a", "a"):
                app._audit_pool(((name,), 3), None)
            self.assertEqual(len(built), 2)  # a repeat is served from the cache


class Audits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = store.Store(tmp.name)
        self.state = self.store.new({"cards": [], "commanders": [], "settings": {}, "history": []})
        self.id = self.state["id"]

    def test_a_delete_waits_for_the_change_in_flight(self):
        started, go, done = threading.Event(), threading.Event(), threading.Event()

        def change():
            with self.store.lock(self.id):
                state = self.store.load(self.id)
                started.set()
                go.wait(10)
                self.store.save(state)

        def delete():
            self.store.delete(self.id)
            done.set()
        a = threading.Thread(target=change)
        a.start()
        started.wait(10)
        b = threading.Thread(target=delete)
        b.start()
        self.assertFalse(done.wait(0.3))  # held back by the change
        go.set()
        a.join(10)
        b.join(10)
        self.assertTrue(done.is_set())
        with self.assertRaises(ValueError):  # the save didn't bring the deck back
            self.store.load(self.id)
        self.assertEqual(os.listdir(self.store.root), [])

    def test_a_deleted_deck_leaves_no_lock_behind(self):
        self.store.lock(self.id)
        self.assertIn(self.id, self.store._locks)
        self.store.delete(self.id)
        self.assertNotIn(self.id, self.store._locks)
        self.store.delete(self.id)  # twice is harmless
        self.assertEqual(self.store._locks, {})

    def test_a_change_after_the_delete_says_the_deck_is_gone(self):
        with mock.patch.object(app, "AUDITS", self.store):
            app.api_audit_delete({"id": self.id})
            with self.assertRaises(ValueError):
                app._audit_change({"id": self.id}, lambda s: None)
        self.assertEqual(self.store._locks, {})


if __name__ == "__main__":
    unittest.main()
