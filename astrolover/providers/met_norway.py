"""MET Norway Sunrise API client for AstroLover solar and lunar events."""

from __future__ import annotations

import os
from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

import requests

LOCAL_TZ = ZoneInfo("Europe/Zurich")
API_ROOT = "https://api.met.no/weatherapi/sunrise/3.0"
USER_AGENT = os.getenv(
    "MET_NORWAY_USER_AGENT", "AstroLover/1.0 (UNIGE TP3 student project)"
)


def _request(kind: str, latitude: float, longitude: float, day: date) -> dict[str, Any]:
    offset = datetime.combine(day, time(), tzinfo=LOCAL_TZ).strftime("%z")
    response = requests.get(
        f"{API_ROOT}/{kind}",
        params={
            "lat": latitude,
            "lon": longitude,
            "date": day.isoformat(),
            "offset": f"{offset[:3]}:{offset[3:]}",
        },
        headers={"User-Agent": USER_AGENT},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("properties"), dict):
        raise ValueError(f"Réponse MET Norway invalide pour {kind}.")
    return payload["properties"]


def _event_values(properties: dict[str, Any], name: str) -> list[str]:
    event = properties.get(name)
    if event is None:
        return []
    events = event if isinstance(event, list) else [event]
    values: list[str] = []
    for item in events:
        if isinstance(item, dict) and isinstance(item.get("time"), str):
            values.append(item["time"])
        elif isinstance(item, str):
            values.append(item)
    return values


def fetch_day(
    latitude: float, longitude: float, day: date
) -> dict[str, Any]:
    sun = _request("sun", latitude, longitude, day)
    moon = _request("moon", latitude, longitude, day)
    phase = moon.get("moonphase")
    if isinstance(phase, dict):
        phase = phase.get("value")
    return {
        "sunrise": _event_values(sun, "sunrise"),
        "sunset": _event_values(sun, "sunset"),
        "moonrise": _event_values(moon, "moonrise"),
        "moonset": _event_values(moon, "moonset"),
        "moon_phase": float(phase) if phase is not None else None,
    }
