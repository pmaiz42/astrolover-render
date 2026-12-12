"""Topocentric ephemerides calculated locally with Astronomy Engine."""

from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache

import astronomy


@lru_cache(maxsize=512)
def _geocentric_geometry(timestamp):
    instant = astronomy.Time.Make(
        timestamp.year,
        timestamp.month,
        timestamp.day,
        timestamp.hour,
        timestamp.minute,
        timestamp.second + timestamp.microsecond / 1_000_000,
    )
    rotation = astronomy.Rotation_EQJ_EQD(instant)
    vectors = tuple(
        astronomy.RotateVector(rotation, astronomy.GeoVector(body, instant, True))
        for body in (astronomy.Body.Sun, astronomy.Body.Moon)
    )
    fraction = astronomy.Illumination(astronomy.Body.Moon, instant).phase_fraction
    return instant, vectors, min(1.0, max(0.0, fraction))


def sky_geometry(
    timestamp: datetime, latitude: float, longitude: float, elevation: float
):
    instant, vectors, fraction = _geocentric_geometry(
        timestamp.astimezone(timezone.utc)
    )
    observer = astronomy.Observer(latitude, longitude, elevation)
    position = astronomy.ObserverVector(instant, observer, ofdate=True)
    altitudes = []
    for vector in vectors:
        # Keep topocentric parallax while sharing the geocentric calculation by instant.
        relative = astronomy.Vector(
            vector.x - position.x, vector.y - position.y, vector.z - position.z, instant
        )
        equator = astronomy.EquatorFromVector(relative)
        horizon = astronomy.Horizon(
            instant, observer, equator.ra, equator.dec, astronomy.Refraction.Airless
        )
        altitudes.append(horizon.altitude)
    return altitudes[0], altitudes[1], fraction


UTC = timezone.utc


def civil_window(day, zone):
    start = datetime.combine(day, time.min, tzinfo=zone).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=zone).astimezone(
        UTC
    )
    return start, end


def _engine_time(instant):
    instant = instant.astimezone(UTC)
    return astronomy.Time.Make(
        instant.year,
        instant.month,
        instant.day,
        instant.hour,
        instant.minute,
        instant.second + instant.microsecond / 1_000_000,
    )


@lru_cache(maxsize=512)
def _crossings(body, direction, latitude, longitude, start, end):
    observer = astronomy.Observer(latitude, longitude, 0)
    hits = []
    cursor = start
    while cursor < end:
        event = astronomy.SearchRiseSet(
            body,
            observer,
            direction,
            _engine_time(cursor),
            (end - cursor).total_seconds() / 86400,
        )
        if event is None:
            break
        instant = event.Utc().replace(tzinfo=UTC)
        if not cursor <= instant < end:
            break
        hits.append(instant)
        cursor = instant + timedelta(seconds=1)
    return tuple(hits)


def local_moon_events(latitude, longitude, start, end):
    events = {}
    for name, direction in (
        ("moonrise", astronomy.Direction.Rise),
        ("moonset", astronomy.Direction.Set),
    ):
        try:
            events[name] = _crossings(
                astronomy.Body.Moon, direction, latitude, longitude, start, end
            )
        except (ValueError, OverflowError, ArithmeticError):
            events[name] = None
    return events


@lru_cache(maxsize=256)
def local_moon_phase(instant):
    t = _engine_time(instant)
    return astronomy.MoonPhase(t), astronomy.Illumination(
        astronomy.Body.Moon, t
    ).phase_fraction


def local_solar_night(latitude, longitude, day: date, zone):
    start, end = civil_window(day, zone)
    if end <= start:
        return "unavailable", None, None
    observer = astronomy.Observer(latitude, longitude, 0)
    transit = astronomy.SearchHourAngle(
        astronomy.Body.Sun, observer, 0, _engine_time(start)
    )
    noon = transit.time.Utc().replace(tzinfo=UTC)
    # Anchor the night to the upper transit of the civil day. Near the poles the set
    # can follow local midnight. Search through the next lower transit for that set.
    sets = (
        _crossings(
            astronomy.Body.Sun,
            astronomy.Direction.Set,
            latitude,
            longitude,
            noon,
            noon + timedelta(hours=13),
        )
        if noon < end
        else ()
    )
    if sets:
        sunset = sets[0]
        rises = _crossings(
            astronomy.Body.Sun,
            astronomy.Direction.Rise,
            latitude,
            longitude,
            sunset,
            sunset + timedelta(hours=24),
        )
        if rises:
            return "normal", sunset.astimezone(zone), rises[0].astimezone(zone)
        return "unavailable", sunset.astimezone(zone), None
    rises_today = _crossings(
        astronomy.Body.Sun, astronomy.Direction.Rise, latitude, longitude, start, end
    )
    sets_today = _crossings(
        astronomy.Body.Sun, astronomy.Direction.Set, latitude, longitude, start, end
    )
    if rises_today or sets_today:
        return (
            "unavailable",
            sets_today[0].astimezone(zone) if sets_today else None,
            rises_today[0].astimezone(zone) if rises_today else None,
        )
    midnight = astronomy.SearchHourAngle(
        astronomy.Body.Sun, observer, 12, _engine_time(start)
    ).time.Utc().replace(tzinfo=UTC)
    # Check both solar culminations, plus the civil boundaries. Transition
    # days with contradictory signs are left unclassified.
    altitudes = [
        sky_geometry(instant, latitude, longitude, 0)[0]
        for instant in (start, noon, midnight, end)
    ]
    if min(altitudes) > -0.8333:
        return "polar_day", None, None
    if max(altitudes) < -0.8333:
        return "polar_night", start.astimezone(zone), end.astimezone(zone)
    return "unavailable", None, None
