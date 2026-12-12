"""Reverse geocoding through AstroLover's shared Nominatim admission control."""

from __future__ import annotations

import os
import sqlite3
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit

import requests

from astrolover.nominatim_cache import GeocodeUnavailable, geocode_cache

API_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "AstroLover/1.0 https://github.com/pmaiz42/astrolover-render"


def _place_name(
    payload: dict[str, Any],
) -> tuple[str | None, str | None, str | None]:
    address = payload.get("address")
    address = address if isinstance(address, dict) else {}

    def address_value(*keys: str) -> str | None:
        for key in keys:
            value = address.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    house_number = address_value("house_number")
    road = address_value(
        "road",
        "pedestrian",
        "path",
        "cycleway",
        "street",
    )
    point_name = payload.get("name")
    if not isinstance(point_name, str) or not point_name.strip():
        point_name = address_value(
            "amenity",
            "shop",
            "tourism",
            "historic",
            "building",
            "leisure",
            "craft",
            "office",
            "attraction",
            "place",
        )

    precise_name = point_name.strip() if isinstance(point_name, str) else None
    if precise_name is None and house_number and road:
        precise_name = f"{road} {house_number}"
    elif precise_name is None and road:
        precise_name = road

    locality = address_value(
        "city",
        "town",
        "municipality",
        "village",
        "borough",
        "hamlet",
        "quarter",
        "neighbourhood",
        "suburb",
        "county",
        "island",
        "state",
        "region",
        "country",
    )

    name = precise_name or locality
    country = address.get("country")
    country = country.strip() if isinstance(country, str) else None
    display_name = payload.get("display_name")
    if name is None and isinstance(display_name, str):
        first_part = display_name.split(",", maxsplit=1)[0].strip()
        if first_part and first_part.casefold() not in {
            "unnamed road",
            "unclassified",
            "service road",
        }:
            name = first_part
    return name, locality, country


def _retry_after(value, now):
    if not value:
        return None
    value = value.strip()
    if value.isascii() and value.isdecimal() and len(value) <= 12:
        return now + int(value)
    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is not None:
            return max(now, parsed.timestamp())
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def _request(cache, url, provider, params, user_agent):
    try:
        response = requests.get(
            url, params=params, headers={"User-Agent": user_agent},
            timeout=(1, 1.5), allow_redirects=False,
        )
    except requests.Timeout:
        raise GeocodeUnavailable("timeout") from None
    except requests.RequestException:
        raise GeocodeUnavailable("network") from None

    status = response.status_code
    if status == 403:
        cache.suspend(provider, None)
        raise GeocodeUnavailable("forbidden")
    if status in (429, 500, 502, 503, 504):
        now = cache.clock()
        until = _retry_after(response.headers.get("Retry-After"), now)
        cache.suspend(provider, until if until is not None else now + (60 if status == 429 else 10))
        raise GeocodeUnavailable(f"http_{status}")
    if status not in (200, 404):
        raise GeocodeUnavailable("unexpected_status")
    try:
        payload = response.json()
    except ValueError:
        raise GeocodeUnavailable("invalid_response") from None
    if status == 404 and isinstance(payload, dict) and payload.get("error") == "Unable to geocode":
        return {"name": None, "locality": None, "country": None, "source": "OpenStreetMap"}, True
    if status != 200 or not isinstance(payload, dict) or "error" in payload:
        raise GeocodeUnavailable("invalid_response")
    name, locality, country = _place_name(payload)
    if not any((name, locality, country)):
        raise GeocodeUnavailable("invalid_response")
    display_name = payload.get("display_name")
    raw_address = payload.get("address")
    address = raw_address if isinstance(raw_address, dict) else {}
    fields = (
        "house_number", "road", "pedestrian", "path", "cycleway", "street",
        "postcode", "city", "town", "municipality", "village", "hamlet",
        "state", "region", "province", "department", "county", "country",
    )
    details = {
        field: address[field].strip()
        for field in fields
        if isinstance(address.get(field), str) and address[field].strip()
    }
    return {
        "address": details,
        "name": name,
        "display_name": display_name.strip() if isinstance(display_name, str) else None,
        "locality": locality,
        "country": country,
        "source": "OpenStreetMap",
    }, False


def nominatim_enabled() -> bool:
    return os.getenv("NOMINATIM_AUTO_ENABLED", "0").strip().lower() in {"1", "true", "yes"}


def reverse_geocode(latitude: float, longitude: float) -> dict[str, Any]:
    if not nominatim_enabled():
        raise GeocodeUnavailable("disabled")
    url = os.getenv("NOMINATIM_URL", API_URL).strip()
    if not url:
        raise GeocodeUnavailable("disabled")
    endpoint = urlsplit(url)
    if endpoint.scheme not in ("http", "https") or not endpoint.hostname:
        raise GeocodeUnavailable("configuration")
    user_agent = os.getenv("NOMINATIM_USER_AGENT", "").strip() or USER_AGENT
    params = {
        "lat": float(latitude) or 0.0,
        "lon": -180.0 if longitude == 180 else float(longitude) or 0.0,
        "format": "jsonv2",
        "addressdetails": 1,
        "zoom": 18,
        "accept-language": "fr",
    }
    try:
        cache = geocode_cache()
        provider = cache.digest(["nominatim", url])
        key = cache.digest([provider, params])
        cached = cache.lookup(key)
        if cached is not None:
            return cached
        with cache.dispatch_lock() as acquired:
            if not acquired:
                return cache.await_shared(key)
            cached = cache.lookup(key)
            if cached is not None:
                return cached
            started = cache.admit(key, provider)
            if started is None:
                raise GeocodeUnavailable("busy")
            uncertain = False
            try:
                result, missing = _request(cache, url, provider, params, user_agent)
                cache.store(key, result, missing=missing)
                return result
            except GeocodeUnavailable as error:
                uncertain = error.reason in ("timeout", "network")
                raise
            finally:
                cache.finish(uncertain=uncertain)
    except (sqlite3.Error, OSError, ValueError) as error:
        raise GeocodeUnavailable("coordination") from error
