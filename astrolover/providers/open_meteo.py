"""Open-Meteo client for location-specific hourly cloud-cover forecasts."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from threading import Lock
from time import monotonic
from typing import Any, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests

API_URL = "https://api.open-meteo.com/v1/forecast"
CACHE_TTL_SECONDS = 3 * 60 * 60
MAX_NIGHT_CACHE_ENTRIES = 500
_cache: dict[tuple[float, float], tuple[float, Forecast]] = {}
_cache_lock = Lock()
_night_fetch_lock = Lock()
_night_cache: OrderedDict[
    tuple[float, float, date], tuple[float, Forecast]
] = OrderedDict()


@dataclass(frozen=True)
class Forecast:
    timezone: str
    hours: tuple[dict[str, Any], ...]
    sunset: datetime | None = None
    sunrise: datetime | None = None
    is_day: tuple[tuple[datetime, int | None], ...] = ()


def _copy_forecast(forecast: Forecast) -> Forecast:
    return Forecast(
        forecast.timezone,
        tuple(dict(item) for item in forecast.hours),
        forecast.sunset,
        forecast.sunrise,
        forecast.is_day,
    )


def fetch_hourly_cloud_cover(
    latitude: float, longitude: float, night_date: date | None = None
) -> Forecast:
    if night_date is not None:
        night_key = (
            round(latitude, 4),
            round(longitude, 4),
            night_date,
        )
        with _cache_lock:
            cached_night = _night_cache.get(night_key)
            if cached_night and monotonic() - cached_night[0] < CACHE_TTL_SECONDS:
                _night_cache.move_to_end(night_key)
                return _copy_forecast(cached_night[1])

    key = (round(latitude, 4), round(longitude, 4))
    now = monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return _copy_forecast(cached[1])

    response = requests.get(
        API_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "models": "best_match",
            "hourly": "cloud_cover",
            "forecast_days": 5,
            "timezone": "auto",
            "timeformat": "unixtime",
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Open-Meteo a renvoyé une réponse invalide.")
    timezone_name = payload.get("timezone")
    if not isinstance(timezone_name, str):
        raise ValueError("Open-Meteo n’a pas renvoyé le fuseau horaire du lieu.")
    try:
        ZoneInfo(timezone_name)
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise ValueError("Open-Meteo a renvoyé un fuseau horaire invalide.") from error

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        raise ValueError("Open-Meteo n’a pas renvoyé la série horaire attendue.")
    times, clouds = hourly.get("time"), hourly.get("cloud_cover")
    if (
        not isinstance(times, list)
        or not isinstance(clouds, list)
        or len(times) != len(clouds)
    ):
        raise ValueError("Réponse horaire Open-Meteo absente ou incohérente.")

    try:
        result = Forecast(
            timezone_name,
            tuple(
                {
                    "time": datetime.fromtimestamp(float(hour), timezone.utc),
                    "cloud_cover": float(cloud) if cloud is not None else None,
                }
                for hour, cloud in zip(times, clouds)
            ),
        )
    except (OverflowError, TypeError, ValueError) as error:
        raise ValueError("Open-Meteo a renvoyé des heures invalides.") from error

    with _cache_lock:
        _cache[key] = (now, result)
    return _copy_forecast(result)


def _valid_timezone(payload: dict[str, Any]) -> str:
    timezone_name = payload.get("timezone")
    if not isinstance(timezone_name, str):
        raise ValueError("Open-Meteo n’a pas renvoyé le fuseau horaire du lieu.")
    try:
        ZoneInfo(timezone_name)
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise ValueError("Open-Meteo a renvoyé un fuseau horaire invalide.") from error
    return timezone_name


def _parse_multi_forecast(payload: Any, selected_date: date) -> Forecast:
    if not isinstance(payload, dict):
        raise ValueError("Open-Meteo a renvoyé une réponse de lieu invalide.")
    timezone_name = _valid_timezone(payload)
    hourly = payload.get("hourly")
    daily = payload.get("daily")
    if not isinstance(hourly, dict) or not isinstance(daily, dict):
        raise ValueError("Open-Meteo n’a pas renvoyé les données horaires attendues.")

    times, clouds = hourly.get("time"), hourly.get("cloud_cover")
    day_values = hourly.get("is_day")
    if (
        not isinstance(times, list)
        or not isinstance(clouds, list)
        or not isinstance(day_values, list)
        or len(times) != len(clouds)
        or len(times) != len(day_values)
    ):
        raise ValueError("Réponse horaire Open-Meteo absente ou incohérente.")

    try:
        hours = tuple(
            {
                "time": datetime.fromtimestamp(float(timestamp), timezone.utc),
                "cloud_cover": (
                    float(cloud)
                    if cloud is not None and 0 <= float(cloud) <= 100
                    else None
                ),
            }
            for timestamp, cloud in zip(times, clouds)
        )
        is_day = tuple(
            (
                datetime.fromtimestamp(float(timestamp), timezone.utc),
                int(value) if value in (0, 1, "0", "1") else None,
            )
            for timestamp, value in zip(times, day_values)
        )
    except (OverflowError, TypeError, ValueError) as error:
        raise ValueError("Open-Meteo a renvoyé des heures invalides.") from error

    daily_dates = daily.get("time")
    sunsets = daily.get("sunset")
    sunrises = daily.get("sunrise")
    if (
        not isinstance(daily_dates, list)
        or not isinstance(sunsets, list)
        or not isinstance(sunrises, list)
        or len(daily_dates) != len(sunsets)
        or len(daily_dates) != len(sunrises)
    ):
        raise ValueError("Réponse solaire Open-Meteo absente ou incohérente.")

    local_timezone = ZoneInfo(timezone_name)

    def parse_daily_date(value: Any) -> date:
        if isinstance(value, str):
            try:
                return date.fromisoformat(value)
            except ValueError:
                pass
        try:
            return datetime.fromtimestamp(
                float(value), timezone.utc
            ).astimezone(local_timezone).date()
        except (OverflowError, TypeError, ValueError) as error:
            raise ValueError("Open-Meteo a renvoyé un jour invalide.") from error

    def daily_instant(values: list[Any], target: date) -> datetime | None:
        for day_value, timestamp in zip(daily_dates, values):
            if parse_daily_date(day_value) != target or timestamp is None:
                continue
            try:
                return datetime.fromtimestamp(float(timestamp), timezone.utc)
            except (OverflowError, TypeError, ValueError) as error:
                raise ValueError(
                    "Open-Meteo a renvoyé une heure solaire invalide."
                ) from error
        return None

    return Forecast(
        timezone_name,
        hours,
        sunset=daily_instant(sunsets, selected_date),
        sunrise=daily_instant(sunrises, selected_date + timedelta(days=1)),
        is_day=is_day,
    )


def fetch_hourly_cloud_cover_many(
    coordinates: Sequence[tuple[float, float]], selected_date: date
) -> tuple[Forecast, ...]:
    """Fetch and cache hourly weather and solar data for several locations."""
    keys = [
        (round(latitude, 4), round(longitude, 4), selected_date)
        for latitude, longitude in coordinates
    ]
    if not keys:
        return ()

    now = monotonic()
    with _cache_lock:
        cached = {}
        for key in dict.fromkeys(keys):
            value = _night_cache.get(key)
            if value and now - value[0] < CACHE_TTL_SECONDS:
                _night_cache.move_to_end(key)
                cached[key] = value[1]
            elif value:
                _night_cache.pop(key)
    missing_keys = list(dict.fromkeys(key for key in keys if key not in cached))

    if missing_keys:
        with _night_fetch_lock:
            now = monotonic()
            with _cache_lock:
                pending = []
                for key in missing_keys:
                    value = _night_cache.get(key)
                    if value and now - value[0] < CACHE_TTL_SECONDS:
                        _night_cache.move_to_end(key)
                        cached[key] = value[1]
                    else:
                        if value:
                            _night_cache.pop(key)
                        pending.append(key)

            if pending:
                next_date = selected_date + timedelta(days=1)
                response = requests.get(
                    API_URL,
                    params={
                        "latitude": ",".join(
                            f"{latitude:.4f}" for latitude, _, _ in pending
                        ),
                        "longitude": ",".join(
                            f"{longitude:.4f}" for _, longitude, _ in pending
                        ),
                        "models": "best_match",
                        "hourly": "cloud_cover,is_day",
                        "daily": "sunrise,sunset",
                        "start_date": selected_date.isoformat(),
                        "end_date": next_date.isoformat(),
                        "timezone": "auto",
                        "timeformat": "unixtime",
                    },
                    timeout=30,
                )
                response.raise_for_status()
                payload = response.json()
                payloads = payload if isinstance(payload, list) else [payload]
                if len(payloads) != len(pending):
                    raise ValueError(
                        "Open-Meteo n’a pas renvoyé tous les lieux demandés."
                    )

                parsed = [
                    _parse_multi_forecast(item, selected_date)
                    for item in payloads
                ]
                with _cache_lock:
                    for key, forecast in zip(pending, parsed):
                        _night_cache[key] = (now, forecast)
                        _night_cache.move_to_end(key)
                        cached[key] = forecast
                    while len(_night_cache) > MAX_NIGHT_CACHE_ENTRIES:
                        _night_cache.popitem(last=False)

    return tuple(_copy_forecast(cached[key]) for key in keys)
