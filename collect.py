"""Collect public information and fixes for the advisories in platforms.txt through aruaru-search.

Per advisory: one query for the facts and two for the fix (English and Japanese). Results are appended to
collected.jsonl as data with provenance (query, time); links are never opened here.
Uses the default local aruaru-search unless ARUARU_SEARCH_URL (or --url) says otherwise; an empty value disables it. Usage: python3 collect.py [--url U] [--limit 4] [--spool F]
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

from aruaru_search import SearchClient
from aruaru_store import Sink, default_store

HERE = Path(__file__).resolve().parent
ADVISORY = re.compile(r"^(CVE-\d{4}-\d{4,7}|GHSA(?:-[a-z0-9]{4}){3}|RUSTSEC-\d{4}-\d{4})$")
NAME = re.compile(r"^[\w .+#/-]{1,80}$")
KINDS = (("info", "en", "US", "{id} {name} vulnerability advisory"),
         ("fix", "en", "US", "{id} {name} fixed version patch mitigation"),
         ("fix", "ja", "JP", "{id} {name} 対処 修正版 回避策"))


def rows(path):
    text = Path(path).read_text(encoding="utf-8-sig").splitlines()
    out = []
    for line in text:
        f = line.split("|")
        if len(f) >= 5 and not line.startswith("#") and ADVISORY.match(f[4].strip()) and NAME.match(f[0].strip()):
            out.append({"name": f[0].strip(), "id": f[4].strip()})
    return out


TABLE = "open_sec_collected"


def key_of(ident, kind, hl):
    return "%s|%s|%s" % (ident, kind, hl)


def fresh(record, now, max_age):
    return bool(record) and bool(record.get("hits")) and now - record.get("time", 0) < max_age


def collect(client, items, sink, limit=4, max_age=7 * 86400, now=None):
    """Return the number of records saved (to the database or the spool)."""
    now = time.time() if now is None else now
    written = done = 0
    for item in items:
        if done >= limit or not client.enabled or client.resting():
            break
        todo = [k for k in KINDS if not fresh(sink.get(key_of(item["id"], k[0], k[1])), now, max_age)]
        if not todo:
            continue
        done += 1
        for kind, hl, gl, template in todo:
            query = template.format(id=item["id"], name=item["name"])
            hits = client.search(query, n=5, hl=hl, gl=gl)
            if not hits:
                continue
            record = {"id": item["id"], "name": item["name"], "kind": kind, "hl": hl,
                      "query": query, "time": int(now), "hits": hits}
            sink.put(key_of(item["id"], kind, hl), record)
            written += 1
    return written


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--url")
    parser.add_argument("--limit", type=int, default=4)
    parser.add_argument("--spool", default=str(HERE / "collected.spool.jsonl"))
    args = parser.parse_args(argv)
    client = SearchClient(args.url)
    if not client.enabled:
        print("disabled: ARUARU_SEARCH_URL is empty")
        return 0
    sink = Sink(default_store(), TABLE, args.spool)
    n = collect(client, rows(HERE / "platforms.txt"), sink, args.limit)
    pending = sink.flush()
    print(n, "records saved;", pending, "waiting in the spool (database not reachable)" if pending else "none waiting")
    return 0 if n or not client.resting() else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
