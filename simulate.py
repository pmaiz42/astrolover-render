"""Serve AstroLover locally with simulated data and no provider transports."""

import os
import time
from datetime import datetime, timedelta, timezone

from flask import Response, jsonify, request

from zoneinfo import ZoneInfo

from astrolover.events import EVENT_TYPES
from astrolover.lunar_observation import lunar_observation
from astrolover.service import _phase_description

import app as module
from app import app

calls = []
capture_requests = False
scenario = os.getenv('ASTRO_SIM_WEATHER', 'open_meteo')
lookup = os.getenv('ASTRO_SIM_LOCATION', 'court')
TILE = '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><path fill="#e9eddf" d="M0 0h256v256H0z"/><path stroke="#c8dbc9" d="M0 256 256 0"/></svg>'

@app.before_request
def offline():
    path = request.path
    if capture_requests:
        calls.append((path, request.args.to_dict()))
    if path == "/favicon.ico":
        return "", 204
    if path in ("/", "/api/v1/lunar-phases") or path.startswith("/static/"):
        return None
    if path.startswith('/tiles/'):
        return Response(TILE, mimetype="image/svg+xml")
    if path == "/api/v1/observation":
        day = datetime.fromisoformat(request.args['date']).replace(tzinfo=timezone.utc)
        def stamp(hours):
            return (day + timedelta(hours=hours)).isoformat()
        met = scenario == 'met_norway'
        error = scenario == 'erreur'
        hours = [dict(time=stamp(17+i),time_utc=stamp(17+i),clear_sky=100-cloud,cloud_cover=cloud,relative_humidity=65)
                 for i,cloud in zip(([0,1,2,3,9,15] if met else range(14)), [20,35,45,18,0,37,71,88,95,73,46,35,22,15])]
        provider = 'https://api.met.no/' if met else 'https://open-meteo.com/'
        moon = lunar_observation(float(request.args["lat"]), float(request.args["lon"]),
                                 day.date(), ZoneInfo("Europe/Zurich"))
        moon["phase"] = _phase_description(moon["phase_value"])
        return jsonify(timezone='Europe/Zurich', timezone_source='open_meteo',
            night=dict(sunset=stamp(16),sunrise=stamp(31),status='normal',source='local'),
            moon=moon,
            forecast=dict(status='unavailable' if error else 'partial' if met else 'complete',
                          source='open_meteo' if error else scenario,hours=[] if error else hours,
                          available_hours=len(hours),sample_steps_seconds=[3600,21600],age_seconds=60,
                          attribution=dict(url=provider,name='MET Norway' if met else 'Open-Meteo',
                                           license='https://creativecommons.org/licenses/by/4.0/'),
                          error=dict(code='quota') if error else None),
            recommendation=None if (met or error) else dict(start=stamp(20),end=stamp(24),
                                                             explanation='Ciel majoritairement dégagé pendant quatre heures.'))
    if path == "/api/v1/events":
        if scenario == 'erreur':
            return jsonify(error='Indisponible'),503
        start=datetime.fromisoformat(request.args['from']).replace(tzinfo=timezone.utc)
        return jsonify(events=[dict(id='fixture',type='meteor_shower',name='Géminides',icon=EVENT_TYPES['shower']['icon'],description='Maximum simulé de la pluie de météores des Géminides.',date=start.date().isoformat(),time=(start+timedelta(hours=20)).isoformat())],
                       attribution=dict(name='SpaceCatalog',url='https://spacecatalog.org/'))
    if path == "/api/v1/location":
        time.sleep(0.55)
        if lookup == "error":
            return jsonify(error="Nom du lieu indisponible"), 503
        name = "Observatoire de Genève"
        road = "Chemin des Maillettes"
        if lookup == "long":
            name = "Observatoire astronomique intercommunal du Haut-Plateau et de la Vallée des Étoiles"
            road = "Route panoramique de la Réserve naturelle des Grandes-Crêtes"
        return jsonify(name=name, locality="Versoix", country="Suisse", source="OpenStreetMap",
                       address={"road": road, "house_number": "51", "postcode": "1290",
                                "city": "Versoix", "state": "Canton de Genève", "country": "Suisse"})
    if path == "/api/v1/best-location":
        return jsonify(status="no_better_location")
    if path == "/api/v1/best-location/cancel":
        return "", 204
    return jsonify(error='Route non simulée'), 400

@app.after_request
def deny_external(response):
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"
    return response


render_template = module.render_template


def render_local(*args, **kwargs):
    kwargs.update(
        map_tile_url="/tiles/{z}/{x}/{y}.svg",
        map_attribution="Fond de carte simulé",
        geocode_enabled=lookup != "off",
    )
    return render_template(*args, **kwargs)


module.render_template = render_local

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050)
