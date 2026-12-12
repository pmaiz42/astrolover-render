"""Open-Meteo client for location-specific hourly cloud-cover forecasts."""

from __future__ import annotations

import logging

import os
import re
from concurrent.futures import Future
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from math import isfinite
from threading import Condition, Lock, local
from time import monotonic
from typing import Any, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests

from astrolover.quota_manager import QuotaManager, QuotaUnavailable
from astrolover.sampling import coordinate_key
from astrolover.weather_cache import CachedWeather, WeatherCache, daily_boundary_date

LOG = logging.getLogger(__name__)
MAX_RESPONSE_BYTES = 2 * 1024 * 1024

API_URL = "https://api.open-meteo.com/v1/forecast"
RELAY_URL = "https://astrolover-weather-relay.pablo-mzcll.workers.dev/v1/forecast"
HOURLY_UNITS = {
    "cloud_cover": "%",
    "cloud_cover_low": "%",
    "cloud_cover_mid": "%",
    "cloud_cover_high": "%",
    "visibility": "m",
    "relative_humidity_2m": "%",
    "precipitation": "mm",
    "is_day": "",
}
CACHE_TTL_SECONDS = 10800
_legacy_cache_lock = Lock()
_cache: dict[tuple[float, float], tuple[float, Forecast]] = {}
_flight_lock = Lock()
_flights: dict[tuple[float, float, date, date], Future] = {}
_flight_generation = 0
_subscribers = {}
_sessions = local()
_capacity = Condition()
_active = 0
_waiting_normal = 0
MAX_CONCURRENCY = max(2, int(os.getenv("OPEN_METEO_CONCURRENCY", "4")))


@lru_cache(maxsize=1)
def stores():
    return WeatherCache(), QuotaManager()


class LimitedBatch(QuotaUnavailable):
    def __init__(self, error, forecasts):
        super().__init__(error.retry_after)
        self.forecasts = forecasts


class PartialBatch(ValueError):
    def __init__(self, forecasts):
        super().__init__("Certaines prévisions Open-Meteo sont indisponibles.")
        self.forecasts = forecasts


class BatchCancelled(ValueError):
    pass


@contextmanager
def _request_slot(search, *, deadline=None, needed=None):
    global _active, _waiting_normal
    while True:
        with _capacity:
            _waiting_normal += not search
            try:
                acquired = _capacity.wait_for(
                    lambda: (
                        _active < MAX_CONCURRENCY - int(search)
                        and (not search or not _waiting_normal)
                    ),
                    timeout=None
                    if deadline is None
                    else max(0, deadline - monotonic()),
                )
                if acquired:
                    _active += 1
            finally:
                _waiting_normal -= not search
        if acquired:
            break
        if needed is None or not needed():
            raise BatchCancelled()
        # Another subscriber still needs this batch. Its own lifetime is independent.
        deadline = None
    try:
        yield
    finally:
        with _capacity:
            _active -= 1
            _capacity.notify_all()


class RelayConfigurationError(requests.RequestException):
    """The relay settings do not permit an HTTP request."""


def _relay_settings():
    enabled = os.getenv("OPEN_METEO_RELAY_ENABLED", "").strip().lower()
    if enabled in {"", "0", "false", "no"}:
        return None
    url = os.getenv("OPEN_METEO_RELAY_URL", "")
    secret = os.getenv("OPEN_METEO_RELAY_SECRET", "")
    if (
        enabled not in {"1", "true", "yes"}
        or url != RELAY_URL
        or not re.fullmatch(r"[A-Za-z0-9._~+/\-]+=*", secret)
    ):
        raise RelayConfigurationError("Configuration du relais Open-Meteo invalide.")
    return url, secret


def _transport(params):
    relay = _relay_settings()
    if not hasattr(_sessions, "session"):
        _sessions.session = requests.Session()
    if relay is None:
        return _sessions.session.get(
            API_URL, params=params, timeout=(5, 20), allow_redirects=False
        )

    url, secret = relay
    try:
        response = _sessions.session.get(
            url,
            params=params,
            headers={"Authorization": f"Bearer {secret}"},
            timeout=(5, 20),
            allow_redirects=False,
        )
    except requests.RequestException as error:
        # Retain the failure category without the original exception or request.
        failure = next(
            (
                cls for cls in (
                    requests.exceptions.SSLError, requests.Timeout, requests.ConnectionError
                ) if isinstance(error, cls)
            ),
            requests.RequestException,
        )
    else:
        if response.request is not None:
            response.request.headers.pop("Authorization", None)
        if (
            secret in str(response.reason)
            or any(secret in value for value in response.headers.values())
            or secret.encode("ascii") in response.content
        ):
            raise requests.RequestException("Réponse du relais Open-Meteo refusée.")
        return response
    raise failure("Transport du relais Open-Meteo indisponible.")


def _request(
    params, locations, *, search=False, stats=None, needed=None, deadline=None
):
    # One model, at most eight days and ten variables: one estimated unit per location.
    queued = monotonic()
    slot = (
        _request_slot(search)
        if deadline is None
        else _request_slot(search, deadline=deadline, needed=needed)
    )
    with slot:
        if stats is not None:
            stats["slot_wait_seconds"] = (
                stats.get("slot_wait_seconds", 0) + monotonic() - queued
            )
        if needed is not None and not needed():
            raise BatchCancelled()
        _relay_settings()  # Reject invalid configuration before charging an attempt.
        db_started = monotonic()
        _, quota = stores()
        reservation = quota.reserve(locations, search=search, allow_partial=search)
        granted = reservation.locations
        if granted < locations:
            params = {
                **params,
                **{
                    key: ",".join(params[key].split(",")[:granted])
                    for key in ("latitude", "longitude")
                },
            }
        try:
            if needed is not None and not needed():
                raise BatchCancelled()
        except BaseException:
            quota.release(reservation)
            raise
        if stats is not None:
            stats["sqlite_seconds"] = (
                stats.get("sqlite_seconds", 0) + monotonic() - db_started
            )
            stats["http_requests"] += 1
            stats["new_locations"] += granted
            stats["estimated_quota_units"] = (
                stats.get("estimated_quota_units", 0) + reservation.units
            )
        response = None
        before_send = monotonic()
        try:
            response = _transport(params)
        except requests.RequestException:
            LOG.info("open_meteo transport_unavailable")
            raise
        finally:
            after_send = monotonic()
            headers = response.headers if response is not None else {}
            charged = quota.reconcile(reservation, headers)
            if stats is not None:
                stats["network_seconds"] += after_send - before_send
                stats["sqlite_seconds"] += monotonic() - after_send
                stats["quota_units"] += charged
                if quota.reported_cost(headers) is not None:
                    stats["reported_quota_units"] = (
                        stats.get("reported_quota_units", 0) + charged
                    )
                    stats["reported_cost_responses"] = (
                        stats.get("reported_cost_responses", 0) + 1
                    )
        if response.status_code == 429:
            raise quota.blocked(response)
        if 300 <= response.status_code < 400:
            raise OpenMeteoInvalidResponse("Redirection Open-Meteo inattendue.")
        response.raise_for_status()
        body = getattr(response, "content", b"")
        if isinstance(body, (bytes, bytearray)) and len(body) > MAX_RESPONSE_BYTES:
            raise OpenMeteoInvalidResponse("Réponse Open-Meteo trop volumineuse.")
        try:
            return response.json(), granted
        except ValueError as error:
            raise OpenMeteoInvalidResponse("JSON Open-Meteo invalide.") from error


class OpenMeteoInvalidResponse(ValueError):
    """An upstream representation is invalid."""


@dataclass(frozen=True)
class Forecast:
    timezone: str
    hours: tuple[dict[str, Any], ...]
    sunset: datetime | None = None
    sunrise: datetime | None = None
    is_day: tuple[tuple[datetime, int | None], ...] = ()
    latitude: float | None = None
    longitude: float | None = None
    elevation: float | None = None
    fetched_at: float | None = None
    expires_at: float | None = None
    stale: bool = False
    enriched: bool = False
    model: str = "best_match"
    hourly_units: tuple[tuple[str, str], ...] = ()
    utc_offset_seconds: int | None = None


def fetch_hourly_cloud_cover(
    latitude: float, longitude: float, night_date: date | None = None
) -> Forecast:
    if night_date is not None:
        return fetch_hourly_cloud_cover_many([(latitude, longitude)], night_date)[0]

    key = coordinate_key(latitude, longitude)
    now = monotonic()
    with _legacy_cache_lock:
        cached = _cache.get(key)
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return deepcopy(cached[1])

    payload = _request(
        {
            "latitude": latitude,
            "longitude": longitude,
            "models": "best_match",
            "hourly": "cloud_cover",
            "forecast_days": 5,
            "timezone": "auto",
            "timeformat": "unixtime",
        },
        1,
    )[0]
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

    with _legacy_cache_lock:
        _cache[key] = (now, result)
    return deepcopy(result)


def _valid_timezone(payload: dict[str, Any]) -> str:
    timezone_name = payload.get("timezone")
    if not isinstance(timezone_name, str):
        raise ValueError("Open-Meteo n’a pas renvoyé le fuseau horaire du lieu.")
    try:
        ZoneInfo(timezone_name)
    except (ValueError, ZoneInfoNotFoundError) as error:
        raise ValueError("Open-Meteo a renvoyé un fuseau horaire invalide.") from error
    return timezone_name


def _parse_multi_forecast(
    payload: Any, selected_date: date, *, fetched=None, expires=None, stale=False
) -> Forecast:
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

    units = payload.get("hourly_units") or {}
    if not isinstance(units, dict):
        raise ValueError("Unités Open-Meteo invalides.")
    fields = {}
    for name, unit in HOURLY_UNITS.items():
        if name == "is_day":
            continue
        values = hourly.get(name)
        # Optional variables can be unavailable for part of the Best Match coverage.
        if (
            units.get(name, unit) != unit
            or not isinstance(values, list)
            or len(values) != len(times)
        ):
            fields[name] = [None] * len(times)
        else:
            fields[name] = values

    local_timezone = ZoneInfo(timezone_name)
    # A candidate may sit on the other side of the date line. Keep the
    # UTC window wide enough for the origin's civil day and following
    # night, including the trailing precipitation sample. The raw cache
    # still retains the full response for subsequent dates.
    midnight_utc = datetime.combine(selected_date, datetime.min.time(), timezone.utc)
    lower = (midnight_utc - timedelta(days=1)).timestamp()
    upper = (midnight_utc + timedelta(days=3)).timestamp()
    hours = []
    is_day = []
    try:
        for index, timestamp in enumerate(times):
            seconds = float(timestamp)
            if not isfinite(seconds):
                raise ValueError("Horodatage horaire non fini.")
            if not lower <= seconds < upper:
                continue
            instant = datetime.fromtimestamp(seconds, timezone.utc)
            hour = {
                "time": instant,
                **{
                    key: _number(
                        values[index], 100 if HOURLY_UNITS[key] == "%" else None
                    )
                    for key, values in fields.items()
                },
            }
            value = day_values[index]
            hours.append(hour)
            is_day.append((instant, int(value) if value in (0, 1, "0", "1") else None))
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

    calendar = _daily_dates(payload, local_timezone)

    def daily_instant(values: list[Any], target: date) -> datetime | None:
        for day_value, timestamp in zip(calendar, values):
            if day_value != target or timestamp is None:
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
        tuple(hours),
        sunset=daily_instant(sunsets, selected_date),
        sunrise=daily_instant(sunrises, selected_date + timedelta(days=1)),
        is_day=tuple(is_day),
        latitude=_number(payload.get("latitude"), 90, -90),
        longitude=_number(payload.get("longitude"), 180, -180),
        elevation=_number(payload.get("elevation"), minimum=-12000),
        fetched_at=fetched,
        expires_at=expires,
        stale=stale,
        enriched=True,
        utc_offset_seconds=payload.get("utc_offset_seconds"),
        model=str(payload.get("model") or "best_match"),
        hourly_units=tuple(
            (name, units.get(name, unit)) for name, unit in HOURLY_UNITS.items()
        ),
    )


def _daily_dates(payload, zone):
    dates = []
    for value in payload["daily"]["time"]:
        try:
            dates.append(daily_boundary_date(value, payload, zone))
        except (OverflowError, TypeError, ValueError) as error:
            raise ValueError("Open-Meteo a renvoyé un jour invalide.") from error
    return dates


def _number(value, maximum=None, minimum=0):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if (
        not isfinite(number)
        or number < minimum
        or (maximum is not None and number > maximum)
    ):
        return None
    return number


def _forecast(item: CachedWeather, day, cache):
    expires = cache.expires(item.fetched, day, item.payload["timezone"], item.payload)
    return _parse_multi_forecast(
        item.payload,
        day,
        fetched=item.fetched,
        expires=expires,
        stale=expires <= cache.clock(),
    )


def cached_bulletin_forecast(coordinates, day):
    cache, _ = stores()
    item = cache.get(coordinates, day, stale=True)
    return _forecast(item, day, cache) if item else None


def cached_coordinates(day, latitude, radius, *, stats=None):
    return stores()[0].coordinates(day, latitude, radius, stats=stats)


def forecasts_still_current(references, day, *, stats=None):
    cache, _ = stores()
    return all(
        (item := cache.get(coord, day, stats=stats)) is not None
        and item.fetched == fetched
        for coord, fetched in references
    )


def _forecast_end(day):
    today = datetime.now(timezone.utc).date()
    if day < today - timedelta(days=1) or day >= today + timedelta(days=14):
        return day + timedelta(days=1)
    return min(day + timedelta(days=7), today + timedelta(days=14))


def fetch_hourly_cloud_cover_many(
    coordinates: Sequence[tuple[float, float]],
    selected_date: date,
    *,
    search=False,
    stats=None,
    cancelled=None,
    retry_uncovered=True,
    deadline=None,
) -> tuple[Forecast, ...]:
    global _flight_generation
    keys = [coordinate_key(lat, lon) for lat, lon in coordinates]
    if not keys:
        return ()
    cache, _ = stores()
    end = _forecast_end(selected_date)
    owned, waiting, starts = {}, {}, {}
    before_cache = monotonic()
    while True:
        with _flight_lock:
            generation = _flight_generation
        available = {
            coord: item
            for coord in dict.fromkeys(keys)
            if (item := cache.get(coord, selected_date, stats=stats)) is not None
        }
        with _flight_lock:
            if generation != _flight_generation:
                continue
            for coord in dict.fromkeys(keys):
                if coord in available:
                    continue
                matching = next(
                    (
                        (start, future)
                        for (lat, lon, start, last), future in _flights.items()
                        if (lat, lon) == coord
                        and start <= selected_date < last
                        and (retry_uncovered or start == selected_date)
                    ),
                    None,
                )
                if matching is not None:
                    start, future = matching
                    waiting[coord] = future
                    starts[coord] = start
                    _subscribers[future].append(cancelled)
                    continue
                flight_key = (*coord, selected_date, end)
                future = Future()
                _flights[flight_key] = future
                _subscribers[future] = []
                owned[flight_key] = future
                waiting[coord] = future
            break

    def needed():
        global _flight_generation
        if cancelled is None or not cancelled():
            return True
        while True:
            with _flight_lock:
                listeners = tuple(
                    listener
                    for future in owned.values()
                    for listener in _subscribers[future]
                )
            if any(listener is None or not listener() for listener in listeners):
                return True
            with _flight_lock:
                current = tuple(
                    listener
                    for future in owned.values()
                    for listener in _subscribers[future]
                )
                if current != listeners:
                    continue
                # Stop accepting subscribers before declaring the batch cancelled.
                for key, future in owned.items():
                    if _flights.get(key) is future:
                        del _flights[key]
                _flight_generation += 1
                return False

    if stats is not None:
        stats["cache_read_seconds"] = (
            stats.get("cache_read_seconds", 0) + monotonic() - before_cache
        )
    if stats is not None:
        stats["cache_hits"] += len(available)
        stats["shared_locations"] += len(waiting) - len(owned)

    if available and not search:
        LOG.debug("open_meteo cache=fresh locations=%s", len(available))

    if owned:
        points = [key[:2] for key in owned]
        try:
            result, granted = _request(
                {
                    "latitude": ",".join(f"{lat:.4f}" for lat, _ in points),
                    "longitude": ",".join(f"{lon:.4f}" for _, lon in points),
                    "models": "best_match",
                    "hourly": ",".join(HOURLY_UNITS),
                    "daily": "sunrise,sunset",
                    "start_date": selected_date.isoformat(),
                    "end_date": end.isoformat(),
                    "timezone": "auto",
                    "timeformat": "unixtime",
                },
                len(points),
                search=search,
                stats=stats,
                needed=needed,
                deadline=deadline,
            )
            payloads = result if isinstance(result, list) else [result]
            if len(payloads) != granted:
                raise OpenMeteoInvalidResponse("Nombre de réponses Open-Meteo incohérent.")
            valid = []
            for key, future, payload in zip(owned, owned.values(), payloads):
                try:
                    _parse_multi_forecast(payload, selected_date)
                    dates = _daily_dates(payload, ZoneInfo(payload["timezone"]))
                    if (
                        selected_date not in dates
                        or selected_date + timedelta(days=1) not in dates
                    ):
                        raise ValueError(
                            "Couverture journalière Open-Meteo incomplète."
                        )
                    last = selected_date + timedelta(days=1)
                    while last < end and last + timedelta(days=1) in dates:
                        last += timedelta(days=1)
                    valid.append((key[:2], payload, last, future))
                except (TypeError, ValueError) as error:
                    future.set_exception(OpenMeteoInvalidResponse(str(error)))
            before_write = monotonic()
            stamps = {}
            for last in {entry[2] for entry in valid}:
                stamps[last] = cache.put_many(
                    [
                        (coord, payload)
                        for coord, payload, boundary, _ in valid
                        if boundary == last
                    ],
                    selected_date,
                    last,
                    stats=stats,
                )
            if stats is not None:
                stats["cache_write_seconds"] = (
                    stats.get("cache_write_seconds", 0) + monotonic() - before_write
                )
            for _, payload, last, future in valid:
                future.set_result(CachedWeather(stamps[last], payload))
            for future in list(owned.values())[granted:]:
                future.set_exception(QuotaUnavailable())
        except BaseException as error:
            for future in owned.values():
                if not future.done():
                    future.set_exception(error)
        finally:
            with _flight_lock:
                _flight_generation += 1
                for flight_key, future in owned.items():
                    if _flights.get(flight_key) is future:
                        del _flights[flight_key]
                    del _subscribers[future]

    failure = None
    quota_failure = None
    uncovered = []
    before_shared_wait = monotonic()
    for coord, future in waiting.items():
        try:
            wait = None if deadline is None else max(0, deadline - monotonic())
            try:
                item = future.result(timeout=wait)
            except TimeoutError as error:
                if deadline is not None and monotonic() >= deadline:
                    raise BatchCancelled() from error
                raise
            calendar = _daily_dates(item.payload, ZoneInfo(item.payload["timezone"]))
            if (
                selected_date not in calendar
                or selected_date + timedelta(days=1) not in calendar
            ):
                if (
                    retry_uncovered
                    and starts.get(coord, selected_date) != selected_date
                ):
                    uncovered.append(coord)
                    continue
                raise OpenMeteoInvalidResponse("Couverture du lot partagé insuffisante.")
            available[coord] = item
        except (QuotaUnavailable, requests.RequestException, ValueError) as error:
            if not search and isinstance(
                error, (QuotaUnavailable, requests.Timeout, requests.ConnectionError)
            ):
                item = cache.get(coord, selected_date, stale=True, stats=stats)
                if item:
                    available[coord] = item
                    continue
            failure = error
            if isinstance(error, QuotaUnavailable):
                quota_failure = error
    if stats is not None:
        stats["shared_wait_seconds"] = (
            stats.get("shared_wait_seconds", 0) + monotonic() - before_shared_wait
        )
    forecasts = {
        coord: _forecast(item, selected_date, cache)
        for coord, item in available.items()
    }
    if uncovered and failure is None:
        # The earlier flight succeeded, but Open-Meteo returned fewer days than requested.
        # Ask only for the unserved coordinates and the different start date.
        try:
            followup = fetch_hourly_cloud_cover_many(
                uncovered,
                selected_date,
                search=search,
                stats=stats,
                cancelled=cancelled,
                retry_uncovered=False,
                deadline=deadline,
            )
            forecasts.update(zip(uncovered, followup))
        except (QuotaUnavailable, requests.RequestException, ValueError) as error:
            failure = error
            if isinstance(error, (PartialBatch, LimitedBatch)):
                forecasts.update(error.forecasts)
            if isinstance(error, QuotaUnavailable):
                quota_failure = error
    if search and failure is not None:
        valid = {
            coord: forecast
            for coord, forecast in forecasts.items()
            if not forecast.stale
        }
        if quota_failure is not None:
            raise LimitedBatch(quota_failure, valid)
        if isinstance(failure, BatchCancelled):
            raise failure
        if valid:
            raise PartialBatch(valid) from failure
    if failure is not None:
        raise failure
    return tuple(forecasts[coord] for coord in keys)
