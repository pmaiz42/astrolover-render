"""Shared, bounded cache and traffic controls dedicated to MET Norway."""

import hashlib
import json
import os
import sqlite3
from contextlib import closing, contextmanager
from fcntl import LOCK_EX, LOCK_NB, flock
from functools import lru_cache
from pathlib import Path
from tempfile import gettempdir
from time import monotonic, sleep, time


class MetCache:
    table = "moon_cache"
    lock_suffix = ".locks"

    def __init__(self, path, *, clock=time, wait=sleep):
        self.path = Path(path)
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(self.path.parent, 0o700)
        except OSError:
            pass
        self.clock = clock
        self.wait = wait
        self.capacity = max(1, int(os.getenv("MET_NORWAY_CACHE_CAPACITY", "512")))
        self.locks = self.path.with_suffix(self.path.suffix + self.lock_suffix)
        self.locks.mkdir(exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute(
                f"CREATE TABLE IF NOT EXISTS {self.table} (key TEXT PRIMARY KEY, fetched REAL, expires REAL, value TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS moon_pause (key TEXT PRIMARY KEY, until REAL, reason TEXT)"
            )
            db.execute("CREATE TABLE IF NOT EXISTS moon_freshness (key TEXT PRIMARY KEY, until REAL)")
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
                f"SELECT value FROM {self.table} WHERE key=?", (key,)
            ).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key, value):
        now = self.clock()
        with closing(self.connect()) as db, db:
            db.execute(
                f"DELETE FROM {self.table} WHERE MAX(fetched,expires) < ?",
                (now - 7 * 86400,),
            )
            db.execute(
                f"INSERT OR REPLACE INTO {self.table} VALUES (?,?,?,?)",
                (
                    key,
                    value["fetched"],
                    value["expires"],
                    json.dumps(value, allow_nan=False),
                ),
            )
            db.execute(
                f"""DELETE FROM {self.table} WHERE key IN (
                SELECT key FROM {self.table} ORDER BY fetched DESC LIMIT -1 OFFSET ?
            )""",
                (self.capacity,),
            )
            db.execute("DELETE FROM moon_freshness WHERE until <= ?", (now,))

    def drop(self, key):
        with closing(self.connect()) as db, db:
            db.execute(f"DELETE FROM {self.table} WHERE key=?", (key,))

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

    def remember_gate(self, key, until):
        with closing(self.connect()) as db, db:
            db.execute(
                "INSERT INTO moon_freshness(key,until) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET until=MAX(moon_freshness.until, excluded.until)",
                (key, until),
            )

    def gated_until(self, key):
        with closing(self.connect()) as db:
            row = db.execute("SELECT until FROM moon_freshness WHERE key=? AND until>?", (key, self.clock())).fetchone()
        return row[0] if row else None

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


class MetForecastCache(MetCache):
    table = "forecast_cache"
    lock_suffix = ".forecast-locks"

    def __init__(self, path, **kwargs):
        super().__init__(path, **kwargs)
        self.capacity = 128
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS forecast_gate (key TEXT PRIMARY KEY, until REAL)")

    @contextmanager
    def weather_flight(self, key):
        bucket = hashlib.sha256(key.encode()).digest()[0] % 64
        deadline = monotonic() + 2
        with (self.locks / str(bucket)).open("a") as lock:
            while True:
                try:
                    flock(lock, LOCK_EX | LOCK_NB)
                    break
                except BlockingIOError:
                    if monotonic() >= deadline:
                        yield False
                        return
                    sleep(0.025)
            yield True

    def protect_request(self, key, until, *, reserve=False):
        """Retain request minima even when the corresponding payload is evicted."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = self.clock()
            db.execute("DELETE FROM forecast_gate WHERE until <= ?", (now,))
            row = db.execute("SELECT until FROM forecast_gate WHERE key = ?", (key,)).fetchone()
            if reserve:
                if row:
                    return False
                if db.execute("SELECT count(*) FROM forecast_gate").fetchone()[0] >= 512:
                    return False
            db.execute(
                """INSERT INTO forecast_gate VALUES (?, ?) ON CONFLICT(key)
                   DO UPDATE SET until=MAX(forecast_gate.until, excluded.until)""",
                (key, until),
            )
        return True


@lru_cache(maxsize=4)
def forecast_cache(path):
    return MetForecastCache(path)
