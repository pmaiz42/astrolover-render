"""Atomic rolling Open-Meteo budgets, shared by workers on one host."""

import logging
import math
import os
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import gettempdir
from time import time

LOG = logging.getLogger(__name__)

WINDOWS = (
    ("MINUTE", 60, 450),
    ("HOUR", 3600, 3750),
    ("DAY", 86400, 7500),
    ("MONTH", 31 * 86400, 225000),
)


def database_path():
    return os.getenv(
        "OPEN_METEO_DB",
        str(Path(gettempdir()) / f"astrolover-open-meteo-v2-{os.getuid()}.sqlite3"),
    )


class QuotaUnavailable(Exception):
    def __init__(self, retry_after=None):
        self.retry_after = retry_after
        super().__init__("Open-Meteo limite temporairement les nouvelles requêtes.")


@dataclass(frozen=True)
class Reservation:
    id: int
    locations: int
    units: float
    windows: tuple


def _number(headers, name, maximum):
    raw = headers.get(name)
    if not isinstance(raw, (str, int, float)):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) and 0 <= value <= maximum else None


def _window(headers):
    value = str(headers.get("X-RateLimit-Window", "")).strip().lower()
    aliases = {"minute": 60, "hour": 3600, "day": 86400, "month": 31 * 86400}
    if value in aliases:
        return aliases[value]
    match = re.fullmatch(r"(\d{1,8})\s*([smhd]?)", value)
    if not match:
        return 0
    seconds = int(match[1]) * {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[match[2]]
    return seconds if 0 < seconds <= WINDOWS[-1][1] else 0


def _reset(headers, now):
    reset = _number(headers, "X-RateLimit-Reset", 10**14)
    if reset is None:
        return None
    if reset >= 10**12:
        reset /= 1000
    window = _window(headers)
    # Reset is an absolute timestamp. Ignore expired or implausibly distant values.
    return reset if now < reset <= now + (window or WINDOWS[-1][1]) + 60 else None


class QuotaManager:
    def __init__(self, path=None, *, clock=time):
        self.path = path or database_path()
        self.clock = clock
        self.limits = tuple(
            (seconds, int(os.getenv(f"OPEN_METEO_LIMIT_{label}", default)))
            for label, seconds, default in WINDOWS
        )
        with closing(self.connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS quota_attempts (
                at REAL, locations INTEGER, units REAL, search INTEGER
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS quota_time ON quota_attempts(at)")
            db.execute("""CREATE TABLE IF NOT EXISTS quota_pause (
                id INTEGER PRIMARY KEY CHECK(id=1), until REAL, strikes INTEGER
            )""")

            columns = {
                column[1] for column in db.execute("PRAGMA table_info(quota_attempts)")
            }
            if "settled" not in columns:
                db.execute(
                    "ALTER TABLE quota_attempts ADD COLUMN settled INTEGER NOT NULL DEFAULT 1"
                )
            if "reported" not in columns:
                db.execute(
                    "ALTER TABLE quota_attempts ADD COLUMN reported INTEGER NOT NULL DEFAULT 0"
                )
            db.execute("""CREATE TABLE IF NOT EXISTS quota_upstream (
                window INTEGER, reset REAL, remaining REAL, reported_limit REAL,
                PRIMARY KEY(window, reset)
            )""")

    def connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def _remaining(self, db, now, search):
        available = []
        for seconds, limit in self.limits:
            total, searches = db.execute(
                """SELECT COALESCE(SUM(units),0), COALESCE(SUM(units*search),0)
                FROM quota_attempts WHERE at > ?""",
                (now - seconds,),
            ).fetchone()
            available.append(limit - total)
            if search:
                available.append(math.floor(limit * 0.8) - searches)
        return max(0, min(available))

    def authorize(self, locations, *, search=False, allow_partial=False):
        # Use reserve/reconcile when a response is available. This helper records estimates only.
        reservation = self.reserve(
            locations, search=search, allow_partial=allow_partial
        )
        self.reconcile(reservation, {})
        return reservation.locations

    def reserve(self, locations, *, search=False, allow_partial=False):
        now = self.clock()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            pause = db.execute("SELECT until FROM quota_pause WHERE id=1").fetchone()
            if pause and pause[0] > now:
                LOG.debug("open_meteo local_suspension until=%s", pause[0])
                raise QuotaUnavailable(math.ceil(pause[0] - now))
            db.execute(
                "DELETE FROM quota_attempts WHERE at <= ?", (now - WINDOWS[-1][1],)
            )
            db.execute("DELETE FROM quota_upstream WHERE reset <= ?", (now,))
            upstream = db.execute(
                "SELECT window, reset, remaining, reported_limit FROM quota_upstream"
            ).fetchall()
            local = self._remaining(db, now, search)
            learned = db.execute(
                """SELECT COALESCE(MAX(units * 1.0 / locations),1)
                FROM quota_attempts WHERE at>? AND reported=1 AND locations>0""",
                (now - 3600,),
            ).fetchone()[0]
            per_location = max(1, learned)
            balances = [
                (reset, balance - (limit * 0.2 if search and limit is not None else 0))
                for _, reset, balance, limit in upstream
            ]
            granted = min(
                locations,
                *(
                    max(0, math.floor(balance / per_location + 1e-9))
                    for balance in [local, *(balance for _, balance in balances)]
                ),
            )
            if not granted or (granted != locations and not allow_partial):
                needed = (1 if allow_partial else locations) * per_location
                resets = [reset for reset, balance in balances if balance < needed]
                LOG.debug("open_meteo %s", "known_upstream_budget" if resets else "local_budget")
                raise QuotaUnavailable(math.ceil(max(resets) - now) if resets else None)
            units = granted * per_location
            cursor = db.execute(
                "INSERT INTO quota_attempts(at,locations,units,search,settled) VALUES (?,?,?,?,0)",
                (now, granted, units, int(search)),
            )
            db.execute("UPDATE quota_upstream SET remaining = remaining - ?", (units,))
            return Reservation(
                cursor.lastrowid,
                granted,
                units,
                tuple((window, reset) for window, reset, _, _ in upstream),
            )

    def release(self, reservation):
        """Remove a reservation when cancellation prevented the HTTP attempt."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            deleted = db.execute(
                "DELETE FROM quota_attempts WHERE rowid=? AND settled=0",
                (reservation.id,),
            )
            if deleted.rowcount:
                db.executemany(
                    """UPDATE quota_upstream SET remaining=remaining+?
                               WHERE window=? AND reset=?""",
                    (
                        (reservation.units, window, reset)
                        for window, reset in reservation.windows
                    ),
                )

    @staticmethod
    def reported_cost(headers):
        return _number(headers, "X-RateLimit-Cost", 10**9)

    def reconcile(self, reservation, headers):
        """Settle exactly one reservation and tighten the upstream budget if reported."""
        now = self.clock()
        cost = self.reported_cost(headers)
        remaining = _number(headers, "X-RateLimit-Remaining", 10**9)
        limit = _number(headers, "X-RateLimit-Limit", 10**9)
        reset = _reset(headers, now)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            units = reservation.units if cost is None else cost
            updated = db.execute(
                "UPDATE quota_attempts SET units=?, settled=1, reported=? WHERE rowid=? AND settled=0",
                (units, cost is not None, reservation.id),
            )
            if not updated.rowcount:
                return units
            if units > reservation.units:
                db.execute(
                    "UPDATE quota_upstream SET remaining = MAX(0, remaining - ?) WHERE reset > ?",
                    (units - reservation.units, now),
                )
            if (
                reset is not None
                and remaining is not None
                and (limit is None or remaining <= limit)
            ):
                pending = db.execute(
                    "SELECT COALESCE(SUM(units),0) FROM quota_attempts WHERE settled=0 AND at > ?",
                    (now - 120,),
                ).fetchone()[0]
                # Concurrent replies can arrive out of order. Never replenish an active window
                # with a larger snapshot, and leave room for requests still in flight.
                db.execute(
                    """INSERT INTO quota_upstream VALUES (?, ?, ?, ?)
                    ON CONFLICT(window, reset) DO UPDATE SET
                    remaining=MIN(quota_upstream.remaining, excluded.remaining),
                    reported_limit=COALESCE(excluded.reported_limit, quota_upstream.reported_limit)""",
                    (_window(headers), reset, max(0, remaining - pending), limit),
                )
            return units

    def snapshot(self, seconds=86400):
        with closing(self.connect()) as db:
            http, locations, units = db.execute(
                """SELECT COUNT(*), COALESCE(SUM(locations),0), COALESCE(SUM(units),0)
                FROM quota_attempts WHERE at > ?""",
                (self.clock() - seconds,),
            ).fetchone()
        return dict(http_requests=http, locations=locations, quota_units=units)

    def blocked(self, response):
        now = self.clock()
        delay = retry_delay(response, now)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT until,strikes FROM quota_pause WHERE id=1"
            ).fetchone()
            strikes = (
                min(7, previous[1] + 1) if previous and now - previous[0] < 3600 else 1
            )
            until = now + (
                delay if delay is not None else min(900, 15 * 2 ** (strikes - 1))
            )
            if previous:
                until = max(until, previous[0])
            db.execute(
                "INSERT OR REPLACE INTO quota_pause VALUES (1,?,?)", (until, strikes)
            )
        LOG.warning("open_meteo upstream_http_429 until=%s", until)
        return QuotaUnavailable(math.ceil(until - now))


def retry_delay(response, now):
    header = response.headers.get("Retry-After", "").strip()
    reset = _reset(response.headers, now)
    candidates = [reset - now] if reset is not None else []
    if header:
        try:
            candidates.append(
                float(header)
                if header.isdecimal()
                else parsedate_to_datetime(header).timestamp() - now
            )
        except (TypeError, ValueError, OverflowError):
            pass
    try:
        body = response.json()
    except ValueError:
        body = {}
    if isinstance(body, dict):
        for key in ("retry_after", "retry_after_seconds"):
            value = body.get(key)
            if isinstance(value, (int, float)) and math.isfinite(value):
                candidates.append(value)
        reason = str(body.get("reason", ""))
        match = re.search(
            r"(?:retry|try again|wait)(?:\s+again)?\s+(?:in|after|for)\s+(\d+)\s*(seconds?|minutes?|hours?|days?)",
            reason,
            re.I,
        )
        if match:
            candidates.append(
                int(match[1])
                * {"s": 1, "m": 60, "h": 3600, "d": 86400}[match[2][0].lower()]
            )
        elif not candidates:
            limit = re.search(
                r"\b(minutely|minute|hourly|hour|daily|day|monthly|month)\b",
                reason,
                re.I,
            )
            if limit:
                period = limit[1].lower()
                candidates.append(
                    31 * 86400
                    if period.startswith("month")
                    else {"m": 60, "h": 3600, "d": 86400}[period[0]]
                )
    return max(1, math.ceil(max(candidates))) if candidates else None
