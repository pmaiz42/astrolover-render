"""French labels and descriptions for SpaceCatalog astronomical events."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

SPACE_CATALOG_URL = "https://spacecatalog.org/api/v1/events"

MOON_ICONS = {
    "Nouvelle Lune": "🌑",
    "Premier croissant": "🌒",
    "Premier quartier": "🌓",
    "Lune gibbeuse croissante": "🌔",
    "Pleine Lune": "🌕",
    "Lune gibbeuse décroissante": "🌖",
    "Dernier quartier": "🌗",
    "Dernier croissant": "🌘",
}


EVENT_TYPES: dict[str, dict[str, str]] = {
    "moon": {
        "category": "Phase lunaire",
        "icon": "🌙",
        "description": (
            "La phase visible de la Lune évolue au fil de son orbite "
            "autour de la Terre."
        ),
    },
    "shower": {
        "category": "Pluie d’étoiles filantes",
        "icon": "☄️",
        "description": (
            "La Terre traverse un nuage de débris qui peut produire des "
            "météores dans le ciel."
        ),
    },
    "eclipse": {
        "category": "Éclipse",
        "icon": "🌑",
        "description": (
            "Un astre passe dans l’ombre d’un autre ou en masque une partie."
        ),
    },
    "conjunction": {
        "category": "Conjonction planétaire",
        "icon": "🪐",
        "description": (
            "Deux astres apparaissent rapprochés dans le ciel, vus depuis la Terre."
        ),
    },
    "opposition": {
        "category": "Opposition planétaire",
        "icon": "🪐",
        "description": (
            "Une planète se trouve à l’opposé du Soleil dans le ciel terrestre, "
            "une configuration favorable à son observation."
        ),
    },
    "elongation": {
        "category": "Élongation planétaire",
        "icon": "🪐",
        "description": (
            "Une planète atteint une séparation angulaire importante par rapport "
            "au Soleil, ce qui peut favoriser son observation."
        ),
    },
    "season": {
        "category": "Événement saisonnier",
        "icon": "☀️",
        "description": (
            "Cette date marque un équinoxe ou un solstice, lié à la position "
            "annuelle de la Terre autour du Soleil."
        ),
    },
    "flyby": {
        "category": "Passage rapproché d’astéroïde",
        "icon": "☄️",
        "description": (
            "Un astéroïde géocroiseur passe à une distance calculée de la Terre; "
            "sa visibilité dépend de ses caractéristiques."
        ),
    },
}

KNOWN_NAMES = {
    "waxing crescent": "Premier croissant",
    "waxing gibbous": "Lune gibbeuse croissante",
    "waning gibbous": "Lune gibbeuse décroissante",
    "waning crescent": "Dernier croissant",
    "third quarter": "Dernier quartier",
    "new moon": "Nouvelle Lune",
    "full moon": "Pleine Lune",
    "first quarter": "Premier quartier de Lune",
    "last quarter": "Dernier quartier de Lune",
    "march equinox": "Équinoxe de mars",
    "june solstice": "Solstice de juin",
    "september equinox": "Équinoxe de septembre",
    "december solstice": "Solstice de décembre",
    "geminids": "Géminides",
    "perseids": "Perséides",
    "quadrantids": "Quadrantides",
    "lyrids": "Lyrides",
    "eta aquariids": "Êta aquarides",
    "orionids": "Orionides",
    "leonids": "Léonides",
    "ursids": "Ursides",
    "southern delta aquariids": "Delta aquarides du Sud",
}

KNOWN_PLANETS = {
    "moon": "la Lune",
    "mercury": "Mercure",
    "venus": "Vénus",
    "earth": "la Terre",
    "mars": "Mars",
    "jupiter": "Jupiter",
    "saturn": "Saturne",
    "uranus": "Uranus",
    "neptune": "Neptune",
}

KNOWN_DESCRIPTIONS = {
    ("moon", "new moon"): (
        "La Lune se trouve dans la même direction que le Soleil; sa face éclairée "
        "est tournée à l’opposé de la Terre."
    ),
    ("moon", "first quarter"): (
        "La Lune est à mi-chemin entre la nouvelle Lune et la pleine Lune au cours "
        "de son cycle."
    ),
    ("moon", "full moon"): (
        "La face visible de la Lune est entièrement éclairée par le Soleil, ce "
        "qui la rend particulièrement lumineuse dans le ciel nocturne."
    ),
    ("moon", "last quarter"): (
        "La Lune est à mi-chemin entre la pleine Lune et la nouvelle Lune; la "
        "partie éclairée diminue."
    ),
    ("shower", "geminids"): (
        "Les Géminides sont une pluie annuelle de météores provoquée par le "
        "passage de la Terre à travers les débris de l’astéroïde Phaéton."
    ),
    ("opposition", "jupiter"): (
        "Jupiter se trouve à l’opposé du Soleil dans le ciel terrestre, offrant "
        "une période particulièrement favorable à son observation."
    ),
}


# Presentation only. The API continues to return the canonical descriptions.
SHORT_EVENT_DESCRIPTIONS = {
    EVENT_TYPES["moon"]["description"]: "L’aspect de la Lune change au cours de son orbite.",
    EVENT_TYPES["shower"]["description"]: "Des débris traversés par la Terre peuvent produire des météores.",
    EVENT_TYPES["eclipse"]["description"]: "Un astre en masque un autre ou passe dans son ombre.",
    EVENT_TYPES["conjunction"]["description"]: "Deux astres se rapprochent en apparence, vus de la Terre.",
    EVENT_TYPES["opposition"]["description"]: "La planète est à l’opposé du Soleil. Observation favorisée.",
    EVENT_TYPES["elongation"]["description"]: "La planète s’écarte du Soleil en apparence. Observation parfois facilitée.",
    EVENT_TYPES["season"]["description"]: "Un équinoxe ou un solstice marque une étape de l’orbite terrestre.",
    EVENT_TYPES["flyby"]["description"]: "Passage à proximité de la Terre. Visibilité non garantie.",
    KNOWN_DESCRIPTIONS[("moon", "new moon")]: "La Lune est dans la direction du Soleil. Sa face éclairée nous tourne le dos.",
    KNOWN_DESCRIPTIONS[("moon", "first quarter")]: "La moitié du disque lunaire est éclairée et la phase croît.",
    KNOWN_DESCRIPTIONS[("moon", "full moon")]: "La face visible est entièrement éclairée.",
    KNOWN_DESCRIPTIONS[("moon", "last quarter")]: "La moitié du disque lunaire est éclairée et la phase décroît.",
    KNOWN_DESCRIPTIONS[("shower", "geminids")]: "Des débris de l’astéroïde Phaéton peuvent produire des météores.",
    KNOWN_DESCRIPTIONS[("opposition", "jupiter")]: "Jupiter est à l’opposé du Soleil. Observation favorisée.",
}


def _known_description(kind: str, title: str) -> str | None:
    normalized = title.casefold()
    if kind == "opposition" and "jupiter" in normalized:
        return KNOWN_DESCRIPTIONS[("opposition", "jupiter")]
    for (known_kind, known_title), description in KNOWN_DESCRIPTIONS.items():
        if known_kind == kind and known_title in normalized:
            return description
    return None


def _localized_name(kind: str, title: str) -> str:
    normalized = title.casefold()
    if kind == "opposition":
        for english_name, french_name in KNOWN_PLANETS.items():
            if (
                f"opposition of {english_name}" in normalized
                or f"{english_name} at opposition" in normalized
            ):
                return f"Opposition de {french_name}"
    if kind == "conjunction":
        planets = [
            french_name
            for english_name, french_name in KNOWN_PLANETS.items()
            if english_name in normalized
        ]
        if len(planets) == 2:
            return f"Conjonction de {planets[0]} et {planets[1]}"
    return next(
        (
            french_name
            for english_name, french_name in KNOWN_NAMES.items()
            if english_name in normalized
        ),
        title,
    )


def localize_event(
    event: dict[str, Any], timezone_name: str = "UTC"
) -> dict[str, Any]:
    kind = event.get("kind")
    title = event.get("title")
    timestamp = event.get("time")
    if (
        not isinstance(kind, str)
        or kind not in EVENT_TYPES
        or not isinstance(title, str)
        or not isinstance(timestamp, str)
    ):
        raise ValueError(
            "SpaceCatalog a renvoyé un événement incomplet ou non reconnu."
        )

    parsed_time = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if parsed_time.tzinfo is None:
        raise ValueError("SpaceCatalog a renvoyé une date sans fuseau horaire.")
    local_time = parsed_time.astimezone(ZoneInfo(timezone_name))
    labels = EVENT_TYPES[kind]
    normalized_title = title.casefold()
    name = _localized_name(kind, title)
    return {
        "id": event.get("id"),
        "kind": kind,
        "date": local_time.date().isoformat(),
        "time": local_time.isoformat(),
        "name": name,
        "category": labels["category"],
        "icon": MOON_ICONS.get(name, labels["icon"]) if kind == "moon" else labels["icon"],
        "description": _known_description(kind, normalized_title)
        or labels["description"],
        "url": event.get("url"),
        "source": event.get("source"),
    }


def format_api_response(
    payload: dict[str, Any],
    start_date: date,
    end_date: date,
    timezone_name: str = "UTC",
) -> dict[str, Any]:
    events = payload.get("events")
    if not isinstance(events, list):
        raise ValueError("SpaceCatalog n’a pas renvoyé la liste d’événements attendue.")
    if any(not isinstance(event, dict) for event in events):
        raise ValueError("SpaceCatalog a renvoyé un événement de format invalide.")
    meta = payload.get("meta", {})
    if not isinstance(meta, dict):
        raise ValueError("SpaceCatalog a renvoyé des métadonnées de format invalide.")
    localized = [localize_event(event, timezone_name) for event in events]
    localized = [
        event
        for event in localized
        if start_date.isoformat() <= event["date"] <= end_date.isoformat()
    ]
    localized.sort(key=lambda event: datetime.fromisoformat(event["time"]).timestamp())
    window = payload.get("utc_window")
    if window is not None:
        window = {**window, "events": [localize_event(event) for event in window["events"]]}
    release = payload.get("release")
    attribution = payload.get("attribution")
    return {
        "from": start_date.isoformat(),
        "to": end_date.isoformat(),
        "timezone": timezone_name,
        "events": localized,
        **({"utc_window": window} if window is not None else {}),
        **({"calendar": payload["calendar"]} if "calendar" in payload else {}),
        "source": {
            "name": "SpaceCatalog.org",
            "url": SPACE_CATALOG_URL,
            "release": release,
            "attribution": attribution,
            "coverage": meta.get("close_approaches"),
        },
    }
