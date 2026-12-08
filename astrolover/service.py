"""Join forecasts and ephemerides into an AstroLover night observation plan."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any, Callable
from zoneinfo import ZoneInfo

from astrolover.providers.met_norway import fetch_day
from astrolover.providers.open_meteo import fetch_hourly_cloud_cover

LOCAL_TZ = ZoneInfo("Europe/Zurich")


def parse_local_event(value: str) -> datetime:
    event = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if event.tzinfo is None:
        return event.replace(tzinfo=LOCAL_TZ)
    return event.astimezone(LOCAL_TZ)


def _find_event(events: list[str], event_date: date, name: str) -> datetime:
    for value in events:
        parsed = parse_local_event(value)
        if parsed.date() == event_date:
            return parsed
    raise ValueError(f"MET Norway n’a pas fourni l’événement « {name} » pour {event_date}.")


def _phase_description(value: float | None) -> str | None:
    if value is None:
        return None
    angle = value * 360 if 0 <= value <= 1 else value
    angle %= 360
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
) -> dict[str, Any] | None:
    candidates: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for hour in hours:
        clear = hour.get("clear_sky")
        eligible = clear is not None and clear >= clear_sky_threshold
        consecutive = (
            current
            and (hour["time"] - current[-1]["time"]).total_seconds() == 3600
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

    valid = [candidate for candidate in candidates if len(candidate) >= minimum_hours]
    if not valid:
        return None
    best = max(valid, key=lambda group: (sum(h["clear_sky"] for h in group) / len(group), len(group)))
    mean = sum(hour["clear_sky"] for hour in best) / len(best)
    end = best[-1]["time"] + timedelta(hours=1)
    return {
        "start": best[0]["time"].isoformat(),
        "end": end.isoformat(),
        "duration_hours": len(best),
        "mean_clear_sky": round(mean, 1),
        "explanation": (
            f"{len(best)} heures consécutives avec au moins "
            f"{clear_sky_threshold:g} % de ciel dégagé prévu "
            f"(moyenne : {mean:.1f} %)."
        ),
    }


def build_observation(
    latitude: float,
    longitude: float,
    night_date: date,
    *,
    weather_provider: Callable[[float, float], list[dict[str, Any]]] = fetch_hourly_cloud_cover,
    astronomy_provider: Callable[[float, float, date], dict[str, Any]] = fetch_day,
    clear_sky_threshold: float = 50,
    minimum_hours: int = 2,
) -> dict[str, Any]:
    next_date = night_date + timedelta(days=1)
    first_day = astronomy_provider(latitude, longitude, night_date)
    second_day = astronomy_provider(latitude, longitude, next_date)
    sunset = _find_event(first_day["sunset"], night_date, "coucher du Soleil")
    sunrise = _find_event(second_day["sunrise"], next_date, "lever du Soleil")
    forecast = weather_provider(latitude, longitude)

    forecast_by_time: dict[datetime, float | None] = {}
    for item in forecast:
        timestamp = item["time"]
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=LOCAL_TZ)
        else:
            timestamp = timestamp.astimezone(LOCAL_TZ)
        cloud = item.get("cloud_cover")
        if cloud is not None and not 0 <= cloud <= 100:
            cloud = None
        forecast_by_time[timestamp] = cloud

    expected_times: list[datetime] = []
    cursor = sunset.replace(minute=0, second=0, microsecond=0)
    if cursor < sunset:
        cursor += timedelta(hours=1)
    while cursor < sunrise:
        expected_times.append(cursor)
        cursor += timedelta(hours=1)

    hourly = []
    for timestamp in expected_times:
        cloud = forecast_by_time.get(timestamp)
        hourly.append(
            {
                "time": timestamp.isoformat(),
                "_time": timestamp,
                "cloud_cover": cloud,
                "clear_sky": round(100 - cloud, 1) if cloud is not None else None,
            }
        )
    recommendation_hours = [
        {"time": item["_time"], "clear_sky": item["clear_sky"]}
        for item in hourly
    ]
    recommendation = recommend_window(
        recommendation_hours, clear_sky_threshold, minimum_hours
    )

    moon_events = {
        "moonrise": [],
        "moonset": [],
    }
    for day_data in (first_day, second_day):
        for name in moon_events:
            for value in day_data.get(name, []):
                event_time = parse_local_event(value)
                if sunset <= event_time < sunrise:
                    moon_events[name].append(event_time.isoformat())
    phase = first_day.get("moon_phase")
    phase_unit = "fraction" if phase is not None and 0 <= phase <= 1 else "degrees"
    coverage_complete = bool(hourly) and len(forecast_by_time) >= len(expected_times) and all(
        item["cloud_cover"] is not None for item in hourly
    )
    response_hours = [
        {key: value for key, value in item.items() if key != "_time"}
        for item in hourly
    ]
    return {
        "location": {"latitude": latitude, "longitude": longitude},
        "date": night_date.isoformat(),
        "timezone": "Europe/Zurich",
        "night": {
            "sunset": sunset.isoformat(),
            "sunrise": sunrise.isoformat(),
        },
        "moon": {
            "phase_value": phase,
            "phase_unit": phase_unit,
            "phase": _phase_description(phase),
            **moon_events,
        },
        "forecast": {
            "status": "complete" if coverage_complete else "partial",
            "available_hours": sum(
                item["cloud_cover"] is not None for item in hourly
            ),
            "expected_hours": len(hourly),
            "hours": response_hours,
        },
        "recommendation": recommendation,
        "aggregation": [
            "fusion des prévisions horaires et des éphémérides",
            "filtrage des heures comprises dans la nuit locale",
            "transformation couverture nuageuse → ciel dégagé",
            "regroupement et classement des créneaux consécutifs",
        ],
    }
