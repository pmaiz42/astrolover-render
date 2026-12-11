"""Topocentric ephemerides calculated locally with Astronomy Engine."""

from datetime import datetime, timezone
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
