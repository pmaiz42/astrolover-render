"""Flask web application and JSON API for AstroLover."""

from __future__ import annotations

import os
from datetime import date, timedelta

import requests
from flask import Flask, jsonify, render_template, request

from astrolover.events import format_api_response
from astrolover.providers.spacecatalog import fetch_events
from astrolover.service import build_observation

app = Flask(__name__)
app.config["CLEAR_SKY_THRESHOLD"] = float(os.getenv("CLEAR_SKY_THRESHOLD", "50"))
app.config["MIN_RECOMMENDATION_HOURS"] = int(
    os.getenv("MIN_RECOMMENDATION_HOURS", "2")
)

@app.get("/")
def index():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/v1/observation")
def observation():
    try:
        latitude = float(request.args["lat"])
        longitude = float(request.args["lon"])
        selected_date = date.fromisoformat(request.args["date"])
        if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
            raise ValueError("Les coordonnées sont hors limites.")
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


@app.get("/api/v1/events")
def astronomical_events():
    try:
        start_value, end_value = request.args["from"], request.args["to"]
        start_date = date.fromisoformat(start_value)
        end_date = date.fromisoformat(end_value)
        if start_date.isoformat() != start_value or end_date.isoformat() != end_value:
            raise ValueError("Les dates doivent suivre le format YYYY-MM-DD.")
        if start_date > end_date:
            raise ValueError("« from » doit précéder ou égaler « to ».")
        if end_date - start_date > timedelta(days=730):
            raise ValueError("La période ne peut pas dépasser deux ans.")
    except (KeyError, TypeError, ValueError) as error:
        return jsonify({"error": f"Paramètres invalides : {error}"}), 400

    try:
        payload = fetch_events(start_date, end_date)
        result = format_api_response(payload, start_date, end_date)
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
