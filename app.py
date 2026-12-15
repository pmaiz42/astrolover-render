"""Flask web application and JSON API for AstroLover."""

from __future__ import annotations

import os
import sqlite3
from datetime import date, timedelta
from threading import BoundedSemaphore
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests
from astrolover.best_location import (
    MAX_SEARCH_RADIUS_KM,
    MIN_SEARCH_RADIUS_KM,
    search_best_location,
)
from astrolover.events import (
    KNOWN_NAMES,
    KNOWN_PLANETS,
    SHORT_EVENT_DESCRIPTIONS,
    format_api_response,
)
from astrolover.lunar_observation import civil_moon_phase
from astrolover.nominatim_cache import GeocodeUnavailable
from astrolover.providers.nominatim import nominatim_enabled, reverse_geocode
from astrolover.providers.open_meteo import stores
from astrolover.providers.spacecatalog import fetch_events
from astrolover.quota_manager import QuotaUnavailable
from astrolover.service import build_observation
from astrolover.spacecatalog_cache import CalendarUnavailable
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
_expensive_capacity = BoundedSemaphore(max(1, min(5, int(os.getenv("ASTRO_BUSY_CAPACITY", "5")))))
app.config["MET_WEATHER_FALLBACK_ENABLED"] = os.getenv("MET_WEATHER_FALLBACK_ENABLED", "").lower() in {"1", "true", "yes"}
app.config["CLEAR_SKY_THRESHOLD"] = float(os.getenv("CLEAR_SKY_THRESHOLD", "50"))
app.config["MIN_RECOMMENDATION_HOURS"] = int(
    os.getenv("MIN_RECOMMENDATION_HOURS", "2")
)
if not (
    0 <= app.config["CLEAR_SKY_THRESHOLD"] <= 100
    and 1 <= app.config["MIN_RECOMMENDATION_HOURS"] <= 25
):
    raise ValueError("Seuil de ciel dégagé ou durée de recommandation invalide.")


def _night_date(raw):
    day = date.fromisoformat(raw)
    if day.isoformat() != raw or not 2 <= day.year <= 9998:
        raise ValueError("Indiquez une date YYYY-MM-DD comprise entre les années 0002 et 9998.")
    return day


@app.get("/")
def index():
    configured_tile_url = os.getenv("MAP_TILE_URL", "").strip()
    tile_url = configured_tile_url
    if not tile_url.startswith("https://") or not all(key in tile_url for key in ("{z}", "{x}", "{y}")):
        tile_url = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    if not configured_tile_url:
        map_attribution = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
    else:
        map_attribution = os.getenv("MAP_ATTRIBUTION", "").strip()
    return render_template(
        "index.html", localized_event_names=list(KNOWN_NAMES.values()),
        localized_planet_names=list(KNOWN_PLANETS.values()),
        short_event_descriptions=SHORT_EVENT_DESCRIPTIONS,
        map_tile_url=tile_url,
        map_attribution=map_attribution,
        geocode_enabled=os.getenv("NOMINATIM_AUTO_ENABLED", "0").strip().lower() in {"1", "true", "yes"},
    )


@app.after_request
def cache_versioned_leaflet(response):
    filename = (request.view_args or {}).get("filename", "")
    if (request.endpoint == "static" and filename.startswith("vendor/leaflet-1.9.4/")
            and response.status_code in (200, 206, 304)):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return response


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/v1/observation")
def observation():
    try:
        latitude = float(request.args["lat"])
        longitude = float(request.args["lon"])
        selected_date = _night_date(request.args["date"])
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Les coordonnées sont hors limites.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400
    if not _expensive_capacity.acquire(timeout=0.1):
        return jsonify({"error": "Capacité temporairement saturée."}), 503

    try:
        result = build_observation(
            latitude,
            longitude,
            selected_date,
            clear_sky_threshold=app.config["CLEAR_SKY_THRESHOLD"],
            minimum_hours=app.config["MIN_RECOMMENDATION_HOURS"],
            met_weather_enabled=app.config["MET_WEATHER_FALLBACK_ENABLED"],
        )
    except QuotaUnavailable as error:
        response = jsonify({"error": str(error)})
        if error.retry_after is not None:
            response.headers["Retry-After"] = str(error.retry_after)
        return response, 429
    except (requests.RequestException, sqlite3.Error, ValueError) as error:
        app.logger.warning("Échec des fournisseurs AstroLover (%s)", type(error).__name__)
        return jsonify({"error": "Une source de données est indisponible."}), 502
    finally:
        _expensive_capacity.release()
    return jsonify(result)


def _search_token(value):
    return UUID(value).hex if value else None


@app.post("/api/v1/best-location/cancel")
def cancel_best_location():
    try:
        token = _search_token(request.args.get("search_id"))
    except ValueError:
        token = None
    if token is None:
        return jsonify({"error": "Identifiant de recherche invalide."}), 400
    try:
        stores()[0].cancel_search(token)
    except sqlite3.Error:
        return jsonify({"error": "Annulation temporairement indisponible."}), 503
    return "", 204


@app.get("/api/v1/best-location")
def best_location():
    try:
        latitude = float(request.args["lat"])
        longitude = float(request.args["lon"])
        selected_date = _night_date(request.args["date"])
        token = _search_token(request.args.get("search_id"))
        radius_km = int(request.args["radius_km"])
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Les coordonnées sont hors limites.")
        if not MIN_SEARCH_RADIUS_KM <= radius_km <= MAX_SEARCH_RADIUS_KM:
            raise ValueError("Le rayon doit être un entier compris entre 1 et 50 km.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400
    if not _expensive_capacity.acquire(timeout=0.1):
        return jsonify({"error": "Capacité temporairement saturée."}), 503

    try:
        cancellation = {"cancelled": lambda: stores()[0].is_cancelled(token)} if token else {}
        result = search_best_location(
            latitude,
            longitude,
            selected_date,
            radius_km,
            clear_sky_threshold=app.config["CLEAR_SKY_THRESHOLD"],
            minimum_hours=app.config["MIN_RECOMMENDATION_HOURS"],
            **cancellation,
        )
    except (OSError, sqlite3.Error, requests.RequestException, ValueError) as error:
        app.logger.warning("Échec de la recherche du meilleur lieu (%s)", type(error).__name__)
        return jsonify({"error": "La recherche météo est temporairement indisponible."}), 502
    finally:
        _expensive_capacity.release()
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
    if not nominatim_enabled():
        return jsonify({"error": "Le géocodage automatique est désactivé."}), 503

    try:
        result = reverse_geocode(latitude, longitude)
    except GeocodeUnavailable as error:
        if error.reason not in ("busy", "suspended", "disabled"):
            app.logger.warning("Géocodage indisponible (%s)", error.reason)
        return jsonify({"error": "Le nom du lieu est temporairement indisponible."}), 503
    return jsonify(result)


@app.get("/api/v1/lunar-phases")
def weekly_lunar_phases():
    try:
        start = _night_date(request.args["from"])
        zone = ZoneInfo(request.args["timezone"])
        days = [start + timedelta(days=offset) for offset in range(7)]
        _night_date(days[-1].isoformat())
    except (KeyError, ValueError, ZoneInfoNotFoundError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400

    phases = {}
    for day in days:
        angle, fraction = civil_moon_phase(day, zone)
        phases[day.isoformat()] = {
            "phase_value": angle,
            "illuminated_fraction": fraction,
        }
    return jsonify({"phases": phases})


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
        if start_date.year < 2 or end_date.year > 9998:
            raise ValueError("Les années du calendrier doivent être comprises entre 0002 et 9998.")
        if end_date - start_date > timedelta(days=730):
            raise ValueError("La période ne peut pas dépasser deux ans.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400

    try:
        options = {"browser_window": True} if request.args.get("utc_window") == "1" else {}
        payload = fetch_events(start_date, end_date, timezone_name, **options)
        result = format_api_response(
            payload, start_date, end_date, timezone_name
        )
    except (CalendarUnavailable, requests.RequestException, ValueError) as error:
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
    if result.get("calendar", {}).get("status") == "unavailable":
        result["error"] = "Les événements astronomiques sont temporairement indisponibles."
        return jsonify(result), 502
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), threaded=True)
