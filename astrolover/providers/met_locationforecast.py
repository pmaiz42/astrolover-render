"""MET Norway Compact for the bulletin. Its native intervals have no astro score."""

import hashlib
import json
import os
import re
import sqlite3
from datetime import UTC, datetime, timedelta
from decimal import ROUND_DOWN, Decimal
from email.utils import parsedate_to_datetime
from threading import local

import requests
import logging
from urllib.parse import urljoin, urlsplit

from astrolover.met_cache import met_cache

URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
ACCEPT = "application/json"
LICENSE = "https://creativecommons.org/licenses/by/4.0/"
ATTRIBUTION = "MET Norway"
DOCUMENTATION = "https://docs.api.met.no/doc/locationforecast/datamodel"
# Three hours also satisfy the shorter Nordic minimum without a region heuristic.
MIN_REUSE = 3 * 3600
_FIELDS = {
    "cloud": ("cloud_area_fraction", "%"),
    "humidity": ("relative_humidity", "%"),
}
LOG = logging.getLogger(__name__)
_SESSIONS = local()
_CACHE_HEADERS = ("Cache-Control", "Expires", "Last-Modified", "Date", "Age")
MAX_RESPONSE_BYTES = 512 * 1024


def _transport(url, params, headers, *, timeout=(3, 5), allow_redirects=False):
    if not hasattr(_SESSIONS, "session"):
        _SESSIONS.session = requests.Session()
    return _SESSIONS.session.get(url, params=params, headers=headers, timeout=timeout, allow_redirects=allow_redirects)



def _coordinate(value):
    rounded = Decimal(str(value)).quantize(Decimal(".0001"), rounding=ROUND_DOWN)
    if rounded == 180:
        rounded = Decimal("-180")
    return f"{rounded if rounded else Decimal(0):.4f}"


def _http_date(value):
    if value:
        try:
            result = parsedate_to_datetime(value)
            if result.tzinfo is not None:
                return result.timestamp()
        except (TypeError, ValueError, OverflowError):
            pass
    return None


def _directive_seconds(value):
    if value and value.isascii() and value.isdecimal() and len(value) <= 12:
        return int(value)
    return None


def _freshness(headers, now, *, fallback_ttl):
    controls = dict(
        (name.strip().lower(), val.strip().strip('"'))
        for part in headers.get("Cache-Control", "").split(",")
        for name, _, val in (part.strip().partition("="),)
        if name
    )
    origin_date = _http_date(headers.get("Date"))
    expires = _http_date(headers.get("Expires"))
    age = max(
        _directive_seconds(headers.get("Age")) or 0,
        now - origin_date if origin_date else 0,
    )
    lifetime = _directive_seconds(controls.get("s-maxage", controls.get("max-age")))
    if lifetime is not None:
        until = now + max(0, lifetime - age)
    elif expires is not None:
        until = expires
        if origin_date is not None:
            until = min(until, now + max(0, expires - origin_date - age))
    else:
        until = now + fallback_ttl
    # Also respect the provider's explicit minimum interval between requests.
    fresh_until = now if "no-cache" in controls else until
    next_request = max(now + 1, expires or now, fresh_until)
    store = (
        not ({"no-store", "private"} & controls.keys()) and headers.get("Vary") != "*"
    )
    return fresh_until, next_request, store


def _retry_at(headers, now, default):
    raw = headers.get("Retry-After", "").strip()
    seconds = _directive_seconds(raw)
    return max(
        now + 1,
        now + seconds if seconds is not None else _http_date(raw) or now + default,
    )


def _safe_compact_transport(url, params, headers, *, timeout=(1.5, 2.5), max_redirects=2, before_request=None):
    request_url = url
    for hop in range(max_redirects + 1):
        if hop > 0 and before_request is not None:
            before_request()
        response = _transport(request_url, params, headers, timeout=timeout, allow_redirects=False)
        if response.status_code not in {301, 302, 303, 307, 308}:
            return response
        if hop >= max_redirects:
            raise requests.RequestException("too_many_redirects")
        target = urlsplit(urljoin(request_url, response.headers.get("Location", "")))
        if target.scheme != "https" or target.hostname != "api.met.no" or target.port not in (None, 443):
            raise requests.RequestException("redirect_not_allowed")
        request_url = target.geturl()
    raise requests.RequestException("too_many_redirects")


class ForecastUnavailable(Exception):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def _instant(raw):
    if not isinstance(raw, str):
        raise TypeError("Horodatage invalide.")
    value = datetime.fromisoformat(raw)
    if value.tzinfo is None:
        raise ValueError("Fuseau absent.")
    return value.astimezone(UTC)


def _number(value, minimum, maximum):
    if (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and minimum <= value <= maximum
    ):
        return value
    return None


def _compact(data):
    properties = data["properties"]
    units = properties["meta"]["units"]
    updated_at = _instant(properties["meta"]["updated_at"]).isoformat()
    band = properties["timeseries"]
    if not isinstance(band, list) or not 1 <= len(band) <= 256:
        raise ValueError("Série MET Norway invalide.")
    marks = []
    intervals = []
    for row in band:
        timestamp = _instant(row["time"])
        details = row["data"]["instant"]["details"]
        mark = {"time": timestamp.isoformat()}
        for key, (field, unit) in _FIELDS.items():
            mark[key] = (
                _number(details.get(field), 0, 100)
                if units.get(field) == unit
                else None
            )
        marks.append(mark)
        for size in (1, 6, 12):
            part = row["data"].get(f"next_{size}_hours")
            if part is None:
                continue
            amount = part.get("details", {}).get("precipitation_amount")
            intervals.append(
                {
                    "from": mark["time"],
                    "to": (timestamp + timedelta(hours=size)).isoformat(),
                    "amount_mm": _number(amount, 0, 100000)
                    if units.get("precipitation_amount") == "mm"
                    else None,
                }
            )
    marks.sort(key=lambda item: item["time"])
    if len({item["time"] for item in marks}) != len(marks):
        raise ValueError("Instants MET Norway dupliqués.")
    longitude, latitude, *height = data["geometry"]["coordinates"]
    return {
        "updated_at": updated_at,
        "samples": marks,
        "precipitation": intervals,
        "grid": {
            "latitude": _number(latitude, -90, 90),
            "longitude": _number(longitude, -180, 180),
            "elevation_m": _number(height[0], -12000, 10000) if height else None,
        },
        "units": {
            "cloud_cover": "%" if units.get("cloud_area_fraction") == "%" else None,
            "relative_humidity": "%" if units.get("relative_humidity") == "%" else None,
            "precipitation": "mm"
            if units.get("precipitation_amount") == "mm"
            else None,
        },
    }


def _header_value(response):
    return {
        name: response.headers[name]
        for name in (*_CACHE_HEADERS, "Vary")
        if name in response.headers
    }


def _refresh(cache, key, request_key, params, entry, agent):
    paused = cache.admit(key)
    if paused:
        raise ForecastUnavailable(paused[1])
    if not cache.protect_request(request_key, cache.clock() + MIN_REUSE, reserve=True):
        raise ForecastUnavailable("revalidation_deferred")
    headers = {"User-Agent": agent, "Accept": ACCEPT}
    if entry:
        modified = entry["headers"].get("Last-Modified")
        if _http_date(modified) is not None:
            headers["If-Modified-Since"] = modified
    try:
        def count_redirect_request():
            paused_again = cache.admit(key)
            if paused_again:
                raise ForecastUnavailable(paused_again[1])

        response = _safe_compact_transport(
            URL, params, headers, timeout=(1.5, 2.5), max_redirects=2,
            before_request=count_redirect_request,
        )
    except requests.RequestException as error:
        cache.suspend(key, cache.clock() + MIN_REUSE, "network")
        raise ForecastUnavailable("network") from error

    now = cache.clock()
    status = response.status_code
    body = getattr(response, "content", b"")
    if isinstance(body, (bytes, bytearray)) and len(body) > MAX_RESPONSE_BYTES:
        cache.suspend(key, now + MIN_REUSE, "response_too_large")
        raise ForecastUnavailable("response_too_large")
    new_headers = _header_value(response)
    cache.protect_request(
        request_key, max(now + MIN_REUSE, _http_date(new_headers.get("Expires")) or 0)
    )
    try:
        if status == 304 and entry and "If-Modified-Since" in headers:
            data = entry["data"]
            new_headers = {
                **{
                    k: v
                    for k, v in entry["headers"].items()
                    if k not in {"Date", "Expires", "Age"}
                },
                **new_headers,
            }
        elif status == 203:
            LOG.warning("MET Norway Locationforecast API version deprecated (HTTP 203)")
            raise ValueError("MET Norway Compact déprécié.")
        elif status == 200 and len(response.content) <= MAX_RESPONSE_BYTES:
            data = _compact(response.json())
        else:
            raise ValueError("Statut MET Norway inattendu.")
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as error:
        reason = (
            "quota"
            if status == 429
            else "configuration"
            if status in (401, 403)
            else "upstream_unavailable"
            if status >= 500
            else "invalid_response"
        )
        until = _retry_at(response.headers, now, MIN_REUSE)
        cache.suspend(
            key,
            max(until, now + MIN_REUSE, _http_date(new_headers.get("Expires")) or 0),
            reason,
        )
        if status in (401, 403):
            cache.suspend("locationforecast", until, reason)
        if status == 429 or (status == 503 and response.headers.get("Retry-After")):
            # A limit whose scope is unspecified applies to both MET products.
            cache.suspend("*", until, reason)
        raise ForecastUnavailable(reason) from error

    expires, next_request, can_store = _freshness(
        new_headers, now, fallback_ttl=MIN_REUSE
    )
    next_request = max(next_request, now + MIN_REUSE)
    cache.protect_request(request_key, next_request)
    controls = {
        item.partition("=")[0].strip().lower()
        for item in new_headers.get("Cache-Control", "").split(",")
    }
    vary = {item.strip().lower() for item in new_headers.get("Vary", "").split(",")}
    can_store = can_store and vary <= {"", "accept", "accept-encoding", "user-agent"}
    entry = {
        "data": data,
        "headers": new_headers,
        "fetched": now,
        "expires": expires,
        "next_request": next_request,
        "stale_allowed": not controls
        & {"no-cache", "must-revalidate", "proxy-revalidate", "s-maxage"},
    }
    if can_store:
        cache.put(key, entry)
    else:
        cache.drop(key)
        cache.suspend(key, next_request, "not_cacheable")
    return entry


def fetch_locationforecast(latitude, longitude, *, allow_stale=True):
    agent = os.getenv("MET_NORWAY_USER_AGENT", "").strip()
    if (
        not agent.isascii()
        or any(ord(c) < 32 for c in agent)
        or not re.search(r"https://[^\s]+|[^\s@]+@[^\s@]+\.[^\s@]+", agent)
    ):
        raise ForecastUnavailable("configuration")
    params = {"lat": _coordinate(latitude), "lon": _coordinate(longitude)}
    request_key = hashlib.sha256(
        json.dumps([URL, params], sort_keys=True).encode()
    ).hexdigest()
    key = hashlib.sha256(json.dumps([request_key, agent, ACCEPT]).encode()).hexdigest()
    try:
        cache = met_cache()
        entry = cache.get(key)
        if entry and entry["expires"] > cache.clock():
            return {**entry, "stale": False, "cache": "hit"}
        # Weather locks do not hold a SQLite transaction.
        with cache.weather_flight(request_key) as locked:
            entry = cache.get(key)
            now = cache.clock()
            if entry and entry["expires"] > now:
                return {**entry, "stale": False, "cache": "hit"}
            try:
                if not locked:
                    raise ForecastUnavailable("busy")
                paused = cache.pause("locationforecast")
                if paused:
                    raise ForecastUnavailable(paused[1])
                if entry and entry["next_request"] > now:
                    raise ForecastUnavailable("revalidation_deferred")
                result = _refresh(cache, key, request_key, params, entry, agent)
                return {**result, "stale": False, "cache": "validated"}
            except ForecastUnavailable as error:
                if (
                    allow_stale
                    and error.reason != "configuration"
                    and entry
                    and entry["stale_allowed"]
                    and entry["fetched"] + 86400 > cache.clock()
                ):
                    return {**entry, "stale": True, "cache": "hit"}
                raise
    except (sqlite3.Error, OSError) as error:
        raise ForecastUnavailable("cache_unavailable") from error
