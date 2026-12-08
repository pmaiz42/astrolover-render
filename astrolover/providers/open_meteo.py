"""Open-Meteo client for hourly Swiss cloud-cover forecasts."""

from __future__ import annotations

from datetime import datetime
from threading import Lock
from time import monotonic
from typing import Any
from zoneinfo import ZoneInfo

import requests

API_URL = "https://api.open-meteo.com/v1/forecast"
LOCAL_TZ = ZoneInfo("Europe/Zurich")
CACHE_TTL_SECONDS = 3 * 60 * 60
_cache: dict[tuple[float, float], tuple[float, tuple[dict[str, Any], ...]]] = {}
_cache_lock = Lock()


def _parse_hour(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=LOCAL_TZ)
    return parsed.astimezone(LOCAL_TZ)


def fetch_hourly_cloud_cover(latitude: float, longitude: float) -> list[dict[str, Any]]:
    key = (round(latitude, 4), round(longitude, 4))
    now = monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return [dict(item) for item in cached[1]]

    response = requests.get(
        API_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "models": "meteoswiss_icon_seamless",
            "hourly": "cloud_cover",
            "forecast_days": 5,
            "timezone": "Europe/Zurich",
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        raise ValueError("Open-Meteo n’a pas renvoyé la série horaire attendue.")
    times, clouds = hourly.get("time"), hourly.get("cloud_cover")
    if not isinstance(times, list) or not isinstance(clouds, list) or len(times) != len(clouds):
        raise ValueError("Réponse horaire Open-Meteo absente ou incohérente.")

    result = tuple(
        {
            "time": _parse_hour(str(hour)),
            "cloud_cover": float(cloud) if cloud is not None else None,
        }
        for hour, cloud in zip(times, clouds)
    )
    with _cache_lock:
        _cache[key] = (now, result)
    return [dict(item) for item in result]
