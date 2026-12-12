"""Astronomical quality, distinct from the observed cloud-cover percentage."""

import os
from datetime import timedelta, timezone
from math import isfinite, radians, sin, sqrt
from time import monotonic

from astrolover.astronomy import sky_geometry

MIN_QUALITY = float(os.getenv("ASTRO_MIN_QUALITY", "40"))
VISIBILITY_KM = float(os.getenv("ASTRO_VISIBILITY_KM", "20"))
PRECIPITATION_MM = float(os.getenv("ASTRO_PRECIPITATION_MM", "0.1"))
TWILIGHT_DEGREES = float(os.getenv("ASTRO_TWILIGHT_DEGREES", "6"))
DARKNESS_SPAN_DEGREES = float(os.getenv("ASTRO_DARKNESS_SPAN_DEGREES", "12"))
MOON_PENALTY = float(os.getenv("ASTRO_MOON_PENALTY", "0.25"))

if not (
    all(map(isfinite, (MIN_QUALITY, VISIBILITY_KM, PRECIPITATION_MM,
                       TWILIGHT_DEGREES, DARKNESS_SPAN_DEGREES, MOON_PENALTY)))
    and 0 <= TWILIGHT_DEGREES <= 90
    and 0 <= MIN_QUALITY <= 100
    and VISIBILITY_KM > 0
    and PRECIPITATION_MM > 0
    and DARKNESS_SPAN_DEGREES > 0
    and 0 <= MOON_PENALTY <= 1
):
    raise ValueError("Paramètres de qualité astronomique invalides.")


def astronomical_quality(
    cloud_cover, visibility_m, precipitation_mm, solar, lunar, fraction
):
    if cloud_cover is None or visibility_m is None or precipitation_mm is None:
        return None
    clear = 1 - cloud_cover / 100
    visibility = min(1, sqrt(visibility_m / (1000 * VISIBILITY_KM)))
    dry = precipitation_mm < PRECIPITATION_MM
    darkness = max(0, min(1, (-solar - TWILIGHT_DEGREES) / DARKNESS_SPAN_DEGREES))
    moon = 1 - MOON_PENALTY * fraction * max(0, sin(radians(lunar)))
    return 100 * clear * visibility * dry * darkness * moon


def quality_intervals(forecast, start, end, latitude, longitude, stats=None):
    """Combine instantaneous variables at t with the accumulation ending at t+1h."""
    if start is None or end is None:
        return []
    result = []
    step = timedelta(hours=1)
    hours = {row["time"].astimezone(timezone.utc): row for row in forecast.hours}
    instants = sorted(hours)
    for index, instant in enumerate(instants):
        following = instant + step
        if index + 1 < len(instants):
            following = min(following, instants[index + 1])
        left, right = max(instant, start), min(following, end)
        hour = hours[instant]
        if left >= right:
            continue
        cloud = hour.get("cloud_cover")
        visibility = hour.get("visibility")
        precipitation = hours.get(instant + step, {}).get("precipitation")
        quality = None
        if cloud is not None and visibility is not None and precipitation is not None:
            midpoint = left + (right - left) / 2
            before = monotonic()
            geometry = sky_geometry(
                midpoint, latitude, longitude, forecast.elevation or 0
            )
            if stats is not None:
                stats["astronomy_seconds"] += monotonic() - before
            quality = astronomical_quality(cloud, visibility, precipitation, *geometry)
        result.append(
            {
                "time": left,
                "sample_time": instant,
                "end": right,
                "precipitation_mm": precipitation,
                "quality": quality,
                "clear_sky": None if cloud is None else 100 - cloud,
            }
        )
    return result


def quality_coverage_complete(intervals, start, end):
    if start is None or end is None or not intervals:
        return False
    cursor = start
    for interval in intervals:
        if interval["time"] != cursor or interval["quality"] is None:
            return False
        cursor = interval["end"]
    return cursor == end


def best_quality_window(intervals, clear_threshold, minimum_hours, local_timezone):
    best = None
    start = end = None
    duration = integrated = clear_integrated = 0.0
    for entry in intervals:
        quality, clear = entry["quality"], entry["clear_sky"]
        if (
            quality is None
            or clear is None
            or quality < MIN_QUALITY
            or clear < clear_threshold
        ):
            start = end = None
            continue
        if end != entry["time"]:
            start = entry["time"]
            duration = integrated = clear_integrated = 0.0
        end = entry["end"]
        hours = (end - entry["time"]).total_seconds() / 3600
        duration += hours
        integrated += quality / 100 * hours
        clear_integrated += clear * hours
        if duration >= minimum_hours and (
            best is None or integrated > best["score_quality_hours"]
        ):
            mean = clear_integrated / duration
            best = {
                "start": start.astimezone(local_timezone).isoformat(),
                "end": end.astimezone(local_timezone).isoformat(),
                "duration_hours": duration,
                "mean_clear_sky": round(mean, 1),
                "mean_astronomical_quality": round(100 * integrated / duration, 1),
                "score_quality_hours": integrated,
                "explanation": (
                    f"Ciel dégagé moyen : {mean:.1f} %. "
                    f"Qualité astronomique moyenne : {100 * integrated / duration:.1f}/100."
                ),
            }
    return best
