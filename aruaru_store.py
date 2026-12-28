"""Save collected records. The standard store is aruaru-db (compatible with MongoDB, Snowflake and CockroachDB styles),
reached with an ordinary PostgreSQL client (psycopg2 or psycopg) on its wire port, default 127.0.0.1:5433.
Table shape (same as pl2pl's save): key TEXT PRIMARY KEY (first column), data (JSON text), saved_at.
A write is ONE statement: INSERT ... ON CONFLICT (key) DO UPDATE SET ... = EXCLUDED... (CockroachDB/PostgreSQL style;
aruaru-db supports it on the table's first column, see aruaru-query/engine.rs).

No password or user name is kept in code: set ARUARU_DB_URL (a libpq connection string) or the usual PG* variables.
Options: COLLECT_DB=mongo uses MongoDB through pymongo (MONGODB_URI, MONGODB_DB); COLLECT_DB=none, or an empty
ARUARU_DB_URL, means "no database": records then only go to the spool file.
If the database cannot be reached, the Sink appends the record to a spool file (JSON lines) and writes it on the next run.
Checked only with SQLite (same ON CONFLICT syntax) and fake clients, not yet against a real aruaru-db or MongoDB.
"""
import json
import os
import re
import time
from pathlib import Path

DEFAULT_MONGO_URI = "mongodb://127.0.0.1:27017"
DEFAULT_DSN = "host=127.0.0.1 port=5433 dbname=app"
TABLE_NAME = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


def check_table(name):
    if not TABLE_NAME.match(name):
        raise ValueError("invalid table name")
    return name


class MemoryStore:
    def __init__(self):
        self.rows = {}

    def get(self, table, key):
        return self.rows.get((table, key))

    def put(self, table, key, value):
        self.rows[(table, key)] = json.loads(json.dumps(value))


class MongoStore:
    """Standard store. `client` can be injected for tests; otherwise pymongo is imported on first use."""

    def __init__(self, uri=None, dbname=None, client=None):
        self.uri = os.environ.get("MONGODB_URI", DEFAULT_MONGO_URI) if uri is None else uri
        self.dbname = os.environ.get("MONGODB_DB", "app") if dbname is None else dbname
        self._client = client

    def _coll(self, table):
        check_table(table)
        if self._client is None:
            import pymongo
            self._client = pymongo.MongoClient(self.uri, serverSelectionTimeoutMS=5000)
        return self._client[self.dbname][table]

    def close(self):
        client, self._client = self._client, None
        try:
            if client is not None:
                client.close()
        except Exception:
            pass

    def get(self, table, key):
        try:
            doc = self._coll(table).find_one({"_id": key})
        except Exception:
            self.close()
            raise
        return doc["data"] if doc else None

    def put(self, table, key, value):
        doc = {"_id": key, "data": json.loads(json.dumps(value)), "saved_at": int(time.time())}
        try:
            self._coll(table).replace_one({"_id": key}, doc, upsert=True)
        except Exception:
            self.close()
            raise


class PgStore:
    def __init__(self, dsn=None, connect=None):
        self.dsn = os.environ.get("ARUARU_DB_URL", DEFAULT_DSN) if dsn is None else dsn
        self._connect, self._conn, self._ready = connect, None, set()

    def _db(self):
        if self._conn is None:
            if self._connect:
                self._conn = self._connect(self.dsn)
            else:
                try:
                    import psycopg2 as driver
                    self._conn = driver.connect(self.dsn, connect_timeout=5)
                except ImportError:
                    import psycopg as driver
                    self._conn = driver.connect(self.dsn, connect_timeout=5, cursor_factory=driver.ClientCursor)
        return self._conn

    def close(self):
        conn, self._conn, self._ready = self._conn, None, set()
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass

    def _run(self, statements):
        try:
            cur = self._db().cursor()
            rows = []
            for sql, args in statements:
                cur.execute(sql, args)
                rows = cur.fetchall() if cur.description else []
            self._db().commit()
            return rows
        except Exception:
            self.close()
            raise

    def _ensure(self, table):
        check_table(table)
        if table not in self._ready:
            self._run([("CREATE TABLE IF NOT EXISTS %s (key TEXT PRIMARY KEY, data TEXT, saved_at BIGINT)" % table, ())])
            self._ready.add(table)

    def get(self, table, key):
        self._ensure(table)
        rows = self._run([("SELECT data FROM %s WHERE key = %%s" % table, (key,))])
        return json.loads(rows[0][0]) if rows else None

    def put(self, table, key, value):
        self._ensure(table)
        data = json.dumps(value, ensure_ascii=False)
        self._run([("INSERT INTO %s (key, data, saved_at) VALUES (%%s, %%s, %%s) "
                    "ON CONFLICT (key) DO UPDATE SET data = EXCLUDED.data, saved_at = EXCLUDED.saved_at" % table,
                    (key, data, int(time.time())))])


def default_store():
    """PgStore (aruaru-db) by default; MongoStore with COLLECT_DB=mongo; None (spool only) with COLLECT_DB=none."""
    kind = os.environ.get("COLLECT_DB", "aruaru").lower()
    if kind == "none":
        return None
    if kind == "mongo":
        return None if os.environ.get("MONGODB_URI") == "" else MongoStore()
    return None if os.environ.get("ARUARU_DB_URL") == "" else PgStore()


class Sink:
    """the database first, spool file as the safety net."""

    def __init__(self, store, table, spool):
        self.store, self.table, self.spool = store, check_table(table), Path(spool)

    def _spooled(self):
        out = []
        if self.spool.exists():
            for line in self.spool.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                    out.append((r["key"], r["value"]))
                except (ValueError, KeyError, TypeError):
                    continue
        return out

    def pending(self):
        return len(self._spooled())

    def get(self, key):
        try:
            if self.store is not None:
                return self.store.get(self.table, key)
        except Exception:
            pass
        found = None
        for k, v in self._spooled():
            if k == key:
                found = v
        return found

    def flush(self):
        """Write spooled records into the database; return how many are still pending."""
        items = self._spooled()
        if not items or self.store is None:
            return len(items)
        done = 0
        try:
            for key, value in items:
                self.store.put(self.table, key, value)
                done += 1
        except Exception:
            pass
        rest = items[done:]
        text = "".join(json.dumps({"key": k, "value": v}, ensure_ascii=False) + "\n" for k, v in rest)
        tmp = self.spool.with_name(self.spool.name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(self.spool)
        return len(rest)

    def put(self, key, value):
        """Return True when the record reached the database, False when it went to the spool."""
        if self.store is not None and self.flush() == 0:
            try:
                self.store.put(self.table, key, value)
                return True
            except Exception:
                pass
        with open(self.spool, "a", encoding="utf-8") as f:
            f.write(json.dumps({"key": key, "value": value}, ensure_ascii=False) + "\n")
        return False
