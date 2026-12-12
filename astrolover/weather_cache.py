"""Bounded local forecast storage, indexed by requested coordinates and coverage."""

import json
import os
import sqlite3
import zlib
from collections import OrderedDict
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from datetime import time as day_time
from threading import Lock
from time import monotonic, time
from pathlib import Path
from zoneinfo import ZoneInfo

from astrolover.quota_manager import database_path
from astrolover.sampling import coordinate_key

STALE_RETENTION_SECONDS = 86400
CACHE_SCHEMA = "best-match-weather-v1"


def daily_boundary_date(value, payload, zone):
    offset = payload.get("utc_offset_seconds")
    if offset is not None and (type(offset) is not int or not -86400 < offset < 86400):
        raise ValueError("Décalage quotidien Open-Meteo invalide.")
    if isinstance(value, str):
        return date.fromisoformat(value)
    if offset is None:
        # Older cached responses and offline fixtures can omit the offset.
        return datetime.fromtimestamp(float(value), zone).date()
    boundary = datetime.fromtimestamp(float(value), timezone.utc)
    return (boundary + timedelta(seconds=offset)).date()


@dataclass(frozen=True)
class CachedWeather:
    fetched: float
    payload: dict


class WeatherCache:
    def __init__(self, path=None, *, clock=time):
        self.path = path or database_path()
        Path(self.path).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            os.chmod(Path(self.path).parent, 0o700)
        except OSError:
            pass
        self.clock = clock
        self.memory = OrderedDict()
        self.lock = Lock()
        self.capacity = max(1, int(os.getenv("OPEN_METEO_CACHE_CAPACITY", "500")))
        self.ttls = tuple(
            int(os.getenv(f"OPEN_METEO_TTL_{name}", seconds))
            for name, seconds in (
                ("ONGOING", 1800),
                ("NEXT", 3600),
                ("NEAR", 7200),
                ("FAR", 10800),
            )
        )
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS weather (
                schema TEXT, lat REAL, lon REAL, start TEXT, end TEXT, fetched REAL,
                tz TEXT, data BLOB, PRIMARY KEY(schema,lat,lon,start,end)
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS weather_fetched ON weather(fetched)")
            db.execute("""CREATE TABLE IF NOT EXISTS cancelled_searches (
                token TEXT PRIMARY KEY, expires REAL
            )""")

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def expires(self, fetched, day, tz, payload=None):
        zone = ZoneInfo(tz)
        local = datetime.fromtimestamp(self.clock(), zone)
        delta = (day - local.date()).days
        if delta < 0:
            return fetched + self.ttls[0]
        if delta > 0:
            return fetched + self.ttls[2 if delta <= 2 else 3]

        sunset = datetime.combine(day, day_time(18), zone).timestamp()
        if payload:
            for value, boundary in zip(
                payload["daily"]["time"], payload["daily"]["sunset"]
            ):
                solar_day = daily_boundary_date(value, payload, zone)
                if solar_day == day and boundary is not None:
                    sunset = float(boundary)
                    break
        ongoing_expiry = fetched + self.ttls[0]
        if self.clock() >= sunset:
            return ongoing_expiry
        next_expiry = fetched + self.ttls[1]
        return min(next_expiry, max(sunset, ongoing_expiry))

    def get(self, coord, day, *, stale=False, stats=None):
        coord = coordinate_key(*coord)
        key = (*coord, day)
        now = self.clock()
        with self.lock:
            item = self.memory.get(key)
            if (
                item
                and self.expires(
                    item.fetched, day, item.payload["timezone"], item.payload
                )
                > now
            ):
                self.memory.move_to_end(key)
                return item
        before = monotonic()
        with closing(self.connect()) as db:
            row = db.execute(
                """SELECT fetched,tz,data FROM weather
                WHERE schema=? AND lat=? AND (lon=? OR (?=-180 AND lon=180)) AND start<=? AND end>?
                AND fetched>? ORDER BY fetched DESC LIMIT 1""",
                (
                    CACHE_SCHEMA,
                    *coord,
                    coord[1],
                    day.isoformat(),
                    day.isoformat(),
                    now - max(self.ttls) - STALE_RETENTION_SECONDS,
                ),
            ).fetchone()
        if stats is not None:
            stats["sqlite_seconds"] = (
                stats.get("sqlite_seconds", 0) + monotonic() - before
            )
        if row is None:
            return None
        item = CachedWeather(row[0], json.loads(zlib.decompress(row[2])))
        if not stale and self.expires(item.fetched, day, row[1], item.payload) <= now:
            return None
        with self.lock:
            self.memory[key] = item
            self.memory.move_to_end(key)
            while len(self.memory) > min(self.capacity, 96):
                self.memory.popitem(last=False)
        return item

    def put_many(self, rows, start, end, *, stats=None):
        now = self.clock()
        prepared = [
            (
                CACHE_SCHEMA,
                *coordinate_key(*coord),
                start.isoformat(),
                end.isoformat(),
                now,
                payload["timezone"],
                zlib.compress(json.dumps(payload, separators=(",", ":")).encode(), 3),
            )
            for coord, payload in rows
        ]
        before = monotonic()
        with closing(self.connect()) as db, db:
            db.executemany(
                "INSERT OR REPLACE INTO weather VALUES (?,?,?,?,?,?,?,?)", prepared
            )
            db.execute(
                "DELETE FROM weather WHERE fetched<=?",
                (now - max(self.ttls) - STALE_RETENTION_SECONDS,),
            )
            db.execute(
                """DELETE FROM weather WHERE rowid IN (
                SELECT rowid FROM weather ORDER BY fetched DESC, rowid DESC LIMIT -1 OFFSET ?
            )""",
                (self.capacity,),
            )
        if stats is not None:
            stats["sqlite_seconds"] = (
                stats.get("sqlite_seconds", 0) + monotonic() - before
            )
        touched = {(row[1], row[2]) for row in prepared}
        with self.lock:
            for key in list(self.memory):
                if key[:2] in touched:
                    del self.memory[key]
        return now

    def coordinates(self, day, latitude, radius_km, *, stats=None):
        now = self.clock()
        span = radius_km / 110
        before = monotonic()
        with closing(self.connect()) as db:
            rows = db.execute(
                """SELECT lat,lon,MAX(fetched),tz FROM weather
                WHERE schema=? AND start<=? AND end>? AND lat BETWEEN ? AND ?
                AND fetched>? GROUP BY lat,lon,tz ORDER BY lat,lon""",
                (
                    CACHE_SCHEMA,
                    day.isoformat(),
                    day.isoformat(),
                    latitude - span,
                    latitude + span,
                    now - max(self.ttls),
                ),
            ).fetchall()
        if stats is not None:
            stats["sqlite_seconds"] = (
                stats.get("sqlite_seconds", 0) + monotonic() - before
            )
        return tuple(
            dict.fromkeys(
                coordinate_key(lat, lon)
                for lat, lon, _, _ in rows
                if self.get((lat, lon), day, stats=stats) is not None
            )
        )

    def known_timezone(self, coord):
        latitude, longitude = coordinate_key(*coord)
        with closing(self.connect()) as db:
            row = db.execute(
                """SELECT tz FROM weather WHERE schema=? AND lat=?
                   AND (lon=? OR (?=-180 AND lon=180)) ORDER BY fetched DESC LIMIT 1""",
                (CACHE_SCHEMA, latitude, longitude, longitude),
            ).fetchone()
        return row[0] if row else None

    def cancel_search(self, token):
        now = self.clock()
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM cancelled_searches WHERE expires<=?", (now,))
            db.execute(
                "INSERT OR IGNORE INTO cancelled_searches VALUES (?,?)",
                (token, now + 600),
            )

    def is_cancelled(self, token):
        with closing(self.connect()) as db:
            return (
                db.execute(
                    "SELECT 1 FROM cancelled_searches WHERE token=? AND expires>?",
                    (token, self.clock()),
                ).fetchone()
                is not None
            )
