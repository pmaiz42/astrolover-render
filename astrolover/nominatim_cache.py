"""Coordinate public reverse geocoding across workers on one Linux host."""

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import closing, contextmanager
from fcntl import LOCK_EX, LOCK_NB, flock
from functools import lru_cache
from pathlib import Path
from tempfile import gettempdir
from time import monotonic, sleep, time

MIN_INTERVAL = 1.2
CRASH_COOLDOWN = 10
WAIT_IDENTICAL = 1.5
CAPACITY = 5000
POSITIVE_TTL = 30 * 86400
NEGATIVE_TTL = 86400


class GeocodeUnavailable(Exception):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


class GeocodeCache:
    def __init__(self, directory, *, clock=time, elapsed=monotonic, wait=sleep):
        self.clock, self.elapsed, self.wait = clock, elapsed, wait
        self.boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        directory = Path(directory)
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = directory / "locations.sqlite3"
        self.lock_path = directory / "dispatch.lock"
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS configuration (id INTEGER PRIMARY KEY, secret BLOB NOT NULL)")
            db.execute("INSERT OR IGNORE INTO configuration VALUES (1, ?)", (secrets.token_bytes(32),))
            self.secret = db.execute("SELECT secret FROM configuration WHERE id=1").fetchone()[0]
            db.execute("""CREATE TABLE IF NOT EXISTS locations
                          (key TEXT PRIMARY KEY, fetched REAL, expires REAL, data TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS location_age ON locations(fetched)")
            db.execute("CREATE INDEX IF NOT EXISTS location_expiry ON locations(expires)")
            db.execute("""CREATE TABLE IF NOT EXISTS dispatch
                          (id INTEGER PRIMARY KEY, boot TEXT, key TEXT, until REAL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS suspension
                          (provider TEXT PRIMARY KEY, until REAL)""")

    def connect(self):
        return sqlite3.connect(self.path, timeout=0.2)

    def digest(self, value):
        data = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
        return hmac.new(self.secret, data, hashlib.sha256).hexdigest()

    def lookup(self, key):
        with closing(self.connect()) as db:
            row = db.execute(
                "SELECT data FROM locations WHERE key=? AND expires>?",
                (key, self.clock()),
            ).fetchone()
        return json.loads(row[0]) if row else None

    @contextmanager
    def dispatch_lock(self):
        with self.lock_path.open("a") as lock:
            try:
                flock(lock, LOCK_EX | LOCK_NB)
            except BlockingIOError:
                yield False
            else:
                yield True

    def active_key(self):
        with closing(self.connect()) as db:
            row = db.execute("SELECT boot,key FROM dispatch WHERE id=1").fetchone()
        return row[1] if row and row[0] == self.boot else None

    def await_shared(self, key):
        since = self.elapsed()
        until = since + WAIT_IDENTICAL
        saw_owner = False
        while self.elapsed() < until:
            cached = self.lookup(key)
            if cached is not None:
                return cached
            active = self.active_key()
            if active == key:
                saw_owner = True
            elif active is not None or saw_owner or self.elapsed() - since >= 0.1:
                break
            self.wait(min(0.05, max(0, until - self.elapsed())))
        # The owner can publish the result between lookup() and active_key().
        cached = self.lookup(key)
        if cached is not None:
            return cached
        raise GeocodeUnavailable("busy")

    def admit(self, key, provider):
        now = self.elapsed()
        with closing(self.connect()) as db, db:
            pause = db.execute("SELECT until FROM suspension WHERE provider=?", (provider,)).fetchone()
            if pause and (pause[0] is None or pause[0] > self.clock()):
                raise GeocodeUnavailable("suspended")
            row = db.execute("SELECT boot,until FROM dispatch WHERE id=1").fetchone()
            if row and row[0] != self.boot:
                db.execute("UPDATE dispatch SET boot=?,key=NULL,until=? WHERE id=1", (self.boot, now + CRASH_COOLDOWN))
                return None
            if row and row[1] > now:
                return None
            db.execute("INSERT OR REPLACE INTO dispatch VALUES (1,?,?,?)", (self.boot, key, now + CRASH_COOLDOWN))
        return now

    def finish(self, *, uncertain=False):
        until = self.elapsed() + (CRASH_COOLDOWN if uncertain else MIN_INTERVAL)
        with closing(self.connect()) as db, db:
            db.execute("UPDATE dispatch SET key=NULL,until=? WHERE id=1", (until,))

    def suspend(self, provider, until):
        with closing(self.connect()) as db, db:
            db.execute("INSERT OR REPLACE INTO suspension VALUES (?,?)", (provider, until))

    def store(self, key, result, *, missing):
        now = self.clock()
        ttl = NEGATIVE_TTL if missing else POSITIVE_TTL
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM locations WHERE expires<=?", (now,))
            db.execute("INSERT OR REPLACE INTO locations VALUES (?,?,?,?)",
                       (key, now, now + ttl, json.dumps(result, ensure_ascii=False)))
            db.execute("""DELETE FROM locations WHERE key IN (
                          SELECT key FROM locations ORDER BY fetched DESC, rowid DESC
                          LIMIT -1 OFFSET ?)""", (CAPACITY,))


@lru_cache(maxsize=1)
def geocode_cache():
    directory = os.getenv("NOMINATIM_CACHE_DIR") or str(
        Path(gettempdir()) / f"astrolover-nominatim-{os.getuid()}"
    )
    return GeocodeCache(directory)
