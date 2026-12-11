"""Join forecasts and ephemerides into an AstroLover night observation plan."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date, datetime, time, timedelta, timezone
from time import time as wall_time
from typing import Any
from zoneinfo import ZoneInfo

import requests

from astrolover.astronomy import local_solar_night
from astrolover.events import MOON_ICONS
from astrolover.lunar_observation import lunar_observation
from astrolover.providers.met_norway import fetch_moon_day
from astrolover.providers.open_meteo import (
    Forecast,
    fetch_hourly_cloud_cover_many,
    stores,
)
from astrolover.quota_manager import QuotaUnavailable
from astrolover.scoring import (
    best_quality_window,
    quality_coverage_complete,
    quality_intervals,
)
from astrolover.timezones import resolve_timezone, valid_zone

UTC = timezone.utc


def parse_local_event(value: str, local_timezone: ZoneInfo) -> datetime:
    event = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if event.tzinfo is None:
        return event.replace(tzinfo=local_timezone)
    return event.astimezone(local_timezone)


def _find_event(
    events: list[str], event_date: date, local_timezone: ZoneInfo
) -> datetime | None:
    for value in events:
        try:
            parsed = parse_local_event(value, local_timezone)
        except ValueError:
            continue
        if parsed.date() == event_date:
            return parsed
    return None


def hourly_instants(
    start: datetime, end: datetime, local_timezone: ZoneInfo
) -> list[datetime]:
    start_utc, end_utc = start.astimezone(UTC), end.astimezone(UTC)
    cursor = start_utc.replace(second=0, microsecond=0)
    if cursor < start_utc:
        cursor += timedelta(minutes=1)
    instants = []
    while cursor < end_utc:
        local_time = cursor.astimezone(local_timezone)
        if local_time.minute == 0 and local_time.second == 0:
            instants.append(cursor)
        cursor += timedelta(minutes=1)
    return instants


def _phase_description(value: float | None) -> str | None:
    if value is None:
        return None
    angle = value % 360
    phases = (
        (22.5, "Nouvelle Lune"),
        (67.5, "Premier croissant"),
        (112.5, "Premier quartier"),
        (157.5, "Lune gibbeuse croissante"),
        (202.5, "Pleine Lune"),
        (247.5, "Lune gibbeuse décroissante"),
        (292.5, "Dernier quartier"),
        (337.5, "Dernier croissant"),
        (360, "Nouvelle Lune"),
    )
    for boundary, label in phases:
        if angle < boundary:
            return label
    return phases[0][1]


def recommend_window(
    hours: list[dict[str, Any]],
    clear_sky_threshold: float = 50,
    minimum_hours: int = 2,
    night_end: datetime | None = None,
) -> dict[str, Any] | None:
    candidates: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for hour in hours:
        clear = hour.get("clear_sky")
        eligible = clear is not None and clear >= clear_sky_threshold
        consecutive = (
            current
            and (
                hour["time"].astimezone(UTC) - current[-1]["time"].astimezone(UTC)
            ).total_seconds()
            == 3600
        )
        if not eligible:
            if current:
                candidates.append(current)
            current = []
        elif current and not consecutive:
            candidates.append(current)
            current = [hour]
        else:
            current.append(hour)
    if current:
        candidates.append(current)

    end_limit = night_end.astimezone(UTC) if night_end is not None else None
    valid = []
    for group in candidates:
        start = group[0]["time"].astimezone(UTC)
        end = group[-1]["time"].astimezone(UTC) + timedelta(hours=1)
        if end_limit is not None:
            end = min(end, end_limit)
        duration = (end - start).total_seconds() / 3600
        if duration < minimum_hours:
            continue
        total = sum(
            hour["clear_sky"]
            * min(1, (end - hour["time"].astimezone(UTC)).total_seconds() / 3600)
            for hour in group
        )
        valid.append((total / duration, duration, group, end))
    if not valid:
        return None
    mean, duration, best, end = max(valid, key=lambda candidate: candidate[:2])
    end = end.astimezone(night_end.tzinfo if night_end else best[0]["time"].tzinfo)
    minutes = round(duration * 60)
    full_hours, remaining_minutes = divmod(minutes, 60)
    duration_label = f"{full_hours} h"
    if remaining_minutes:
        duration_label += f" {remaining_minutes:02d}"
    return {
        "start": best[0]["time"].isoformat(),
        "end": end.isoformat(),
        "duration_hours": duration,
        "mean_clear_sky": round(mean, 1),
        "explanation": (
            f"{duration_label} avec au moins "
            f"{clear_sky_threshold:g} % de ciel dégagé prévu "
            f"(moyenne : {mean:.1f} %)."
        ),
    }


def forecast_night(
    forecast: Forecast, selected_date: date, local_timezone: ZoneInfo
) -> tuple[str, datetime | None, datetime | None]:
    if forecast.sunset is not None and forecast.sunrise is not None:
        return "normal", forecast.sunset, forecast.sunrise

    daylight = [
        value
        for instant, value in forecast.is_day
        if instant.astimezone(local_timezone).date() == selected_date
    ]
    if daylight and all(value == 1 for value in daylight):
        return "polar_day", None, None
    if daylight and all(value == 0 for value in daylight):
        start = datetime.combine(selected_date, time.min, tzinfo=local_timezone)
        end = datetime.combine(
            selected_date + timedelta(days=1), time.min, tzinfo=local_timezone
        )
        return "polar_night", start, end
    return "unavailable", None, None


def build_observation(
    latitude: float,
    longitude: float,
    night_date: date,
    *,
    weather_provider: Callable[[float, float], Forecast] | None = None,
    astronomy_provider: Callable[[float, float, date, str], dict[str, Any]]
    | None = None,
    clear_sky_threshold: float = 50,
    minimum_hours: int = 2,
) -> dict[str, Any]:
    next_date = night_date + timedelta(days=1)
    forecast = None
    weather_error = None
    timezone_source = "open_meteo"
    try:
        forecast = (
            fetch_hourly_cloud_cover_many([(latitude, longitude)], night_date)[0]
            if weather_provider is None
            else weather_provider(latitude, longitude)
        )
    except QuotaUnavailable as error:
        weather_error = {"code": "quota", "retry_after_seconds": error.retry_after}
    except (requests.RequestException, OSError, sqlite3.Error, ValueError):
        weather_error = {"code": "upstream_unavailable"}

    local_timezone = valid_zone(forecast.timezone) if forecast else None
    if local_timezone is None:
        known = None
        try:
            known = stores()[0].known_timezone((latitude, longitude))
        except (OSError, sqlite3.Error):
            pass
        local_timezone, timezone_source = resolve_timezone(latitude, longitude, known)
        if weather_error is None:
            weather_error = {"code": "invalid_timezone"}
    weather_available = weather_error is None
    if not weather_available:
        forecast = Forecast(local_timezone.key, ())
    solar_source = "open_meteo"
    if astronomy_provider is None:
        night_status, sunset, sunrise = forecast_night(
            forecast, night_date, local_timezone
        )
        if night_status == "unavailable":
            solar_source = "local"
            try:
                night_status, sunset, sunrise = local_solar_night(
                    latitude, longitude, night_date, local_timezone
                )
            except (ValueError, OverflowError, ArithmeticError):
                night_status, sunset, sunrise = "unavailable", None, None
            if night_status == "unavailable":
                solar_source = "unavailable"
    else:
        solar_source = "injected"
        first_day = astronomy_provider(
            latitude, longitude, night_date, local_timezone.key
        )
        second_day = astronomy_provider(
            latitude, longitude, next_date, local_timezone.key
        )
        sunset = _find_event(first_day.get("sunset", []), night_date, local_timezone)
        sunrise = _find_event(second_day.get("sunrise", []), next_date, local_timezone)

        night_status = "normal"
        if sunset is None and sunrise is None:
            noon_visible = first_day.get("solarnoon_visible")
            midnight_visible = first_day.get("solarmidnight_visible")
            if noon_visible is True and midnight_visible is True:
                night_status = "polar_day"
            elif noon_visible is False and midnight_visible is False:
                night_status = "polar_night"
                sunset = datetime.combine(night_date, time.min, tzinfo=local_timezone)
                sunrise = datetime.combine(next_date, time.min, tzinfo=local_timezone)
            else:
                night_status = "unavailable"
        elif sunset is None or sunrise is None:
            night_status = "unavailable"

    forecast_by_time: dict[datetime, float | None] = {}
    for item in forecast.hours:
        timestamp = item["time"]
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=local_timezone)
        timestamp = timestamp.astimezone(UTC)
        cloud = item.get("cloud_cover")
        if cloud is not None and not 0 <= cloud <= 100:
            cloud = None
        forecast_by_time[timestamp] = cloud

    expected_times = (
        hourly_instants(sunset, sunrise, local_timezone)
        if sunset is not None and sunrise is not None
        else []
    )

    hourly = []
    for instant in expected_times if weather_available else ():
        cloud = forecast_by_time.get(instant)
        timestamp = instant.astimezone(local_timezone)
        hourly.append(
            {
                "time": timestamp.isoformat(),
                "_time": instant,
                "cloud_cover": cloud,
                "clear_sky": round(100 - cloud, 1) if cloud is not None else None,
            }
        )
    recommendation_hours = [
        {"time": item["_time"], "clear_sky": item["clear_sky"]} for item in hourly
    ]
    if forecast.enriched:
        intervals = quality_intervals(
            forecast,
            sunset.astimezone(UTC) if sunset else None,
            sunrise.astimezone(UTC) if sunrise else None,
            latitude,
            longitude,
        )
        quality_by_time = {entry["time"]: entry["quality"] for entry in intervals}
        for item in hourly:
            quality = quality_by_time.get(item["_time"])
            item["astronomical_quality"] = (
                round(quality, 1) if quality is not None else None
            )
        recommendation = best_quality_window(
            intervals, clear_sky_threshold, minimum_hours, local_timezone
        )
    else:
        intervals = []
        recommendation = recommend_window(
            recommendation_hours, clear_sky_threshold, minimum_hours, night_end=sunrise
        )

    if astronomy_provider is None:
        moon = lunar_observation(
            latitude,
            longitude,
            night_date,
            local_timezone,
            sunset,
            sunrise,
            night_status == "polar_day",
            fetch_moon_day,
        )
    else:
        moon_events = {
            "moonrise": [],
            "moonset": [],
        }
        for day_data in (first_day, second_day):
            for name, night_events in moon_events.items():
                for value in day_data.get(name, []):
                    try:
                        event_time = parse_local_event(value, local_timezone)
                    except ValueError:
                        continue
                    if (
                        sunset is not None
                        and sunrise is not None
                        and sunset.astimezone(UTC)
                        <= event_time.astimezone(UTC)
                        < sunrise.astimezone(UTC)
                    ):
                        night_events.append(event_time.isoformat())
        phase = first_day.get("moon_phase")
        moon = {"phase_value": phase, **moon_events}
    phase_name = _phase_description(moon["phase_value"])
    coverage_complete = bool(hourly) and all(
        item["cloud_cover"] is not None for item in hourly
    )
    response_hours = [
        {key: value for key, value in item.items() if key != "_time"} for item in hourly
    ]
    return {
        "location": {"latitude": latitude, "longitude": longitude},
        "date": night_date.isoformat(),
        "timezone": local_timezone.key,
        "timezone_source": timezone_source,
        "night": {
            "status": night_status,
            "source": solar_source,
            "sunset": sunset.isoformat() if night_status == "normal" else None,
            "sunrise": sunrise.isoformat() if night_status == "normal" else None,
            "analysis_start": sunset.isoformat() if sunset is not None else None,
            "analysis_end": sunrise.isoformat() if sunrise is not None else None,
        },
        "moon": {
            **moon,
            "phase_unit": "degrees",
            "phase": phase_name,
            "icon": MOON_ICONS.get(phase_name),
        },
        "forecast": {
            "status": ("complete" if coverage_complete else "partial")
            if weather_available
            else "unavailable",
            "error": weather_error,
            "available_hours": sum(item["cloud_cover"] is not None for item in hourly),
            "expected_hours": len(hourly),
            "hours": response_hours,
            "quality_available_intervals": sum(
                entry["quality"] is not None for entry in intervals
            ),
            "quality_expected_intervals": len(intervals),
            "quality_coverage_complete": (
                quality_coverage_complete(
                    intervals, sunset.astimezone(UTC), sunrise.astimezone(UTC)
                )
                if forecast.enriched and sunset and sunrise
                else None
            ),
            "stale": forecast.stale,
            "fetched_at": (
                datetime.fromtimestamp(forecast.fetched_at, UTC).isoformat()
                if forecast.fetched_at is not None
                else None
            ),
            "age_seconds": (
                max(0, int(wall_time() - forecast.fetched_at))
                if forecast.fetched_at is not None
                else None
            ),
            "weather_grid": {
                "latitude": forecast.latitude,
                "longitude": forecast.longitude,
                "elevation_m": forecast.elevation,
                "model": forecast.model,
                "units": dict(forecast.hourly_units),
            },
        },
        "recommendation": recommendation,
        "aggregation": [
            "fusion des prévisions horaires et des éphémérides",
            "filtrage des heures comprises dans la nuit locale",
            "transformation couverture nuageuse → ciel dégagé",
            "regroupement et classement des créneaux consécutifs",
        ],
    }
