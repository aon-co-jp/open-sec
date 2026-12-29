import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import aruaru_search
import aruaru_store
import collect

BODY = {"results": [
    {"title": "Fix\x00 released", "url": "https://example.org/fix", "snippet": "upgrade to 1.2.3\x07"},
    {"title": "bad scheme", "url": "javascript:alert(1)"},
    {"title": "plain http", "url": "http://example.org/x"},
    {"name": "alt names", "link": "https://example.org/alt", "description": "d"},
]}


def serve(status=200, body=BODY):
    seen = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/aruaru_search.Search/Search" % srv.server_port, seen


class Clock:
    def __init__(self):
        self.t = 1000.0
        self.slept = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


class ClientTests(unittest.TestCase):
    def test_disabled_without_url(self):
        c = aruaru_search.SearchClient("")
        self.assertFalse(c.enabled)
        self.assertEqual(c.search("x"), [])

    def test_rejects_remote_plain_http(self):
        with self.assertRaises(ValueError):
            aruaru_search.SearchClient("http://example.org/x")

    def test_hits_are_cleaned_and_https_only(self):
        srv, url, seen = serve()
        self.addCleanup(lambda s=srv: (s.shutdown(), s.server_close()))
        hits = aruaru_search.SearchClient(url, min_interval=0).search("CVE-2025-1 fix", n=5, hl="ja", gl="JP")
        self.assertEqual([h["url"] for h in hits], ["https://example.org/fix", "https://example.org/alt"])
        self.assertEqual(hits[0]["title"], "Fix released")
        self.assertEqual(hits[0]["snippet"], "upgrade to 1.2.3")
        self.assertEqual(seen[0], {"q": "CVE-2025-1 fix", "hl": "ja", "gl": "JP", "n": 5})

    def test_server_shape(self):
        hits = aruaru_search.normalise(
            [{"title": "T", "link": "https://example.com/a", "snippet": "S",
              "engines": ["duckduckgo"], "score": 1.5}], 5)
        self.assertEqual(hits, [{"title": "T", "url": "https://example.com/a", "snippet": "S"}])

    def test_spacing_and_cooldown(self):
        clock = Clock()
        srv, url, _ = serve()
        self.addCleanup(lambda s=srv: (s.shutdown(), s.server_close()))
        c = aruaru_search.SearchClient(url, clock=clock.now, sleep=clock.sleep)
        c.search("a")
        c.search("b")
        self.assertEqual(clock.slept, [3.0])
        bad, badurl, _ = serve(status=500)
        self.addCleanup(lambda s=bad: (s.shutdown(), s.server_close()))
        c2 = aruaru_search.SearchClient(badurl, min_interval=0, clock=clock.now, sleep=clock.sleep)
        self.assertEqual(c2.search("x"), [])
        self.assertTrue(c2.resting())
        clock.t += 1201
        self.assertFalse(c2.resting())


class CollectTests(unittest.TestCase):
    def test_rows_from_platforms(self):
        items = collect.rows(Path(__file__).with_name("platforms.txt"))
        self.assertTrue(items)
        self.assertTrue(all(collect.ADVISORY.match(i["id"]) for i in items))

    def test_collect_saves_and_dedups(self):
        srv, url, seen = serve()
        self.addCleanup(lambda s=srv: (s.shutdown(), s.server_close()))
        with tempfile.TemporaryDirectory() as tmp:
            store = aruaru_store.MemoryStore()
            sink = aruaru_store.Sink(store, collect.TABLE, Path(tmp) / "spool.jsonl")
            items = [{"name": "Django", "id": "CVE-2025-64458"}]
            c = aruaru_search.SearchClient(url, min_interval=0)
            self.assertEqual(collect.collect(c, items, sink, limit=4, now=5000), 3)
            self.assertEqual(len(seen), 3)
            rec = store.get(collect.TABLE, "CVE-2025-64458|info|en")
            self.assertEqual((rec["id"], rec["kind"], rec["time"]), ("CVE-2025-64458", "info", 5000))
            self.assertIn("vulnerability advisory", rec["query"])
            self.assertEqual(collect.collect(c, items, sink, limit=4, now=5100), 0)
            self.assertEqual(len(seen), 3)

    def test_collect_keeps_results_when_database_is_down(self):
        srv, url, _ = serve()
        self.addCleanup(lambda s=srv: (s.shutdown(), s.server_close()))
        with tempfile.TemporaryDirectory() as tmp:
            sink = aruaru_store.Sink(None, collect.TABLE, Path(tmp) / "spool.jsonl")
            c = aruaru_search.SearchClient(url, min_interval=0)
            self.assertEqual(collect.collect(c, [{"name": "Django", "id": "CVE-2025-64458"}], sink, now=5000), 3)
            self.assertEqual(sink.pending(), 3)

    def test_disabled_collects_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            sink = aruaru_store.Sink(aruaru_store.MemoryStore(), collect.TABLE, Path(tmp) / "s.jsonl")
            c = aruaru_search.SearchClient("")
            self.assertEqual(collect.collect(c, [{"name": "x", "id": "CVE-2025-1111"}], sink), 0)


class DefaultTests(unittest.TestCase):
    def test_default_is_local_and_empty_disables(self):
        import os
        old = os.environ.pop("ARUARU_SEARCH_URL", None)
        try:
            self.assertEqual(aruaru_search.SearchClient().url, aruaru_search.DEFAULT_URL)
            os.environ["ARUARU_SEARCH_URL"] = ""
            self.assertFalse(aruaru_search.SearchClient().enabled)
        finally:
            os.environ.pop("ARUARU_SEARCH_URL", None)
            if old is not None:
                os.environ["ARUARU_SEARCH_URL"] = old

    def test_nothing_listening_rests_quietly(self):
        c = aruaru_search.SearchClient("http://127.0.0.1:9/x", min_interval=0, timeout=2)
        self.assertEqual(c.search("x"), [])
        self.assertTrue(c.resting())


if __name__ == "__main__":
    unittest.main()
