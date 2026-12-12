"""Budgeted exploration and local Gaussian-process refinement."""

from collections import OrderedDict
from concurrent.futures import Future
from copy import deepcopy
from datetime import timezone
from threading import Lock
from time import monotonic, time
from zoneinfo import ZoneInfo

import numpy as np
import requests

from astrolover.landmask import is_land
from astrolover.optimization import HOMOGENEITY, MIN_GAIN, upper_confidence
from astrolover.providers.open_meteo import (
    BatchCancelled,
    LimitedBatch,
    PartialBatch,
    cached_coordinates,
    fetch_hourly_cloud_cover_many,
    forecasts_still_current,
)
from astrolover.quota_manager import QuotaUnavailable
from astrolover.sampling import (
    budgets,
    coordinate_key,
    farthest_first,
    project,
    separation,
    spacing,
    virtual_points,
)
from astrolover.scoring import (
    best_quality_window,
    quality_coverage_complete,
    quality_intervals,
)
from astrolover.service import hourly_instants, recommend_window, resolved_forecast_night

MAX_SEARCH_RADIUS_KM = 50
MIN_SEARCH_RADIUS_KM = 1
SEARCH_TIMEOUT_SECONDS = 30
_search_cache = OrderedDict()
_search_inflight = {}
_search_cache_lock = Lock()


def _origin(latitude, longitude):
    return project(latitude, longitude, coordinate_key(latitude, longitude))


def generate_candidates(latitude, longitude, radius_km):
    """Reference entry point for the initial terrestrial FPS selection."""
    origin = _origin(latitude, longitude)
    points = farthest_first(
        virtual_points(latitude, longitude, radius_km),
        [origin],
        budgets(radius_km)[0] - 1,
        spacing(radius_km),
        lambda point: is_land(*point.coordinates),
    )
    return (origin, *points)


def _evaluate(point, forecast, night, threshold, minimum, stats=None):
    zone = ZoneInfo(forecast.timezone)
    start, end = night
    complete = False
    recommendation = None
    if start is not None and end is not None:
        if forecast.enriched:
            intervals = quality_intervals(
                forecast,
                start.astimezone(timezone.utc),
                end.astimezone(timezone.utc),
                *point.coordinates,
                stats=stats,
            )
            complete = quality_coverage_complete(
                intervals, start.astimezone(timezone.utc), end.astimezone(timezone.utc)
            )
            recommendation = best_quality_window(intervals, threshold, minimum, zone)
        else:
            clouds = {hour["time"]: hour.get("cloud_cover") for hour in forecast.hours}
            hours = [
                {
                    "time": instant,
                    "clear_sky": None
                    if clouds.get(instant) is None
                    else 100 - clouds[instant],
                }
                for instant in hourly_instants(start, end, zone)
            ]
            complete = bool(hours) and all(hour["clear_sky"] is not None for hour in hours)
            recommendation = recommend_window(hours, threshold, minimum, night_end=end)
    duration = recommendation["duration_hours"] if recommendation else 0
    mean = recommendation["mean_clear_sky"] if recommendation else 0
    clear_hours = duration * mean / 100
    score = (
        recommendation.get("score_quality_hours", clear_hours) if recommendation else 0
    )
    return {
        "complete": complete,
        "recommendation": recommendation,
        "score": score,
        "clear_hours": clear_hours,
        "rank": (score, duration, mean),
    }


def _cell(forecast):
    if forecast.latitude is None or forecast.longitude is None:
        return None
    # Metadata alone does not identify a Best Match grid cell. Compare actual fields too.
    return (
        forecast.latitude,
        forecast.longitude,
        forecast.elevation,
        forecast.timezone,
        forecast.model,
        forecast.hourly_units,
        tuple(
            (
                hour["time"],
                hour.get("cloud_cover"),
                hour.get("visibility"),
                hour.get("precipitation"),
                hour.get("cloud_cover_low"),
                hour.get("cloud_cover_mid"),
                hour.get("cloud_cover_high"),
                hour.get("relative_humidity_2m"),
            )
            for hour in forecast.hours
        ),
    )


def _refinement(pool, checked, measured, limit, distance, radius, eligible):
    if not pool:
        return [], "no_informative_candidate"
    if len(measured) >= 2:
        points = list(measured)
        scores = [value["score"] for value in measured.values()]
        try:
            ucb = upper_confidence(points, scores, pool, max(distance, radius / 3))
            if not np.isfinite(ucb).all():
                raise ValueError("UCB non finie")
        except (np.linalg.LinAlgError, ValueError):
            pass
        else:
            best = max(scores)
            chosen = []
            for index in np.argsort(-ucb, kind="stable"):
                if ucb[index] - best < MIN_GAIN:
                    return chosen, "negligible_improvement"
                point = pool[index]
                if all(
                    separation(point, other) >= distance for other in chosen
                ) and eligible(point):
                    chosen.append(point)
                if len(chosen) == limit:
                    break
            return chosen, "no_informative_candidate"
    return farthest_first(
        pool, checked, limit, distance, eligible
    ), "no_informative_candidate"


def _compute_search_best_location(
    latitude,
    longitude,
    selected_date,
    radius_km,
    *,
    clear_sky_threshold=50,
    minimum_hours=2,
    forecast_provider=fetch_hourly_cloud_cover_many,
    cancelled=lambda: False,
    deadline=None,
):
    started = monotonic()
    production = forecast_provider is fetch_hourly_cloud_cover_many
    origin = _origin(latitude, longitude)
    initial_limit, refinement_limit = budgets(radius_km)
    distance = spacing(radius_km)
    diagnostics = dict(
        selected_points=0,
        cache_hits=0,
        shared_locations=0,
        shared_wait_seconds=0.0,
        new_locations=0,
        http_requests=0,
        quota_units=0,
        estimated_quota_units=0,
        reported_quota_units=0,
        reported_cost_responses=0,
        sqlite_seconds=0.0,
        cache_read_seconds=0.0,
        cache_write_seconds=0.0,
        revalidation_seconds=0.0,
        slot_wait_seconds=0.0,
        refinements=0,
        network_seconds=0.0,
        geographic_seconds=0.0,
        astronomy_seconds=0.0,
        evaluation_seconds=0.0,
        optimization_seconds=0.0,
        score="somme de qualité astronomique × durée / 100",
        initial_budget=initial_limit,
        refinement_budget=refinement_limit,
    )
    generated = () if cancelled() else virtual_points(latitude, longitude, radius_km)
    diagnostics.update(
        virtual_points=len(generated),
        generated_points=len(generated) + 1,
        generation_seconds=monotonic() - started,
    )
    land = {}
    evaluated, cells = {}, {}
    attempted = []
    expires_at = []
    references = {}
    stop = "budget_exhausted"
    partial = False
    night = (None, None)
    origin_status = "unavailable"

    def eligible(point):
        if point not in land:
            before = monotonic()
            land[point] = is_land(*point.coordinates)
            diagnostics["geographic_seconds"] += monotonic() - before
        return land[point]

    def batch(points):
        nonlocal stop, partial, night, origin_status
        if not points:
            return True
        if cancelled():
            stop, partial = "cancelled", True
            return False
        attempted.extend(points)
        coords = [point.coordinates for point in points]
        try:
            forecasts = (
                forecast_provider(
                    coords,
                    selected_date,
                    search=True,
                    stats=diagnostics,
                    cancelled=cancelled,
                    deadline=deadline,
                )
                if production
                else forecast_provider(coords, selected_date)
            )
            if len(forecasts) != len(points):
                raise ValueError("Nombre de prévisions incohérent.")
            results = dict(zip(coords, forecasts))
        except QuotaUnavailable as error:
            results = error.forecasts if isinstance(error, LimitedBatch) else {}
            stop, partial = "quota", True
        except BatchCancelled:
            stop, partial = "cancelled", True
            return False
        except PartialBatch as error:
            results = error.forecasts
            stop, partial = "provider_error", True
        except (requests.RequestException, ValueError):
            if not evaluated:
                raise
            results = {}
            stop, partial = "provider_error", True
        if cancelled():
            stop, partial = "cancelled", True
            return False
        before = monotonic()
        for point in points:
            forecast = results.get(point.coordinates)
            if forecast is None or forecast.stale:
                continue
            if forecast.expires_at is not None:
                expires_at.append(forecast.expires_at)
                references[point.coordinates] = forecast.fetched_at
            if point == origin:
                origin_status, start, end, _ = resolved_forecast_night(
                    forecast, selected_date, ZoneInfo(forecast.timezone), *origin.coordinates
                )
                if origin_status in {"normal", "polar_night"}:
                    night = (start.astimezone(timezone.utc), end.astimezone(timezone.utc))
            analysis_night = night
            if night[0] is not None and point != origin:
                candidate_set, candidate_rise = forecast.sunset, forecast.sunrise
                if candidate_set is not None and candidate_rise is not None and (
                    candidate_rise.astimezone(timezone.utc) <= night[0]
                    or candidate_set.astimezone(timezone.utc) >= night[1]
                ):
                    # The bulletin would open a different night at this point.
                    analysis_night = (None, None)
            evaluated[point] = _evaluate(
                point,
                forecast,
                analysis_night,
                clear_sky_threshold,
                minimum_hours,
                diagnostics,
            )
            cell = _cell(forecast)
            if cell is not None:
                cells[point] = cell
        diagnostics["evaluation_seconds"] += monotonic() - before
        if cancelled():
            stop, partial = "cancelled", True
        return not partial

    before_cache = monotonic()
    known = []
    if production and not cancelled():
        for coord in cached_coordinates(
            selected_date, latitude, radius_km, stats=diagnostics
        ):
            point = project(latitude, longitude, coord)
            if coord != origin.coordinates and 0 < point.distance_km <= radius_km:
                known.append(point)
    diagnostics["cache_read_seconds"] += monotonic() - before_cache
    before = monotonic()
    geography_before = diagnostics["geographic_seconds"]
    reused = farthest_first(known, [origin], initial_limit - 1, distance, eligible)
    initial = [origin, *reused]
    initial.extend(
        farthest_first(
            generated, initial, initial_limit - len(initial), distance, eligible
        )
    )
    diagnostics["optimization_seconds"] += (
        monotonic() - before - (diagnostics["geographic_seconds"] - geography_before)
    )
    can_continue = batch(initial)
    refinement_left = refinement_limit
    while can_continue and night[0] is not None and refinement_left and len(initial) > 1:
        if cancelled():
            stop, partial = "cancelled", True
            break
        measured = {
            point: result for point, result in evaluated.items() if result["complete"]
        }
        scores = [result["score"] for result in measured.values()]
        if len(scores) >= 4 and max(scores) - min(scores) <= HOMOGENEITY:
            stop = "homogeneous"
            break
        distinct_cells = len(set(cells.values()))
        if len(evaluated) >= 4 and len(cells) == len(evaluated) and distinct_cells == 1:
            stop = "weather_resolution"
            break
        refinement_distance = distance
        if len(cells) >= 4 and distinct_cells <= len(cells) / 2:
            refinement_distance = min(radius_km / 2, distance * 1.5)
        before = monotonic()
        geography_before = diagnostics["geographic_seconds"]
        pool = [
            point
            for point in generated
            if all(
                separation(point, previous) >= refinement_distance
                for previous in attempted
            )
        ]
        next_points, stop_reason = _refinement(
            pool,
            attempted,
            measured,
            min(3, refinement_left),
            refinement_distance,
            radius_km,
            eligible,
        )
        diagnostics["optimization_seconds"] += (
            monotonic()
            - before
            - (diagnostics["geographic_seconds"] - geography_before)
        )
        if not next_points:
            stop = stop_reason
            break
        diagnostics["refinements"] += 1
        refinement_left -= len(next_points)
        can_continue = batch(next_points)

    if len(initial) == 1 and not partial:
        stop = "no_informative_candidate"
    before_validation = monotonic()
    if references and not forecasts_still_current(
        tuple(references.items()), selected_date, stats=diagnostics
    ):
        for point in tuple(evaluated):
            stamp = references.get(point.coordinates)
            if stamp is not None and not forecasts_still_current(
                ((point.coordinates, stamp),), selected_date
            ):
                del evaluated[point]
        partial = True
        if stop != "cancelled":
            stop = "provider_error"
    diagnostics["revalidation_seconds"] = monotonic() - before_validation
    incomplete = (
        sum(not result["complete"] for result in evaluated.values())
        if origin_status != "polar_day" else 0
    )
    partial = partial or bool(incomplete)
    diagnostics.update(
        incomplete_locations=incomplete,
        selected_points=len(attempted),
        land_candidates=sum(land.values()),
        water_points_skipped=len(land) - sum(land.values()),
        locations_analyzed=len(evaluated),
        weather_cells_with_metadata=len(set(cells.values())),
        stop_reason=stop,
        partial=partial,
        total_seconds=monotonic() - started,
    )
    baseline = evaluated.get(origin)
    response = {
        "status": "no_better_location",
        "message": "Aucun meilleur emplacement trouvé dans ce rayon.",
        "date": selected_date.isoformat(),
        "radius_km": radius_km,
        "partial": partial,
        "origin": {
            "latitude": origin.latitude,
            "longitude": origin.longitude,
            "score_clear_hours": round(baseline["clear_hours"], 2)
            if baseline and baseline["complete"]
            else None,
            "score_quality_hours": round(baseline["score"], 2) if baseline and baseline["complete"] else None,
            "recommendation": baseline["recommendation"] if baseline else None,
        },
        "analysis": diagnostics,
        "best_location": None,
        "improvement": None,
    }
    if stop == "cancelled":
        response.update(status="cancelled", message="Recherche annulée.")
    elif origin_status == "polar_day":
        response["message"] = "Aucun créneau nocturne pendant le jour polaire."
    elif not partial and len(initial) == 1:
        response.update(
            status="no_land_candidates",
            message="Aucun point terrestre analysable n’a été trouvé dans ce rayon.",
        )
    elif (
        baseline is None
        or not baseline["complete"]
        or not any(
            point != origin and result["complete"]
            for point, result in evaluated.items()
        )
    ):
        response.update(
            status="weather_unavailable",
            message="Prévisions insuffisantes pour comparer les emplacements.",
        )
    else:
        best_point, best = max(
            (
                (point, result)
                for point, result in evaluated.items()
                if point != origin and result["complete"]
            ),
            key=lambda pair: (pair[1]["rank"], -pair[0].distance_km),
        )
        if best["score"] > baseline["score"] + 1e-9:
            improvement = best["score"] - baseline["score"]
            duration, mean = best["rank"][1:]
            response.update(
                status="better_found",
                message="Meilleur emplacement parmi les points analysés.",
                best_location={
                    "latitude": best_point.latitude,
                    "longitude": best_point.longitude,
                    "distance_km": round(best_point.distance_km, 1),
                    "score_clear_hours": round(best["clear_hours"], 2),
                    "score_quality_hours": round(best["score"], 2),
                    "duration_hours": duration,
                    "mean_clear_sky": mean,
                    "recommendation": best["recommendation"],
                },
                improvement={
                    "estimated_clear_hours": round(
                        best["clear_hours"] - baseline["clear_hours"], 2
                    ),
                    "estimated_quality_hours": round(improvement, 2),
                    "percent": round(improvement / baseline["score"] * 100, 1)
                    if baseline["score"]
                    else None,
                },
            )
    if stop == "quota":
        response["message"] = "Recherche partielle : limite Open-Meteo atteinte."
    elif stop == "provider_error" or (incomplete and stop != "cancelled"):
        response["message"] = "Recherche partielle : prévisions incomplètes."
    response["_expires_at"] = min(expires_at, default=time() + 1800)
    response["_forecast_references"] = tuple(references.items())
    return response


def search_best_location(
    latitude,
    longitude,
    selected_date,
    radius_km,
    *,
    clear_sky_threshold=50,
    minimum_hours=2,
    forecast_provider=fetch_hourly_cloud_cover_many,
    cancelled=None,
):
    started = monotonic()
    deadline = started + SEARCH_TIMEOUT_SECONDS

    def stopped():
        return monotonic() >= deadline or (cancelled is not None and cancelled())

    key = (
        *coordinate_key(latitude, longitude),
        selected_date,
        radius_km,
        clear_sky_threshold,
        minimum_hours,
    )
    production = forecast_provider is fetch_hourly_cloud_cover_many
    # Cancellable searches keep independent lifetimes; their weather batches still share flights.
    shared = production and cancelled is None
    future = None

    def reused_result(result, *, cached):
        result = deepcopy(result)
        analysis = result["analysis"]
        analysis["search_cache_hit"] = cached
        if not cached:
            analysis["shared_search_cost"] = {
                field: analysis.get(field, 0)
                for field in (
                    "http_requests",
                    "new_locations",
                    "quota_units",
                    "estimated_quota_units",
                    "reported_quota_units",
                )
            }
        for field in (
            "new_locations",
            "http_requests",
            "quota_units",
            "estimated_quota_units",
            "reported_quota_units",
            "reported_cost_responses",
            "network_seconds",
            "shared_wait_seconds",
            "slot_wait_seconds",
            "sqlite_seconds",
            "cache_read_seconds",
            "cache_write_seconds",
            "revalidation_seconds",
            "generation_seconds",
            "geographic_seconds",
            "optimization_seconds",
            "astronomy_seconds",
            "evaluation_seconds",
        ):
            analysis[field] = 0
        analysis["total_seconds"] = monotonic() - started
        if not cached:
            analysis["shared_wait_seconds"] = analysis["total_seconds"]
        return result

    if production:
        with _search_cache_lock:
            entry = _search_cache.get(key)
        validation = {}
        before_validation = monotonic()
        if (
            entry
            and entry[0] > time()
            and not stopped()
            and forecasts_still_current(entry[2], selected_date, stats=validation)
            and monotonic() < deadline
        ):
            with _search_cache_lock:
                if _search_cache.get(key) is entry:
                    _search_cache.move_to_end(key)
            result = reused_result(entry[1], cached=True)
            result["analysis"]["revalidation_seconds"] = monotonic() - before_validation
            result["analysis"]["sqlite_seconds"] = validation.get("sqlite_seconds", 0)
            return result
        if shared:
            with _search_cache_lock:
                future = _search_inflight.get(key)
                owner = future is None
                if owner:
                    future = Future()
                    _search_inflight[key] = future
            if not owner:
                try:
                    return reused_result(
                        future.result(timeout=max(0, deadline - monotonic())),
                        cached=False,
                    )
                except TimeoutError:
                    if monotonic() < deadline:
                        raise
                    future = (
                        None  # The owner and its other subscribers keep their flight.
                    )
    try:
        result = _compute_search_best_location(
            latitude,
            longitude,
            selected_date,
            radius_km,
            clear_sky_threshold=clear_sky_threshold,
            minimum_hours=minimum_hours,
            forecast_provider=forecast_provider,
            cancelled=stopped,
            deadline=deadline,
        )
        if monotonic() >= deadline:
            result.update(
                status="cancelled",
                message="Durée maximale de la recherche atteinte.",
                partial=True,
                best_location=None,
                improvement=None,
            )
            result["analysis"].update(stop_reason="deadline", partial=True)
        expires = result.pop("_expires_at", time() + 1800)
        references = result.pop("_forecast_references", ())
        if production and not result.get("partial"):
            with _search_cache_lock:
                _search_cache[key] = (expires, deepcopy(result), references)
                _search_cache.move_to_end(key)
                while len(_search_cache) > 128:
                    _search_cache.popitem(last=False)
        if future is not None:
            future.set_result(deepcopy(result))
        return result
    except BaseException as error:
        if future is not None:
            future.set_exception(error)
        raise
    finally:
        if future is not None:
            with _search_cache_lock:
                del _search_inflight[key]
