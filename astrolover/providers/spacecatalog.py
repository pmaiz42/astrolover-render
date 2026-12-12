"""Fetch global event intervals on demand and keep normalized UTC data."""

from datetime import date, datetime, time, timedelta, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
import json
import os
import sqlite3
from zoneinfo import ZoneInfo

import requests

from astrolover.spacecatalog_cache import CalendarUnavailable, calendar_cache

API_URL = "https://spacecatalog.org/api/v1/events"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
KINDS = ("moon", "shower", "eclipse", "conjunction", "opposition", "elongation", "season", "flyby")
FAMILIES = {
    "computed": tuple(kind for kind in KINDS if kind not in ("shower", "flyby")),
    "showers": ("shower",),
    "flybys": ("flyby",),
}
TTLS = {"computed": 30 * 86400, "showers": 7 * 86400, "flybys": 6 * 3600}
STALE = {"computed": 7 * 86400, "showers": 86400, "flybys": 86400}
LIMIT = 500
MAX_REQUESTS = 12
MAX_SPLITS = 2
UTC = timezone.utc
CACHE_HEADERS = ("Cache-Control", "Expires", "Date", "Age", "ETag", "Last-Modified", "Vary")
# The backend always does a JSON GET with no Next.js navigation headers.
FIXED_VARY = {
    "accept-encoding", "rsc", "next-router-state-tree", "next-router-prefetch",
    "next-router-segment-prefetch",
}


def _instant(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Date sans fuseau")
    return parsed.timestamp()


def _iso(value):
    return datetime.fromtimestamp(value, UTC).isoformat()


def _unix(day, zone=UTC):
    return datetime.combine(day, time.min, zone).timestamp()


def _monthly(start, end):
    current = datetime.fromtimestamp(start, UTC).date().replace(day=1)
    while _unix(current) < end:
        following = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
        yield _unix(current), _unix(following)
        current = following


def _chunks(start, end):
    while start < end:
        following = min(end, start + 7 * 86400)
        yield start, following
        start = following


def _missing(start, end, intervals):
    cursor = start
    for left, right in sorted(intervals):
        if right <= cursor or left >= end:
            continue
        if left > cursor:
            yield cursor, left
        cursor = max(cursor, right)
        if cursor >= end:
            return
    if cursor < end:
        yield cursor, end


def _http_date(value):
    try:
        parsed = parsedate_to_datetime(value)
        return parsed.timestamp() if parsed.tzinfo else None
    except (TypeError, ValueError, OverflowError):
        return None


def _seconds(value):
    return int(value) if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 12 else None


def _policy(headers, now, default):
    directives = {}
    for part in headers.get("Cache-Control", "").split(","):
        name, _, value = part.strip().partition("=")
        directives[name.lower()] = value.strip('"')
    max_age = _seconds(directives.get("s-maxage", directives.get("max-age")))
    expires = _http_date(headers.get("Expires"))
    origin = _http_date(headers.get("Date"))
    age = max(_seconds(headers.get("Age")) or 0, now - origin if origin is not None else 0)
    if max_age is not None:
        expiry = now + max(0, max_age - age)
    elif expires is not None:
        expiry = min(expires, now + max(0, expires - origin - age)) if origin is not None else expires
    else:
        expiry = now + default
    if "no-cache" in directives:
        expiry = now
    vary = {value.strip().lower() for value in headers.get("Vary", "").split(",")} - {""}
    store = not ({"no-store", "private"} & directives.keys()) and vary <= FIXED_VARY
    stale_allowed = not ({"no-cache", "must-revalidate", "proxy-revalidate", "s-maxage"} & directives.keys())
    stale_seconds = _seconds(directives.get("stale-if-error"))
    if stale_seconds is not None and "no-cache" not in directives:
        stale_allowed = True
    return expiry, store, stale_allowed, stale_seconds


def _identity(event):
    if isinstance(event.get("id"), (str, int)) and event["id"] != "":
        return event["kind"], event["id"]
    return event["kind"], event["time"], event["title"], event.get("url"), event.get("signature")


def _normalize(payload, kinds, start, end):
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise CalendarUnavailable("invalid_response")
    raw = payload["events"]
    meta = payload.get("meta")
    meta = meta if isinstance(meta, dict) else {}
    events = {}
    ignored = 0
    by_kind = set(kinds)
    for item in raw:
        try:
            if not isinstance(item, dict) or not isinstance(item.get("title"), str) or not isinstance(item.get("time"), str):
                raise ValueError
            instant = _instant(item["time"])
            if item.get("kind") not in by_kind:
                raise ValueError
            if not start <= instant < end:
                continue
        except (ValueError, TypeError, OverflowError, OSError):
            ignored += 1
            continue
        event = {key: item.get(key) for key in ("id", "kind", "title", "url", "source")}
        event["time"] = _iso(instant)
        if not isinstance(event["url"], str):
            event["url"] = None
        if event["id"] is None or not isinstance(event["id"], (str, int)) or event["id"] == "":
            identity = [item.get(key) for key in ("body", "bodies", "position", "circumstances")]
            event["signature"] = sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
        events[_identity(event)] = event
    return {
        "events": list(events.values()), "ignored": ignored,
        "release": payload.get("release"), "attribution": payload.get("attribution"),
        "jpl": meta.get("close_approaches"),
        "truncated": (len(raw) >= LIMIT or bool(meta.get("truncated") or payload.get("truncated"))),
    }


def _jpl_span(meta, start, end):
    if not isinstance(meta, dict):
        return []
    first = meta.get("covers_from") or meta.get("coverage_start") or meta.get("from")
    last = meta.get("covers_through") or meta.get("coverage_end") or meta.get("to")
    try:
        left = _unix(date.fromisoformat(first)) if len(first) == 10 else _instant(first)
        right = _unix(date.fromisoformat(last) + timedelta(days=1)) if len(last) == 10 else _instant(last)
    except (TypeError, ValueError, OverflowError):
        return []
    return [[max(start, left), min(end, right)]] if max(start, left) < min(end, right) else []


def _send(cache, start, end, kinds, validators, budget):
    if budget[0] == 0:
        raise CalendarUnavailable("request_budget")
    cache.reserve()
    budget[0] -= 1
    params = [("from", _iso(start)), ("to", _iso(end)), ("format", "json"), ("limit", str(LIMIT))]
    params.extend(("kind", kind) for kind in kinds)
    try:
        response = requests.get(API_URL, params=params, headers=validators, timeout=(2, 4), allow_redirects=False)
    except requests.RequestException as error:
        cache.suspend(cache.clock() + 30)
        raise CalendarUnavailable("network") from error
    now = cache.clock()
    headers = response.headers
    status = response.status_code
    body = getattr(response, "content", b"")
    if isinstance(body, (bytes, bytearray)) and len(body) > MAX_RESPONSE_BYTES:
        cache.suspend(now + 60)
        raise CalendarUnavailable("response_too_large")
    retry = headers.get("Retry-After")
    seconds = _seconds(retry)
    if status == 429 or retry and status >= 400:
        until = now + seconds if seconds is not None else _http_date(retry)
        cache.suspend(max(now + 1, until if until is not None else now + 60))
    elif status not in (200, 304):
        cache.suspend(now + 30)
    if _seconds(headers.get("X-RateLimit-Remaining")) == 0:
        cache.suspend(now + 60)
    if status not in (200, 304):
        raise CalendarUnavailable(f"http_{status}")
    return response, now


def _retrieve(cache, namespace, families, start, end, prior, budget, records,
              depth=0, *, requested=None):
    kinds = tuple(kind for family in families for kind in FAMILIES[family])
    validators = {}
    previous = next(iter(prior.values()), None)
    if previous and all(row and row.get("representation") == list(kinds)
                        and row["headers"] == previous["headers"] for row in prior.values()):
        for source, conditional in (("ETag", "If-None-Match"), ("Last-Modified", "If-Modified-Since")):
            if previous["headers"].get(source):
                validators[conditional] = previous["headers"][source]
    response, now = _send(cache, start, end, kinds, validators, budget)
    headers = {key: response.headers[key] for key in CACHE_HEADERS if key in response.headers}
    normalized = None
    recovery_error = None
    if response.status_code == 304:
        if not validators:
            raise CalendarUnavailable("unexpected_304")
        headers = {**{k: v for k, v in previous["headers"].items() if k not in ("Date", "Age")}, **headers}
    else:
        try:
            normalized = _normalize(response.json(), kinds, start, end)
        except (ValueError, TypeError) as error:
            cache.suspend(now + 30)
            raise CalendarUnavailable("invalid_response") from error
        if requested and "flybys" in families and len(families) > 1:
            left, right = max(start, requested[0]), min(end, requested[1])
            flyby_spans = _jpl_span(normalized["jpl"], left, right)
            truncated = normalized["truncated"] or normalized["ignored"]
            if truncated or list(_missing(left, right, flyby_spans)):
                stable = tuple(family for family in families if family != "flybys")
                try:
                    if truncated:
                        _retrieve(cache, namespace, stable, start, end, {}, budget, records)
                    for a, b in _chunks(left, right):
                        _retrieve(cache, namespace, ("flybys",), a, b, {}, budget, records)
                except CalendarUnavailable as error:
                    # The group still contains valid events if admission or recovery fails.
                    recovery_error = error
                if truncated and recovery_error is None:
                    return
                if not truncated and recovery_error is None:
                    families = stable

        if recovery_error is None and normalized["truncated"] and depth < MAX_SPLITS and budget[0] >= 2 and end - start > 2:
            midpoint = (start + end) / 2
            # Keep the parent as a fallback if subdivision fails partway.
            for left, right in ((start, midpoint), (midpoint, end)):
                try:
                    _retrieve(cache, namespace, families, left, right, {}, budget, records, depth + 1)
                except CalendarUnavailable:
                    break

    for family in families:
        ttl = max(0, int(os.getenv(f"SPACECATALOG_{family.upper()}_TTL", str(TTLS[family]))))
        expires, store, stale, stale_cap = _policy(headers, now, ttl)
        if normalized is None:
            row = dict(prior[family])
        else:
            complete = not normalized["truncated"] and not normalized["ignored"]
            spans = (_jpl_span(normalized["jpl"], start, end) if family == "flybys"
                     else [[start, end]]) if complete else []
            row = {**normalized, "start": start, "end": end, "spans": spans,
                   "events": [e for e in normalized["events"] if e["kind"] in FAMILIES[family]]}
        if row["truncated"]:
            expires = min(expires, now + 600)
        stale_ttl = STALE[family] if stale_cap is None else min(STALE[family], stale_cap)
        row.update(fetched=now, expires=expires if store else now, headers=headers,
                   reusable=store,
                   stale_until=expires + stale_ttl if stale and store else expires,
                   representation=list(kinds), live=True, family=family)
        if store:
            cache.put(namespace, family, {**row, "live": False})
        else:
            cache.drop(namespace, family, start, end)
        records[family].append(row)
    if recovery_error is not None:
        raise recovery_error


def _calendar(cache, start, end, *, browser_window=False):
    namespace = json.dumps([API_URL, 1, FAMILIES, "json", LIMIT], sort_keys=True)
    records = {family: [] for family in FAMILIES}

    def plan():
        tasks = {}
        now = cache.clock()
        for left, right in _monthly(start, end):
            begin, finish = max(left, start), min(right, end)
            prior = {family: cache.rows(namespace, family, left, right) for family in FAMILIES}
            for family, rows in prior.items():
                records[family].extend(rows)
            if all(not rows for rows in prior.values()):
                tasks[left, right] = dict.fromkeys(FAMILIES)
                continue
            gaps = {}
            for family, rows in prior.items():
                fresh = [(row["start"], row["end"]) for row in rows if row["expires"] > now]
                gaps[family] = list(_missing(begin, finish, fresh))
            edges = sorted({edge for intervals in gaps.values() for span in intervals for edge in span})
            for a, b in zip(edges, edges[1:]):
                missing = tuple(family for family, spans in gaps.items()
                                if any(x <= a and b <= y for x, y in spans))
                if missing:
                    tasks[a, b] = {
                        family: next((row for row in prior[family] if row["start"] == a and row["end"] == b), None)
                        for family in missing
                    }

        merged = {}
        for (a, b), selection in sorted(tasks.items()):
            if merged:
                (x, y), earlier = next(reversed(merged.items()))
                if y == a and b - x <= 7 * 86400 and selection.keys() == earlier.keys():
                    del merged[x, y]
                    merged[x, b] = dict.fromkeys(selection)
                    continue
            merged[a, b] = selection
        return merged

    failure = None
    if plan():
        try:
            with cache.flight():
                for values in records.values():
                    values.clear()
                budget = [MAX_REQUESTS]
                for (left, right), families in sorted(plan().items()):
                    broad = left < start or right > end
                    _retrieve(cache, namespace, families, left, right, families, budget, records,
                              requested=(start, end) if broad else None)
        except (CalendarUnavailable, sqlite3.Error, OSError, ValueError) as error:
            failure = str(error) if isinstance(error, CalendarUnavailable) else "coordination"

    now = cache.clock()
    coverage = {}
    events, sources = {}, []
    any_live = False
    reusable = True
    fresh_until = []
    for family, raw_rows in records.items():
        rows = sorted(raw_rows, key=lambda r: (r["live"], r["fetched"]), reverse=True)
        fresh, stale = [], []
        fresh_windows = []
        source_seen = set()
        for row in rows:
            if row["start"] >= end or row["end"] <= start:
                continue
            current = row["live"] or row["expires"] > now
            if not current and row["stale_until"] <= now:
                continue
            reusable &= row.get("reusable", True)
            if current:
                fresh.extend(row["spans"])
                fresh_windows.append((row["start"], row["end"]))
                fresh_until.append(row["expires"])
                any_live |= row["live"]
            else:
                stale.extend(row["spans"])
            entry = {"family": family, "from": _iso(row["start"]), "to": _iso(row["end"]),
                     "fetched_at": _iso(row["fetched"]), "expires_at": _iso(row["expires"]),
                     "state": "fresh" if current else "expired",
                     "ignored": row["ignored"], "truncated": row["truncated"],
                     "release": row["release"], "attribution": row["attribution"],
                     "close_approaches": row["jpl"] if family == "flybys" else None}
            source_key = (row["start"], row["end"])
            if source_key not in source_seen:
                sources.append(entry)
                source_seen.add(source_key)
            for event in row["events"]:
                instant = _instant(event["time"])
                if start <= instant < end and (current or not any(a <= instant < b for a, b in fresh_windows)):
                    events.setdefault(_identity(event), event)
        missing = list(_missing(start, end, fresh))
        uncovered = list(_missing(start, end, [*fresh, *stale]))
        coverage[family] = {
            "status": "complete" if not missing else "expired" if not uncovered else "partial",
            "missing": [[_iso(a), _iso(b)] for a, b in uncovered],
        }
    statuses = {item["status"] for item in coverage.values()}
    status = ("complete" if statuses == {"complete"} else "unavailable" if not sources
              else "expired" if "partial" not in statuses else "partial")
    latest = max(sources, key=lambda item: item["fetched_at"], default={})
    orbital = max((item for item in sources if item["close_approaches"] is not None),
                  key=lambda item: item["fetched_at"], default={}).get("close_approaches")
    window = {}
    if browser_window and status == "complete" and reusable:
        left, right = start - 2 * 86400, end + 2 * 86400
        window = {"coverage": {}, "events": {}}
        for family, rows in records.items():
            spans = []
            for row in sorted(rows, key=lambda item: item["fetched"], reverse=True):
                if not row.get("reusable", True) or row["expires"] <= now:
                    continue
                for a, b in row["spans"]:
                    if max(a, left) >= min(b, right):
                        continue
                    segments = list(_missing(max(a, left), min(b, right),
                                             [(x, y) for x, y, _ in spans]))
                    spans.extend([x, y, row["expires"]] for x, y in segments)
                    for event in row["events"]:
                        instant = _instant(event["time"])
                        if any(x <= instant < y for x, y in segments):
                            window["events"].setdefault(_identity(event), event)
            window["coverage"][family] = spans
        window["events"] = sorted(window["events"].values(), key=lambda event: _instant(event["time"]))
    return {
        "events": sorted(events.values(), key=lambda event: (_instant(event["time"]), str(_identity(event)))),
        **({"utc_window": window} if window else {}),
        "release": latest.get("release"), "attribution": latest.get("attribution"),
        "meta": {"close_approaches": orbital},
        "calendar": {"status": status, "source": "live" if any_live else "cache" if sources else None,
                     "expires_at": min(fresh_until, default=now), "reusable": reusable, "coverage": coverage,
                     "blocks": sources, "error": failure},
    }


def fetch_events(start_date: date, end_date: date, timezone_name: str = "UTC", *, browser_window=False):
    zone = ZoneInfo(timezone_name)
    start = _unix(start_date, zone)
    end = _unix(end_date + timedelta(days=1), zone)
    try:
        return _calendar(calendar_cache(), start, end, browser_window=browser_window)
    except (sqlite3.Error, OSError, ValueError) as error:
        raise CalendarUnavailable("coordination") from error
