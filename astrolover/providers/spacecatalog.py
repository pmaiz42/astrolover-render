"""SpaceCatalog client with a short in-process cache."""

from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime, time
from threading import Lock
from time import monotonic
from typing import Any
from zoneinfo import ZoneInfo

import requests

API_URL = "https://spacecatalog.org/api/v1/events"
CACHE_TTL_SECONDS = 6 * 60 * 60
KINDS = (
    "moon",
    "shower",
    "eclipse",
    "conjunction",
    "opposition",
    "elongation",
    "season",
    "flyby",
)
_cache: dict[tuple[date, date, str], tuple[float, dict[str, Any]]] = {}
_cache_lock = Lock()


def _local_bound(
    day: date, timezone_name: str, end_of_day: bool = False
) -> str:
    local_time = time(23, 59, 59) if end_of_day else time.min
    return datetime.combine(
        day, local_time, tzinfo=ZoneInfo(timezone_name)
    ).isoformat()


def fetch_events(
    start_date: date, end_date: date, timezone_name: str = "UTC"
) -> dict[str, Any]:
    key = (start_date, end_date, timezone_name)
    now = monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return deepcopy(cached[1])

    params = [
        ("from", _local_bound(start_date, timezone_name)),
        ("to", _local_bound(end_date, timezone_name, end_of_day=True)),
        *(("kind", kind) for kind in KINDS),
        ("limit", "500"),
    ]
    response = requests.get(API_URL, params=params, timeout=20)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        raise ValueError(
            "SpaceCatalog n’a pas renvoyé une réponse d’événements valide."
        )

    with _cache_lock:
        _cache[key] = (now, deepcopy(payload))
    return payload
