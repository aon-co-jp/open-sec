import sqlite3
import tempfile
import unittest
from pathlib import Path

import aruaru_store as st


class _Cur:
    def __init__(self, conn):
        self.c = conn.cursor()

    def execute(self, sql, args=()):
        self.c.execute(sql.replace("%s", "?"), args)

    @property
    def description(self):
        return self.c.description

    def fetchall(self):
        return self.c.fetchall()


class _Conn:
    """Lets PgStore run on SQLite in tests (the real target is aruaru-db over the PostgreSQL wire)."""

    def __init__(self):
        self.db = sqlite3.connect(":memory:")

    def cursor(self):
        return _Cur(self.db)

    def commit(self):
        self.db.commit()

    def close(self):
        self.db.close()


class Down:
    def get(self, table, key):
        raise OSError("down")

    def put(self, table, key, value):
        raise OSError("down")


class StoreTests(unittest.TestCase):
    def test_put_get_replace(self):
        s = st.PgStore("x", connect=lambda dsn: _Conn())
        self.assertIsNone(s.get("t_one", "k"))
        s.put("t_one", "k", {"a": 1, "ja": "日本語"})
        s.put("t_one", "k", {"a": 2, "ja": "日本語"})
        self.assertEqual(s.get("t_one", "k"), {"a": 2, "ja": "日本語"})

    def test_bad_table_name(self):
        s = st.PgStore("x", connect=lambda dsn: _Conn())
        for bad in ["", "A", "a b", "a;drop", "1a", "x" * 70]:
            with self.assertRaises(ValueError):
                s.get(bad, "k")

    def test_quote_in_key_is_data_not_sql(self):
        s = st.PgStore("x", connect=lambda dsn: _Conn())
        key = "k'); DROP TABLE t_one; --"
        s.put("t_one", key, {"v": 1})
        self.assertEqual(s.get("t_one", key), {"v": 1})

    def test_empty_env_means_no_database(self):
        import os
        old = {k: os.environ.pop(k, None) for k in ("COLLECT_DB", "ARUARU_DB_URL")}
        os.environ["ARUARU_DB_URL"] = ""
        try:
            self.assertIsNone(st.default_store())
        finally:
            for k, v in old.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v

    def test_put_is_one_upsert_statement(self):
        seen = []

        class C(_Conn):
            def cursor(self):
                cur = super().cursor()
                orig = cur.execute
                cur.execute = lambda sql, args=(): (seen.append(sql), orig(sql, args))[1]
                return cur
        s = st.PgStore("x", connect=lambda dsn: C())
        s.put("t_up", "k", {"v": 1})
        s.put("t_up", "k", {"v": 2})
        self.assertEqual(s.get("t_up", "k"), {"v": 2})
        self.assertEqual(sum("ON CONFLICT" in q for q in seen), 2)
        self.assertFalse(any(q.startswith("DELETE") for q in seen))


class _FakeColl:
    def __init__(self):
        self.docs = {}

    def find_one(self, q):
        return self.docs.get(q["_id"])

    def replace_one(self, q, doc, upsert=False):
        assert upsert and q["_id"] == doc["_id"]
        self.docs[doc["_id"]] = doc


class _FakeClient(dict):
    def __getitem__(self, name):
        return _FakeDb(self)

    def close(self):
        pass


class _FakeDb(dict):
    def __init__(self, client):
        self.client = client

    def __getitem__(self, name):
        return self.client.setdefault(name, _FakeColl())


class MongoStoreTest(unittest.TestCase):
    def test_roundtrip_and_replace(self):
        m = st.MongoStore(client=_FakeClient())
        self.assertIsNone(m.get("t_one", "k"))
        m.put("t_one", "k", {"a": 1})
        m.put("t_one", "k", {"a": 2})
        self.assertEqual(m.get("t_one", "k"), {"a": 2})
        self.assertEqual(list(m._client["x"]["t_one"].docs), ["k"])

    def test_bad_table_name(self):
        with self.assertRaises(ValueError):
            st.MongoStore(client=_FakeClient()).put("bad name;", "k", {})

    def test_default_is_aruaru_and_switches(self):
        import os
        keys = ("COLLECT_DB", "MONGODB_URI", "ARUARU_DB_URL")
        old = {k: os.environ.pop(k, None) for k in keys}
        try:
            self.assertIsInstance(st.default_store(), st.PgStore)
            os.environ["COLLECT_DB"] = "mongo"
            self.assertIsInstance(st.default_store(), st.MongoStore)
            os.environ["COLLECT_DB"] = "none"
            self.assertIsNone(st.default_store())
        finally:
            for k, v in old.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v

    def test_sink_spools_when_mongo_down_then_flushes(self):
        class DownClient(_FakeClient):
            def __getitem__(self, name):
                raise OSError("down")
        with tempfile.TemporaryDirectory() as d:
            sink = st.Sink(st.MongoStore(client=DownClient()), "t_two", Path(d) / "s.jsonl")
            self.assertFalse(sink.put("k", {"v": 1}))
            self.assertEqual(sink.pending(), 1)
            good = st.MongoStore(client=_FakeClient())
            sink2 = st.Sink(good, "t_two", Path(d) / "s.jsonl")
            self.assertTrue(sink2.put("k2", {"v": 2}))
            self.assertEqual(sink2.pending(), 0)
            self.assertEqual(good.get("t_two", "k"), {"v": 1})


if __name__ == "__main__":
    unittest.main()
