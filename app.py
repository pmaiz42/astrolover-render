"""Flask web application and JSON API for AstroLover."""

from __future__ import annotations

import os
from datetime import date, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from astrolover.best_location import (
    MAX_SEARCH_RADIUS_KM,
    MIN_SEARCH_RADIUS_KM,
    search_best_location,
)
from astrolover.events import KNOWN_NAMES, KNOWN_PLANETS, format_api_response
from astrolover.providers.nominatim import reverse_geocode
from astrolover.providers.spacecatalog import fetch_events
from astrolover.service import build_observation
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config["CLEAR_SKY_THRESHOLD"] = float(os.getenv("CLEAR_SKY_THRESHOLD", "50"))
app.config["MIN_RECOMMENDATION_HOURS"] = int(
    os.getenv("MIN_RECOMMENDATION_HOURS", "2")
)


@app.get("/")
def index():
    return render_template(
        "index.html", localized_event_names=list(KNOWN_NAMES.values()),
        localized_planet_names=list(KNOWN_PLANETS.values()),
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/v1/observation")
def observation():
    try:
        latitude = float(request.args["lat"])
        longitude = float(request.args["lon"])
        date_value = request.args["date"]
        selected_date = date.fromisoformat(date_value)
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Les coordonnées sont hors limites.")
        if selected_date.isoformat() != date_value or selected_date == date.max:
            raise ValueError("Indiquez une date YYYY-MM-DD avec un lendemain valide.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400

    try:
        result = build_observation(
            latitude,
            longitude,
            selected_date,
            clear_sky_threshold=app.config["CLEAR_SKY_THRESHOLD"],
            minimum_hours=app.config["MIN_RECOMMENDATION_HOURS"],
        )
    except (requests.RequestException, ValueError) as error:
        app.logger.warning("Échec des fournisseurs AstroLover : %s", error)
        return (
            jsonify(
                {
                    "error": "Une source de données est indisponible.",
                    "detail": str(error),
                }
            ),
            502,
        )
    return jsonify(result)


@app.get("/api/v1/best-location")
def best_location():
    try:
        latitude = float(request.args["lat"])
        longitude = float(request.args["lon"])
        date_value = request.args["date"]
        selected_date = date.fromisoformat(date_value)
        radius_km = int(request.args["radius_km"])
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Les coordonnées sont hors limites.")
        if selected_date.isoformat() != date_value or selected_date == date.max:
            raise ValueError("Indiquez une date YYYY-MM-DD avec un lendemain valide.")
        if not MIN_SEARCH_RADIUS_KM <= radius_km <= MAX_SEARCH_RADIUS_KM:
            raise ValueError("Le rayon doit être un entier compris entre 1 et 50 km.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400

    try:
        result = search_best_location(
            latitude,
            longitude,
            selected_date,
            radius_km,
            clear_sky_threshold=app.config["CLEAR_SKY_THRESHOLD"],
            minimum_hours=app.config["MIN_RECOMMENDATION_HOURS"],
        )
    except (OSError, requests.RequestException, ValueError) as error:
        app.logger.warning("Échec de la recherche du meilleur lieu : %s", error)
        return (
            jsonify(
                {
                    "error": "La recherche météo est temporairement indisponible.",
                    "detail": str(error),
                }
            ),
            502,
        )
    return jsonify(result)


@app.get("/api/v1/location")
def location():
    try:
        latitude = float(request.args["lat"])
        longitude = float(request.args["lon"])
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Les coordonnées sont hors limites.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400

    try:
        result = reverse_geocode(latitude, longitude)
    except (requests.RequestException, ValueError) as error:
        app.logger.warning("Échec du géocodage OpenStreetMap : %s", error)
        return (
            jsonify(
                {
                    "error": "Le nom du lieu est temporairement indisponible.",
                    "detail": str(error),
                }
            ),
            502,
        )
    return jsonify(result)


@app.get("/api/v1/events")
def astronomical_events():
    try:
        start_value, end_value = request.args["from"], request.args["to"]
        start_date = date.fromisoformat(start_value)
        end_date = date.fromisoformat(end_value)
        timezone_name = request.args.get("timezone", "UTC")
        try:
            ZoneInfo(timezone_name)
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise ValueError("Le fuseau horaire n’est pas reconnu.") from error
        if start_date.isoformat() != start_value or end_date.isoformat() != end_value:
            raise ValueError("Les dates doivent suivre le format YYYY-MM-DD.")
        if start_date > end_date:
            raise ValueError("« from » doit précéder ou égaler « to ».")
        if end_date - start_date > timedelta(days=730):
            raise ValueError("La période ne peut pas dépasser deux ans.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400

    try:
        payload = fetch_events(start_date, end_date, timezone_name)
        result = format_api_response(
            payload, start_date, end_date, timezone_name
        )
    except (requests.RequestException, ValueError) as error:
        app.logger.warning("Échec du fournisseur SpaceCatalog : %s", error)
        return (
            jsonify(
                {
                    "error": (
                        "Les événements astronomiques sont "
                        "temporairement indisponibles."
                    ),
                    "detail": str(error),
                }
            ),
            502,
        )
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), threaded=True)
