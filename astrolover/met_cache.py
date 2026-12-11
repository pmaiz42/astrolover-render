"""Shared, bounded cache and traffic controls dedicated to MET Norway."""

import hashlib
import json
import os
import sqlite3
from contextlib import closing, contextmanager
from fcntl import LOCK_EX, flock
from functools import lru_cache
from pathlib import Path
from tempfile import gettempdir
from time import sleep, time


class MetCache:
    def __init__(self, path, *, clock=time, wait=sleep):
        self.path = Path(path)
        self.clock = clock
        self.wait = wait
        self.capacity = max(1, int(os.getenv("MET_NORWAY_CACHE_CAPACITY", "512")))
        self.locks = self.path.with_suffix(self.path.suffix + ".locks")
        self.locks.mkdir(exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS moon_cache (key TEXT PRIMARY KEY, fetched REAL, expires REAL, value TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS moon_pause (key TEXT PRIMARY KEY, until REAL, reason TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS moon_gate (id INTEGER PRIMARY KEY, next REAL)"
            )

    def connect(self):
        return sqlite3.connect(self.path, timeout=3)

    @contextmanager
    def flight(self, key):
        bucket = hashlib.sha256(key.encode()).digest()[0] % 64
        with (self.locks / str(bucket)).open("a") as lock:
            flock(lock, LOCK_EX)
            yield

    def get(self, key):
        with closing(self.connect()) as db:
            row = db.execute(
                "SELECT value FROM moon_cache WHERE key=?", (key,)
            ).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key, value):
        now = self.clock()
        with closing(self.connect()) as db, db:
            db.execute(
                "DELETE FROM moon_cache WHERE MAX(fetched,expires) < ?",
                (now - 7 * 86400,),
            )
            db.execute(
                "INSERT OR REPLACE INTO moon_cache VALUES (?,?,?,?)",
                (
                    key,
                    value["fetched"],
                    value["expires"],
                    json.dumps(value, allow_nan=False),
                ),
            )
            db.execute(
                """DELETE FROM moon_cache WHERE key IN (
                SELECT key FROM moon_cache ORDER BY fetched DESC LIMIT -1 OFFSET ?
            )""",
                (self.capacity,),
            )

    def drop(self, key):
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM moon_cache WHERE key=?", (key,))

    def pause(self, key):
        with closing(self.connect()) as db:
            return db.execute(
                "SELECT until,reason FROM moon_pause WHERE key IN (?, '*') AND until>? ORDER BY until DESC LIMIT 1",
                (key, self.clock()),
            ).fetchone()

    def suspend(self, key, until, reason):
        now = self.clock()
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM moon_pause WHERE until <= ?", (now,))
            db.execute(
                """INSERT INTO moon_pause VALUES (?,?,?) ON CONFLICT(key)
                          DO UPDATE SET until=excluded.until,reason=excluded.reason WHERE excluded.until>moon_pause.until""",
                (key, until, reason),
            )
            db.execute(
                """DELETE FROM moon_pause WHERE key IN (
                SELECT key FROM moon_pause WHERE key <> '*' ORDER BY until DESC LIMIT -1 OFFSET ?
            )""",
                (self.capacity,),
            )

    def admit(self, key):
        """Reserve spaced sends across workers on this host, bounded to a short wait."""
        stop = self.clock() + 2
        while True:
            with closing(self.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                now = self.clock()
                paused = db.execute(
                    "SELECT until,reason FROM moon_pause WHERE key IN (?, '*') AND until>? ORDER BY until DESC LIMIT 1",
                    (key, now),
                ).fetchone()
                if paused:
                    return paused
                row = db.execute("SELECT next FROM moon_gate WHERE id=1").fetchone()
                next_turn = row[0] if row else now
                if next_turn <= now:
                    db.execute(
                        "INSERT OR REPLACE INTO moon_gate VALUES (1,?)", (now + 0.11,)
                    )
                    return None
            if next_turn > stop:
                return next_turn, "local_limit"
            self.wait(max(0, next_turn - self.clock()))


@lru_cache(maxsize=1)
def met_cache():
    path = Path(gettempdir()) / f"astrolover-met-{os.getuid()}.sqlite3"
    return MetCache(os.getenv("MET_NORWAY_CACHE_DB", str(path)))
