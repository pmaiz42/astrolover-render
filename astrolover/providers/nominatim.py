"""Free OpenStreetMap reverse geocoding with caching and request throttling."""

from __future__ import annotations

from threading import Lock
from time import monotonic, sleep
from typing import Any

import requests

API_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "AstroLover/1.0"
CACHE_TTL_SECONDS = 24 * 60 * 60
MAX_CACHE_ENTRIES = 1000
MIN_REQUEST_INTERVAL = 1.0

_cache: dict[tuple[float, float], tuple[float, dict[str, Any]]] = {}
_cache_lock = Lock()
_request_lock = Lock()
_last_request_at = 0.0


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


def _cached(key: tuple[float, float], now: float) -> dict[str, Any] | None:
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            return None
        if now - entry[0] >= CACHE_TTL_SECONDS:
            _cache.pop(key, None)
            return None
        return dict(entry[1])


def _store(key: tuple[float, float], value: dict[str, Any], now: float) -> None:
    with _cache_lock:
        _cache[key] = (now, dict(value))
        while len(_cache) > MAX_CACHE_ENTRIES:
            _cache.pop(next(iter(_cache)))


def reverse_geocode(latitude: float, longitude: float) -> dict[str, Any]:
    key = (round(latitude, 4), round(longitude, 4))
    cached = _cached(key, monotonic())
    if cached is not None:
        return cached

    global _last_request_at
    with _request_lock:
        cached = _cached(key, monotonic())
        if cached is not None:
            return cached
        wait = MIN_REQUEST_INTERVAL - (monotonic() - _last_request_at)
        if wait > 0:
            sleep(wait)
        _last_request_at = monotonic()
        response = requests.get(
            API_URL,
            params={
                "lat": latitude,
                "lon": longitude,
                "format": "jsonv2",
                "addressdetails": 1,
                "zoom": 18,
                "accept-language": "fr",
            },
            headers={"User-Agent": USER_AGENT},
            timeout=5,
        )
        if response.status_code == 404:
            result = {
                "name": None,
                "locality": None,
                "country": None,
                "source": "OpenStreetMap",
            }
        else:
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("OpenStreetMap a renvoyé une réponse invalide.")
            name, locality, country = _place_name(payload)
            result = {
                "name": name,
                "locality": locality,
                "country": country,
                "source": "OpenStreetMap",
            }
        _store(key, result, monotonic())
        return dict(result)
