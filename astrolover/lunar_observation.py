"""Civil-day lunar ephemerides for display, independent of observation scoring."""

from datetime import datetime, time

from astrolover.astronomy import civil_window, local_moon_events, local_moon_phase


def civil_moon_phase(day, zone):
    """Calculate the phase shared by the weekly calendar and the bulletin."""
    start, end = civil_window(day, zone)
    if start < end:
        try:
            return local_moon_phase(datetime.combine(day, time(12), tzinfo=zone))
        except (ValueError, OverflowError, ArithmeticError):
            pass
    return None, None


def lunar_observation(latitude, longitude, day, zone):
    start, end = civil_window(day, zone)
    phase, fraction = civil_moon_phase(day, zone)
    events = {"moonrise": None, "moonset": None}
    if start < end:
        events = local_moon_events(latitude, longitude, start, end)

    computed = sum(found is not None for found in events.values()) + (phase is not None)
    result = {
        "window": {"start": start.astimezone(zone).isoformat(), "end": end.astimezone(zone).isoformat()},
        "phase_value": phase,
        "phase_source": "local" if phase is not None else "unavailable",
        "illuminated_fraction": fraction,
        "source": "local" if computed else "unavailable",
        "status": ("available" if computed == 3 else "partial" if computed else "unavailable"),
    }
    for name, found in events.items():
        result[name] = [instant.astimezone(zone).isoformat() for instant in found or ()]
        result[f"{name}_status"] = (
            "unavailable" if found is None else "available" if found else "no_event"
        )
    return result
