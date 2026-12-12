"""MET Norway Sunrise client, with daily cache and bounded error cooldowns."""

from __future__ import annotations

import json
import os
from datetime import date, datetime, time
from decimal import ROUND_DOWN, Decimal
from email.utils import parsedate_to_datetime
from math import isfinite
from threading import local
from typing import Any
from zoneinfo import ZoneInfo

import requests
import logging
from urllib.parse import urljoin, urlsplit

from astrolover.met_cache import met_cache

API_ROOT = "https://api.met.no/weatherapi/sunrise/3.0"
USER_AGENT = (
    os.getenv("MET_NORWAY_USER_AGENT", "").strip()
    or "AstroLover/1.0 https://github.com/pmaiz42/astrolover-render"
)
FALLBACK_TTL = max(60, int(os.getenv("MET_NORWAY_DEFAULT_TTL", "21600")))
_SESSIONS = local()
LOG = logging.getLogger(__name__)
_CACHE_HEADERS = ("Cache-Control", "Expires", "Last-Modified", "Date", "Age")
MAX_RESPONSE_BYTES = 512 * 1024


class LunarUnavailable(Exception):
    def __init__(self, reason, *, retry_at=None, expired=False):
        super().__init__("Éphémérides MET Norway indisponibles.")
        self.reason = reason
        self.retry_at = retry_at
        self.expired = expired


def _transport(url, params, headers, *, timeout=(3, 5), allow_redirects=False):
    if not hasattr(_SESSIONS, "session"):
        _SESSIONS.session = requests.Session()
    return _SESSIONS.session.get(url, params=params, headers=headers, timeout=timeout, allow_redirects=allow_redirects)


def _safe_transport(url, params, headers, *, timeout=(3, 5), max_redirects=2, before_request=None):
    """Follow only bounded HTTPS redirects within the official MET host."""
    request_url = url
    for hop in range(max_redirects + 1):
        if hop > 0 and before_request is not None:
            before_request()
        response = _transport(request_url, params, headers)
        if response.status_code not in {301, 302, 303, 307, 308}:
            return response
        if hop >= max_redirects:
            raise LunarUnavailable("too_many_redirects")
        target = urlsplit(urljoin(request_url, response.headers.get("Location", "")))
        if target.scheme != "https" or target.hostname != "api.met.no" or target.port not in (None, 443):
            raise LunarUnavailable("redirect_not_allowed")
        request_url = target.geturl()
    raise LunarUnavailable("too_many_redirects")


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


def _freshness(headers, now, *, fallback_ttl=FALLBACK_TTL):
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


def _instant(value):
    if not isinstance(value, str):
        raise ValueError("Horodatage lunaire invalide.")
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.tzinfo is None:
        raise ValueError("Décalage horaire lunaire absent.")
    return instant


def _moon_payload(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict) or not isinstance(payload.get("properties"), dict):
        raise ValueError("Réponse MET Norway invalide.")
    properties = payload["properties"]
    if not {"moonrise", "moonset", "moonphase"} & properties.keys():
        raise ValueError("Réponse lunaire MET Norway vide.")
    result = {}
    for name in ("moonrise", "moonset"):
        value = properties.get(name)
        entries = (
            value if isinstance(value, list) else ([] if value is None else [value])
        )
        result[name] = []
        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("Événement lunaire invalide.")
            result[name].append(_instant(item.get("time")).isoformat())
    phase = properties.get("moonphase")
    phase = phase.get("value") if isinstance(phase, dict) else phase
    if isinstance(phase, bool):
        raise ValueError("Angle lunaire invalide.")
    phase = float(phase) if phase is not None else None
    if phase is not None and (not isfinite(phase) or not 0 <= phase <= 360):
        raise ValueError("Angle lunaire invalide.")
    result["moon_phase"] = phase
    when = payload.get("when") or {}
    interval = when.get("interval") if isinstance(when, dict) else None
    if interval:
        if not isinstance(interval, list) or len(interval) != 2:
            raise ValueError("Intervalle lunaire invalide.")
        start, end = map(_instant, interval)
        if end <= start:
            raise ValueError("Intervalle lunaire inversé.")
        result["interval"] = [start.isoformat(), end.isoformat()]
    return result


def _refresh(cache, key, params, entry):
    gate = cache.gated_until(key)
    if gate is not None:
        raise LunarUnavailable("revalidation_deferred", retry_at=gate, expired=bool(entry))
    paused = cache.admit(key)
    if paused:
        raise LunarUnavailable(paused[1], retry_at=paused[0], expired=bool(entry))
    headers = {"User-Agent": USER_AGENT}
    if entry and _http_date(entry["headers"].get("Last-Modified")) is not None:
        headers["If-Modified-Since"] = entry["headers"]["Last-Modified"]
    try:
        def count_redirect_request():
            paused_again = cache.admit(key)
            if paused_again:
                raise LunarUnavailable(paused_again[1], retry_at=paused_again[0], expired=bool(entry))

        response = _safe_transport(
            f"{API_ROOT}/moon", params, headers, before_request=count_redirect_request
        )
    except requests.RequestException as error:
        until = cache.clock() + 30
        cache.suspend(key, until, "network")
        raise LunarUnavailable(
            "network", retry_at=until, expired=bool(entry)
        ) from error
    now = cache.clock()
    status = response.status_code
    body = getattr(response, "content", b"")
    if isinstance(body, (bytes, bytearray)) and len(body) > MAX_RESPONSE_BYTES:
        cache.suspend(key, now + 60, "response_too_large")
        raise LunarUnavailable("response_too_large", retry_at=now + 60, expired=bool(entry))
    new_headers = {
        name: response.headers[name]
        for name in (*_CACHE_HEADERS, "Vary")
        if name in response.headers
    }
    try:
        if status == 304 and entry and "If-Modified-Since" in headers:
            payload = entry["payload"]
            # The previous absolute Expires/Date describe the old response.
            new_headers = {
                **{
                    name: val
                    for name, val in entry["headers"].items()
                    if name not in {"Expires", "Date", "Age"}
                },
                **new_headers,
            }
            state = "cached"
        elif status in (200, 203):
            if status == 203:
                LOG.warning("MET Norway Sunrise API version deprecated (HTTP 203)")
            payload = _moon_payload(response.json())
            state = "fresh"
        else:
            raise ValueError("Statut lunaire inattendu.")
    except (ValueError, TypeError, OverflowError) as error:
        reason = f"http_{status}" if status >= 400 else "invalid_response"
        until = _retry_at(
            response.headers, now, 300 if status == 403 else 60 if status == 429 else 30
        )
        scope = (
            "*"
            if status in (403, 429)
            or (status == 503 and response.headers.get("Retry-After"))
            else key
        )
        cache.suspend(scope, until, reason)
        raise LunarUnavailable(reason, retry_at=until, expired=bool(entry)) from error
    expires, next_request, store = _freshness(new_headers, now)
    cache.remember_gate(key, next_request)
    if store:
        cache.put(
            key,
            dict(
                payload=payload,
                headers=new_headers,
                fetched=now,
                expires=expires,
                next_request=next_request,
            ),
        )
    else:
        cache.drop(key)
        if next_request > now:
            cache.suspend(key, next_request, "not_cacheable")
    return {**payload, "met_status": state, "fetched_at": now}


def fetch_moon_day(
    latitude: float, longitude: float, day: date, timezone_name: str
) -> dict[str, Any]:
    zone = ZoneInfo(timezone_name)
    offset = datetime.combine(day, time(12), tzinfo=zone).strftime("%z")
    params = dict(
        lat=_coordinate(latitude),
        lon=_coordinate(longitude),
        date=day.isoformat(),
        offset=f"{offset[:3]}:{offset[3:]}",
    )
    key = json.dumps([API_ROOT, "moon", params], sort_keys=True)
    cache = met_cache()
    entry = cache.get(key)
    if entry and entry["expires"] > cache.clock():
        return {
            **entry["payload"],
            "met_status": "cached",
            "fetched_at": entry["fetched"],
        }
    with cache.flight(key):
        entry = cache.get(key)
        now = cache.clock()
        if entry and entry["expires"] > now:
            return {
                **entry["payload"],
                "met_status": "cached",
                "fetched_at": entry["fetched"],
            }
        if entry and entry["next_request"] > now:
            raise LunarUnavailable(
                "revalidation_deferred", retry_at=entry["next_request"], expired=True
            )
        return _refresh(cache, key, params, entry)
