"""Deterministic local search for clearer astronomical observing locations."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Sequence
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, timezone
from math import asin, atan2, cos, degrees, floor, radians, sin, sqrt
from threading import Event, Lock
from time import monotonic
from typing import Any
from zoneinfo import ZoneInfo

from astrolover.landmask import is_land
from astrolover.providers.open_meteo import (
    CACHE_TTL_SECONDS,
    Forecast,
    fetch_hourly_cloud_cover_many,
)
from astrolover.service import forecast_night, hourly_instants, recommend_window

EARTH_RADIUS_KM = 6371.0088
MAX_SEARCH_RADIUS_KM = 50
MIN_SEARCH_RADIUS_KM = 1
SEARCH_CACHE_VERSION = 1
MAX_SEARCH_CACHE_ENTRIES = 128
_search_cache: OrderedDict[tuple[Any, ...], tuple[float, dict[str, Any]]] = (
    OrderedDict()
)
_search_cache_lock = Lock()
_search_inflight: dict[tuple[Any, ...], Event] = {}


@dataclass(frozen=True)
class SearchPoint:
    latitude: float
    longitude: float
    distance_km: float
    is_origin: bool = False


def _destination(
    latitude: float, longitude: float, east_km: float, north_km: float
) -> tuple[float, float]:
    distance = sqrt(east_km**2 + north_km**2)
    if distance == 0:
        return latitude, longitude
    bearing = atan2(east_km, north_km)
    angular_distance = distance / EARTH_RADIUS_KM
    start_latitude = radians(latitude)
    start_longitude = radians(longitude)
    end_latitude = asin(
        sin(start_latitude) * cos(angular_distance)
        + cos(start_latitude) * sin(angular_distance) * cos(bearing)
    )
    end_longitude = start_longitude + atan2(
        sin(bearing) * sin(angular_distance) * cos(start_latitude),
        cos(angular_distance) - sin(start_latitude) * sin(end_latitude),
    )
    return (
        degrees(end_latitude),
        ((degrees(end_longitude) + 180) % 360) - 180,
    )


def _distance_km(
    first_latitude: float,
    first_longitude: float,
    second_latitude: float,
    second_longitude: float,
) -> float:
    latitude_delta = radians(second_latitude - first_latitude)
    longitude_delta = radians(second_longitude - first_longitude)
    haversine = (
        sin(latitude_delta / 2) ** 2
        + cos(radians(first_latitude))
        * cos(radians(second_latitude))
        * sin(longitude_delta / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * asin(min(1, sqrt(haversine)))


def generate_candidates(
    latitude: float, longitude: float, radius_km: int
) -> tuple[SearchPoint, ...]:
    """Create a stable hexagonal grid with density scaled to the search radius."""
    spacing = max(5.0, radius_km / 4)
    rings = floor(radius_km / spacing)
    candidates = [
        SearchPoint(round(latitude, 4), round(longitude, 4), 0.0, is_origin=True)
    ]
    seen = {(candidates[0].latitude, candidates[0].longitude)}

    for axial_x in range(-rings, rings + 1):
        minimum_y = max(-rings, -axial_x - rings)
        maximum_y = min(rings, -axial_x + rings)
        for axial_y in range(minimum_y, maximum_y + 1):
            east_km = spacing * (axial_x + axial_y / 2)
            north_km = spacing * sqrt(3) / 2 * axial_y
            distance = sqrt(east_km**2 + north_km**2)
            if distance == 0 or distance > radius_km + 1e-8:
                continue
            candidate_latitude, candidate_longitude = _destination(
                latitude, longitude, east_km, north_km
            )
            point = (
                round(candidate_latitude, 4),
                round(candidate_longitude, 4),
            )
            if point in seen:
                continue
            seen.add(point)
            actual_distance = _distance_km(
                latitude, longitude, point[0], point[1]
            )
            if actual_distance <= radius_km + 1e-6:
                candidates.append(
                    SearchPoint(point[0], point[1], actual_distance)
                )

    return tuple(
        sorted(
            candidates,
            key=lambda point: (
                not point.is_origin,
                point.distance_km,
                point.latitude,
                point.longitude,
            ),
        )
    )


def _evaluate(
    forecast: Forecast,
    selected_date: date,
    clear_sky_threshold: float,
    minimum_hours: int,
) -> dict[str, Any]:
    local_timezone = ZoneInfo(forecast.timezone)
    solar_status, sunset, sunrise = forecast_night(forecast, selected_date, local_timezone)
    if sunset is None or sunrise is None:
        return {
            "status": solar_status,
            "available": solar_status == "polar_day",
            "expected_hours": 0,
            "available_hours": 0,
            "recommendation": None,
            "score": 0.0,
            "rank": (0.0, 0, 0.0),
        }

    instants = hourly_instants(sunset, sunrise, local_timezone)
    forecast_by_time = {
        item["time"].astimezone(timezone.utc): item.get("cloud_cover")
        for item in forecast.hours
    }
    recommendation_hours = []
    available_hours = 0
    for instant in instants:
        cloud_cover = forecast_by_time.get(instant)
        if cloud_cover is not None and 0 <= cloud_cover <= 100:
            available_hours += 1
            clear_sky = round(100 - cloud_cover, 1)
        else:
            clear_sky = None
        recommendation_hours.append(
            {"time": instant, "clear_sky": clear_sky}
        )

    recommendation = recommend_window(
        recommendation_hours,
        clear_sky_threshold,
        minimum_hours,
        night_end=sunrise,
    )
    score = (
        recommendation["duration_hours"]
        * recommendation["mean_clear_sky"]
        / 100
        if recommendation
        else 0.0
    )
    duration = recommendation["duration_hours"] if recommendation else 0
    mean = recommendation["mean_clear_sky"] if recommendation else 0.0
    return {
        "status": solar_status,
        "available": available_hours > 0,
        "expected_hours": len(instants),
        "available_hours": available_hours,
        "recommendation": recommendation,
        "score": round(score, 2),
        "rank": (score, duration, mean),
    }


def _compute_search_best_location(
    latitude: float,
    longitude: float,
    selected_date: date,
    radius_km: int,
    *,
    clear_sky_threshold: float = 50,
    minimum_hours: int = 2,
    forecast_provider: Callable[
        [Sequence[tuple[float, float]], date], Sequence[Forecast]
    ] = fetch_hourly_cloud_cover_many,
) -> dict[str, Any]:
    candidates = generate_candidates(latitude, longitude, radius_km)
    origin = candidates[0]
    land_candidates = [
        point
        for point in candidates[1:]
        if is_land(point.latitude, point.longitude)
    ]
    water_points_skipped = len(candidates) - 1 - len(land_candidates)
    locations = [(origin.latitude, origin.longitude)] + [
        (point.latitude, point.longitude) for point in land_candidates
    ]
    forecasts = forecast_provider(locations, selected_date)
    if len(forecasts) != len(locations):
        raise ValueError("Open-Meteo n’a pas renvoyé tous les lieux demandés.")

    baseline = _evaluate(
        forecasts[0], selected_date, clear_sky_threshold, minimum_hours
    )
    analysis = {
        "generated_points": len(candidates),
        "land_candidates": len(land_candidates),
        "locations_analyzed": len(locations),
        "water_points_skipped": water_points_skipped,
        "score": "durée du créneau × ciel dégagé moyen / 100",
    }
    response = {
        "status": "no_better_location",
        "message": "Aucun meilleur emplacement trouvé dans ce rayon.",
        "date": selected_date.isoformat(),
        "radius_km": radius_km,
        "origin": {
            "latitude": origin.latitude,
            "longitude": origin.longitude,
            "score_clear_hours": baseline["score"],
            "recommendation": baseline["recommendation"],
        },
        "analysis": analysis,
        "best_location": None,
        "improvement": None,
    }

    if not land_candidates:
        response.update(
            status="no_land_candidates",
            message="Aucun point terrestre analysable n’a été trouvé dans ce rayon.",
        )
        return response

    if not baseline["available"] and baseline["status"] != "polar_day":
        response.update(
            status="weather_unavailable",
            message=(
                "Les prévisions météo du lieu initial sont indisponibles "
                "pour cette nuit."
            ),
        )
        return response

    evaluated = [
        (
            point,
            _evaluate(
                forecast, selected_date, clear_sky_threshold, minimum_hours
            ),
        )
        for point, forecast in zip(land_candidates, forecasts[1:])
    ]
    if not any(
        result["available"] or result["status"] == "polar_day"
        for _, result in evaluated
    ):
        response.update(
            status="weather_unavailable",
            message=(
                "Les prévisions météo des emplacements analysés sont "
                "indisponibles."
            ),
        )
        return response

    best_point, best = max(
        evaluated,
        key=lambda item: (
            item[1]["rank"],
            -item[0].distance_km,
            -item[0].latitude,
            -item[0].longitude,
        ),
    )
    if best["rank"] <= baseline["rank"]:
        return response

    improvement = round(best["score"] - baseline["score"], 2)
    response.update(
        status="better_found",
        message=(
            "Meilleur emplacement trouvé parmi les points terrestres analysés; "
            "ce résultat n’est pas un optimum géographique absolu."
        ),
        best_location={
            "latitude": best_point.latitude,
            "longitude": best_point.longitude,
            "distance_km": round(best_point.distance_km, 1),
            "score_clear_hours": best["score"],
            "duration_hours": best["rank"][1],
            "mean_clear_sky": best["rank"][2],
            "recommendation": best["recommendation"],
        },
        improvement={
            "estimated_clear_hours": improvement,
            "percent": (
                round(improvement / baseline["score"] * 100, 1)
                if baseline["score"] > 0
                else None
            ),
        },
    )
    return response


def search_best_location(
    latitude: float,
    longitude: float,
    selected_date: date,
    radius_km: int,
    *,
    clear_sky_threshold: float = 50,
    minimum_hours: int = 2,
    forecast_provider: Callable[
        [Sequence[tuple[float, float]], date], Sequence[Forecast]
    ] = fetch_hourly_cloud_cover_many,
) -> dict[str, Any]:
    if forecast_provider is not fetch_hourly_cloud_cover_many:
        return _compute_search_best_location(
            latitude,
            longitude,
            selected_date,
            radius_km,
            clear_sky_threshold=clear_sky_threshold,
            minimum_hours=minimum_hours,
            forecast_provider=forecast_provider,
        )

    cache_key = (
        SEARCH_CACHE_VERSION,
        round(latitude, 4),
        round(longitude, 4),
        selected_date,
        radius_km,
        clear_sky_threshold,
        minimum_hours,
    )
    while True:
        with _search_cache_lock:
            now = monotonic()
            cached = _search_cache.get(cache_key)
            if cached and now - cached[0] < CACHE_TTL_SECONDS:
                _search_cache.move_to_end(cache_key)
                return deepcopy(cached[1])
            if cached:
                _search_cache.pop(cache_key)

            event = _search_inflight.get(cache_key)
            if event is None:
                event = Event()
                _search_inflight[cache_key] = event
                is_owner = True
            else:
                is_owner = False

        if not is_owner:
            event.wait()
            continue

        try:
            result = _compute_search_best_location(
                latitude,
                longitude,
                selected_date,
                radius_km,
                clear_sky_threshold=clear_sky_threshold,
                minimum_hours=minimum_hours,
                forecast_provider=forecast_provider,
            )
        except Exception:
            with _search_cache_lock:
                _search_inflight.pop(cache_key).set()
            raise

        with _search_cache_lock:
            _search_cache[cache_key] = (monotonic(), deepcopy(result))
            _search_cache.move_to_end(cache_key)
            while len(_search_cache) > MAX_SEARCH_CACHE_ENTRIES:
                _search_cache.popitem(last=False)
            _search_inflight.pop(cache_key).set()
        return result
