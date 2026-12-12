"""Spherical search geometry and deterministic farthest-point sampling."""

import os
from dataclasses import dataclass
from math import asin, atan2, ceil, cos, degrees, hypot, isfinite, pi, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0088
MINIMUM_SPACING = float(os.getenv("ASTRO_SAMPLE_MIN_KM", "2"))


if not isfinite(MINIMUM_SPACING) or MINIMUM_SPACING <= 0:
    raise ValueError("ASTRO_SAMPLE_MIN_KM doit être fini et strictement positif.")


@dataclass(frozen=True)
class SearchPoint:
    latitude: float
    longitude: float
    distance_km: float
    east_km: float = 0
    north_km: float = 0

    @property
    def coordinates(self):
        return self.latitude, self.longitude

    @property
    def xy(self):
        return self.east_km, self.north_km


def budgets(radius):
    return ceil(6 + 0.8 * radius), 3 if radius <= 10 else 6 if radius <= 30 else 9


def coordinate_key(latitude, longitude):
    longitude = round(longitude, 4)
    return round(latitude, 4), -180.0 if longitude == 180 else longitude


def destination(latitude, longitude, bearing, distance):
    lat, lon = radians(latitude), radians(longitude)
    angular = distance / EARTH_RADIUS_KM
    end_lat = asin(
        max(
            -1, min(1, sin(lat) * cos(angular) + cos(lat) * sin(angular) * cos(bearing))
        )
    )
    if abs(latitude) == 90:
        end_lon = lon + (pi - bearing if latitude > 0 else bearing)
    else:
        end_lon = lon + atan2(
            sin(bearing) * sin(angular) * cos(lat),
            cos(angular) - sin(lat) * sin(end_lat),
        )
    return coordinate_key(degrees(end_lat), (degrees(end_lon) + 180) % 360 - 180)


def project(latitude, longitude, point):
    """Azimuthal equidistant coordinates from the actual rounded position."""
    lat, lon = map(radians, (latitude, longitude))
    target_lat, target_lon = map(radians, point)
    delta = (target_lon - lon + pi) % (2 * pi) - pi
    haversine = (
        sin((target_lat - lat) / 2) ** 2
        + cos(lat) * cos(target_lat) * sin(delta / 2) ** 2
    )
    distance = 2 * EARTH_RADIUS_KM * asin(min(1, sqrt(haversine)))
    if abs(latitude) == 90:
        bearing = pi - delta if latitude > 0 else delta
    else:
        bearing = atan2(
            sin(delta) * cos(target_lat),
            cos(lat) * sin(target_lat) - sin(lat) * cos(target_lat) * cos(delta),
        )
    return SearchPoint(
        *point, distance, distance * sin(bearing), distance * cos(bearing)
    )


def virtual_points(latitude, longitude, radius):
    initial, refinement = budgets(radius)
    count = 5 * (initial + refinement)
    golden_angle = pi * (3 - sqrt(5))
    points = {}
    for index in range(count):
        distance = radius * sqrt((index + 0.5) / count)
        key = destination(latitude, longitude, index * golden_angle, distance)
        point = project(latitude, longitude, key)
        if 0 < point.distance_km <= radius:
            points[key] = point
    return tuple(points.values())


def spacing(radius):
    # Keep a usable local stencil for small radii without oversampling large searches.
    return min(MINIMUM_SPACING, radius / 2)


def separation(a, b):
    return hypot(a.east_km - b.east_km, a.north_km - b.north_km)


def farthest_first(pool, anchors, limit, minimum_distance, is_eligible=lambda _: True):
    selected = []
    distances = {
        point: min(separation(point, anchor) for anchor in anchors) for point in pool
    }
    while distances and len(selected) < limit:
        point = max(distances, key=distances.get)
        if distances.pop(point) < minimum_distance:
            break
        if not is_eligible(point):
            continue
        selected.append(point)
        for candidate in distances:
            distances[candidate] = min(
                distances[candidate], separation(candidate, point)
            )
    return selected
