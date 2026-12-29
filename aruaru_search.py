"""Small client for aruaru-search (Connect unary call: POST <url> {"q","hl","gl","n"} -> {"results":[...]}).

Enabled by default on the loopback address DEFAULT_URL. An argument or ARUARU_SEARCH_URL overrides it;
an empty ARUARU_SEARCH_URL (or url="") disables it. Only https, or http on loopback, is accepted.
If nothing listens there, the first request fails and the client rests (no harm, no retry storm).
Results are untrusted data: control characters are stripped, lengths are clipped, only https links are kept,
and nothing here ever opens a link or runs anything found in a result.
Requests are spaced (default 3 s); after any failure the client rests (default 20 minutes), because the search
engines behind aruaru-search refuse bursts. The server answers {"results":[{title,link,snippet,engines,score}],
"warnings":[...]} (checked against aruaru-search src/connect.rs and src/search.rs, commit 36e3e41);
other common field names are still accepted.
"""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_URL = "http://127.0.0.1:4610/aruaru_search.Search/Search"
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
LOOPBACK = ("127.0.0.1", "localhost", "::1")
MAX_BYTES = 2_000_000


def clean(value, limit):
    return CTRL.sub("", str(value or "")).strip()[:limit]


def allowed_url(url):
    parts = urllib.parse.urlsplit(url)
    if not parts.hostname:
        return False
    return parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in LOOPBACK)


def https_link(url):
    parts = urllib.parse.urlsplit(str(url or "").strip())
    return parts.scheme == "https" and bool(parts.hostname) and len(url) <= 500


def first(item, names):
    for name in names:
        if item.get(name):
            return item[name]
    return ""


def normalise(results, n):
    hits = []
    for item in results if isinstance(results, list) else []:
        if not isinstance(item, dict):
            continue
        link = first(item, ("url", "link", "href"))
        if not https_link(link):
            continue
        hits.append({"title": clean(first(item, ("title", "name")), 200),
                     "url": str(link).strip(),
                     "snippet": clean(first(item, ("snippet", "description", "content", "text")), 500)})
        if len(hits) >= n:
            break
    return hits


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class SearchClient:
    def __init__(self, url=None, min_interval=3.0, cooldown=1200.0, timeout=30.0,
                 clock=time.monotonic, sleep=time.sleep):
        self.url = (os.environ.get("ARUARU_SEARCH_URL", DEFAULT_URL) if url is None else url).strip()
        if self.url and not allowed_url(self.url):
            raise ValueError("search url must be https, or http on loopback")
        self.min_interval, self.cooldown, self.timeout = min_interval, cooldown, timeout
        self.clock, self.sleep = clock, sleep
        self.last = None
        self.blocked_until = 0.0
        self.opener = urllib.request.build_opener(_NoRedirect)

    @property
    def enabled(self):
        return bool(self.url)

    def resting(self):
        return self.clock() < self.blocked_until

    def search(self, query, n=5, hl="en", gl="US"):
        query = clean(query, 300)
        if not self.enabled or not query or self.resting():
            return []
        if self.last is not None:
            wait = self.min_interval - (self.clock() - self.last)
            if wait > 0:
                self.sleep(wait)
        body = json.dumps({"q": query, "hl": hl, "gl": gl, "n": int(n)}).encode()
        request = urllib.request.Request(self.url, data=body, method="POST",
                                         headers={"Content-Type": "application/json"})
        self.last = self.clock()
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("response too large")
            data = json.loads(raw)
            return normalise(data.get("results", []), int(n))
        except (OSError, ValueError, AttributeError, urllib.error.URLError):
            self.blocked_until = self.clock() + self.cooldown
            return []
