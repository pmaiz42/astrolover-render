"""Combine MET solar-day coverage with local results for uncovered civil instants."""

import sqlite3
from datetime import datetime, time, timedelta, timezone

from astrolover.astronomy import civil_window, local_moon_events, local_moon_phase
from astrolover.providers.met_norway import LunarUnavailable

UTC = timezone.utc


def _utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def _uncovered(start, end, windows):
    cursor = start
    for left, right in sorted(windows):
        if right <= cursor or left >= end:
            continue
        if cursor < left:
            yield cursor, left
        cursor = max(cursor, right)
        if cursor >= end:
            return
    if cursor < end:
        yield cursor, end


def lunar_observation(latitude, longitude, day, zone, start, end, polar_day, provider):
    civil_start, civil_end = civil_window(day, zone)
    begin, finish = (
        (start.astimezone(UTC), end.astimezone(UTC))
        if start and end
        else (civil_start, civil_end)
    )
    if polar_day:
        finish = begin
    days, windows = [], []
    events = {"moonrise": set(), "moonset": set()}
    phase = None
    observed_local = False
    missing_local = False
    for current in (day,) if polar_day else (day, day + timedelta(days=1)):
        diagnostics = {"date": current.isoformat()}
        days.append(diagnostics)
        try:
            payload = provider(latitude, longitude, current, zone.key)
        except LunarUnavailable as error:
            diagnostics.update(
                met_status="expired" if error.expired else "unavailable",
                error=error.reason,
                retry_at=error.retry_at,
            )
            continue
        except (OSError, sqlite3.Error, ValueError, OverflowError):
            diagnostics.update(met_status="unavailable", error="provider_error")
            continue

        diagnostics.update(
            met_status=payload.get("met_status", "fresh"),
            fetched_at=payload.get("fetched_at"),
        )
        if phase is None and current == day:
            phase = payload.get("moon_phase")
        left, right = (
            map(_utc, payload["interval"])
            if payload.get("interval")
            else civil_window(current, zone)
        )
        windows.append((left, right))
        for name, found in events.items():
            for value in payload.get(name, ()):
                instant = _utc(value)
                if begin <= instant < finish and left <= instant < right:
                    found.add(instant)

    for left, right in _uncovered(begin, finish, windows) if begin < finish else ():
        try:
            fallback = local_moon_events(latitude, longitude, left, right)
            observed_local = True
            for name, found in events.items():
                found.update(fallback[name])
        except (ValueError, OverflowError, ArithmeticError):
            missing_local = True

    phase_source = "met_norway" if phase is not None else "unavailable"
    fraction = None
    if phase is None and civil_start < civil_end:
        try:
            phase, fraction = local_moon_phase(
                datetime.combine(day, time(12), tzinfo=zone)
            )
            phase_source = "local"
            observed_local = True
        except (ValueError, OverflowError, ArithmeticError):
            missing_local = True
    used_met = bool(windows)
    source = (
        "mixed"
        if used_met and observed_local
        else "met_norway"
        if used_met
        else "local"
        if observed_local
        else "unavailable"
    )
    return {
        "phase_value": phase,
        "phase_source": phase_source,
        "illuminated_fraction": fraction,
        "source": source,
        "status": (
            "unavailable"
            if source == "unavailable"
            else "partial"
            if missing_local
            else "available"
        ),
        "days": days,
        **{
            name: [instant.astimezone(zone).isoformat() for instant in sorted(found)]
            for name, found in events.items()
        },
    }
