"""Conservative offline timezone inference from system IANA reference points."""

from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from astrolover.sampling import coordinate_key, project


def valid_zone(name):
    if isinstance(name, str):
        try:
            return ZoneInfo(name)
        except (ValueError, ZoneInfoNotFoundError):
            pass
    return None


def _decimal(text, degree_digits):
    sign = -1 if text[0] == "-" else 1
    digits = text[1:]
    degrees = int(digits[:degree_digits])
    minutes = int(digits[degree_digits : degree_digits + 2])
    seconds = int(digits[degree_digits + 2 :] or "0")
    return sign * (degrees + minutes / 60 + seconds / 3600)


@lru_cache(maxsize=1)
def _reference_points():
    path = Path("/usr/share/zoneinfo/zone1970.tab")
    try:
        rows = path.read_text().splitlines()
    except OSError:
        return ()
    result = []
    for row in rows:
        if not row or row.startswith("#"):
            continue
        _, coords, name, *_ = row.split("\t")
        longitude_index = next(i for i, c in enumerate(coords[1:], 1) if c in "+-")
        result.append(
            (
                _decimal(coords[:longitude_index], 2),
                _decimal(coords[longitude_index:], 3),
                name,
            )
        )
    return tuple(result)


@lru_cache(maxsize=256)
def _nearby_zone(latitude, longitude):
    ranked = sorted(
        (project(latitude, longitude, (lat, lon)).distance_km, name)
        for lat, lon, name in _reference_points()
    )
    if not ranked or ranked[0][0] > 250:
        return None
    distance, name = ranked[0]
    # zone1970.tab lists representative locations, not political boundaries.
    if len(ranked) > 1 and (
        ranked[1][0] - distance < 35 or distance > ranked[1][0] * 0.8
    ):
        return None
    if distance > 25:
        from astrolover.landmask import is_land

        if not is_land(latitude, longitude):
            return None
    return valid_zone(name)


def resolve_timezone(latitude, longitude, known=None):
    zone = valid_zone(known)
    if zone is not None:
        return zone, "known"
    zone = _nearby_zone(*coordinate_key(latitude, longitude))
    if zone is not None:
        return zone, "offline_approximate"
    return ZoneInfo("UTC"), "utc_fallback"
