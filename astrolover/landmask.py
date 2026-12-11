"""Coarse Natural Earth land and major-lake mask for candidate filtering."""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from functools import lru_cache
from math import floor
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).with_name("data") / "natural_earth_50m.json.gz"


@dataclass(frozen=True)
class Polygon:
    rings: tuple[tuple[tuple[float, float], ...], ...]
    min_latitude: float
    max_latitude: float
    min_longitude: float
    max_longitude: float


def _polygons(geometry: dict[str, Any]) -> list[Polygon]:
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list):
        raise ValueError("Géométrie Natural Earth invalide.")
    groups = [coordinates] if geometry_type == "Polygon" else coordinates
    if geometry_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("Type de géométrie Natural Earth non pris en charge.")

    polygons = []
    for group in groups:
        if not isinstance(group, list) or not group:
            continue
        rings = tuple(
            tuple((float(point[0]), float(point[1])) for point in ring)
            for ring in group
            if isinstance(ring, list) and len(ring) >= 4
        )
        if not rings or any(not ring for ring in rings):
            continue
        points = [point for ring in rings for point in ring]
        polygons.append(
            Polygon(
                rings,
                min(point[1] for point in points),
                max(point[1] for point in points),
                min(point[0] for point in points),
                max(point[0] for point in points),
            )
        )
    return polygons


@lru_cache(maxsize=1)
def _shapes() -> tuple[list[Polygon], list[Polygon]]:
    with gzip.open(DATA_PATH, "rt", encoding="utf-8") as source:
        payload = json.load(source)
    if not isinstance(payload, dict):
        raise ValueError("Masque géographique Natural Earth invalide.")
    return (
        [
            polygon
            for geometry in payload["land"]
            for polygon in _polygons(geometry)
        ],
        [
            polygon
            for geometry in payload["lakes"]
            for polygon in _polygons(geometry)
        ],
    )


def _longitude_delta(longitude: float, reference: float) -> float:
    return (longitude - reference + 180) % 360 - 180


@lru_cache(maxsize=128)
def _edge_bands(ring):
    """Index long rings by latitude so local searches only visit crossing edges."""
    bands = {}
    previous = ring[-1]
    for current in ring:
        lower = floor(min(previous[1], current[1]) - 1e-10)
        upper = floor(max(previous[1], current[1]) + 1e-10)
        for band in range(lower, upper + 1):
            bands.setdefault(band, []).append((previous, current))
        previous = current
    return bands


def _ring_contains(
    ring: tuple[tuple[float, float], ...], latitude: float, longitude: float
) -> bool:
    inside = False
    edges = (_edge_bands(ring).get(floor(latitude), ()) if len(ring) > 128
             else zip((ring[-1], *ring[:-1]), ring))
    for (previous_longitude, previous_latitude), (current_longitude, current_latitude) in edges:
        if not (min(previous_latitude, current_latitude) - 1e-10
                <= latitude <= max(previous_latitude, current_latitude) + 1e-10):
            continue
        previous_x = _longitude_delta(previous_longitude, longitude)
        current_x = _longitude_delta(current_longitude, longitude)
        rise = current_latitude - previous_latitude
        run = current_x - previous_x
        cross = run * (latitude - previous_latitude) + rise * previous_x
        if abs(cross) < 1e-10 and min(previous_x, current_x) - 1e-10 <= 0 <= max(previous_x, current_x) + 1e-10:
            return True
        if (previous_latitude > latitude) != (current_latitude > latitude):
            intersection = previous_x + (latitude - previous_latitude) * run / rise
            if intersection > 0:
                inside = not inside
    return inside


def _contains(
    polygon: Polygon, latitude: float, longitude: float
) -> bool:
    if not polygon.min_latitude <= latitude <= polygon.max_latitude:
        return False
    width = polygon.max_longitude - polygon.min_longitude
    if width <= 180:
        midpoint = (polygon.min_longitude + polygon.max_longitude) / 2
        if abs(_longitude_delta(longitude, midpoint)) > width / 2 + 1e-8:
            return False
    if not _ring_contains(polygon.rings[0], latitude, longitude):
        return False
    return not any(
        _ring_contains(ring, latitude, longitude) for ring in polygon.rings[1:]
    )


def is_land(latitude: float, longitude: float) -> bool:
    """Return whether a point is on mapped land and outside major lakes."""
    land, lakes = _shapes()
    return any(
        _contains(polygon, latitude, longitude) for polygon in land
    ) and not any(_contains(polygon, latitude, longitude) for polygon in lakes)
