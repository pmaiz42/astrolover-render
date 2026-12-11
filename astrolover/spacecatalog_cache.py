"""Persistence and admission control for the global astronomical calendar."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from fcntl import LOCK_EX, LOCK_NB, flock
from functools import lru_cache
from pathlib import Path
from tempfile import gettempdir
from time import monotonic, sleep, time


class CalendarUnavailable(Exception):
    """A transient calendar failure isolated from the other providers."""


class CalendarCache:
    def __init__(self, directory, *, clock=time):
        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.clock = clock
        self.elapsed = monotonic if clock is time else clock
        self.boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        self.capacity = max(1, int(os.getenv("SPACECATALOG_CACHE_BLOCKS", "120")))
        self.bytes_limit = max(1024, int(os.getenv("SPACECATALOG_CACHE_BYTES", str(16 * 1024**2))))
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS intervals (
                namespace TEXT, family TEXT, start REAL, end REAL, fetched REAL,
                expires REAL, size INTEGER, data TEXT,
                PRIMARY KEY(namespace,family,start,end))""")
            db.execute("""CREATE TABLE IF NOT EXISTS sends (sent REAL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS pause (id INTEGER PRIMARY KEY, until REAL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS boot (id INTEGER PRIMARY KEY, token TEXT)""")

    def connect(self):
        return sqlite3.connect(self.directory / "events.sqlite3", timeout=0.5)

    @contextmanager
    def flight(self):
        with (self.directory / "dispatch.lock").open("a") as lock:
            deadline = monotonic() + 4
            while True:
                try:
                    flock(lock, LOCK_EX | LOCK_NB)
                    break
                except BlockingIOError:
                    if monotonic() >= deadline:
                        raise CalendarUnavailable("busy") from None
                    sleep(0.04)
            yield

    def rows(self, namespace, family, start, end):
        with closing(self.connect()) as db:
            result = db.execute(
                """SELECT data FROM intervals WHERE namespace=? AND family=?
                   AND start<? AND end>? ORDER BY fetched DESC""",
                (namespace, family, end, start),
            ).fetchall()
        return [json.loads(row[0]) for row in result]

    def put(self, namespace, family, row):
        data = json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        with closing(self.connect()) as db, db:
            db.execute("""INSERT OR REPLACE INTO intervals VALUES (?,?,?,?,?,?,?,?)""",
                       (namespace, family, row["start"], row["end"], row["fetched"],
                        row["expires"], len(data.encode()), data))
            db.execute("""DELETE FROM intervals WHERE rowid IN (
                SELECT rowid FROM (
                    SELECT rowid, row_number() OVER recent AS count, sum(size) OVER recent AS bytes
                    FROM intervals WINDOW recent AS (ORDER BY fetched DESC,rowid DESC
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW))
                WHERE count>? OR bytes>?)""", (self.capacity, self.bytes_limit))

    def drop(self, namespace, family, start, end):
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM intervals WHERE namespace=? AND family=? AND start=? AND end=?",
                       (namespace, family, start, end))

    def reserve(self):
        now = self.elapsed()
        ceiling = max(1, min(40, int(os.getenv("SPACECATALOG_REQUESTS_PER_MINUTE", "40"))))
        rebooted = False
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            boot = db.execute("SELECT token FROM boot WHERE id=1").fetchone()
            if boot and boot[0] != self.boot:
                db.execute("DELETE FROM sends")
                db.execute("INSERT INTO sends VALUES (?)", (now,))
                # Prevent any sends until a full quota window has elapsed.
                db.execute("""INSERT INTO pause VALUES (1,?) ON CONFLICT(id)
                              DO UPDATE SET until=MAX(until,excluded.until)""",
                           (self.clock() + 60,))
                rebooted = True
            db.execute("INSERT OR REPLACE INTO boot VALUES (1,?)", (self.boot,))
            if not rebooted:
                pause = db.execute("SELECT until FROM pause WHERE id=1").fetchone()
                db.execute("DELETE FROM sends WHERE sent<=?", (now - 60,))
                if (pause and pause[0] > self.clock()) or db.execute("SELECT COUNT(*) FROM sends").fetchone()[0] >= ceiling:
                    raise CalendarUnavailable("rate_limit")
                db.execute("INSERT INTO sends VALUES (?)", (now,))
        if rebooted:
            raise CalendarUnavailable("rate_limit")

    def suspend(self, until):
        with closing(self.connect()) as db, db:
            db.execute("""INSERT INTO pause VALUES (1,?) ON CONFLICT(id)
                          DO UPDATE SET until=MAX(pause.until,excluded.until)""", (until,))


@lru_cache(maxsize=1)
def calendar_cache():
    default = Path(gettempdir()) / f"astrolover-spacecatalog-{os.getuid()}"
    return CalendarCache(os.getenv("SPACECATALOG_CACHE_DIR") or default)
