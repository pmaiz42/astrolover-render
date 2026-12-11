"""Cold end-to-end search benchmark against the preceding Git revision, without network."""

import os
import sys
from statistics import median
from subprocess import check_output
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from types import ModuleType
from unittest.mock import patch

from benchmark_search import ORIGIN, RADII
from test_weather_optimization import DAY, payload, response

from astrolover import best_location
from astrolover.providers import open_meteo
from astrolover.quota_manager import QuotaManager
from astrolover.weather_cache import WeatherCache

DELAY = 0.02


def baseline_module(path, name):
    source = check_output(["git", "show", f"aa60beb:Partie-2/{path}"], text=True)
    module = ModuleType(name)
    module.__file__ = os.path.abspath(path)
    sys.modules[name] = module
    exec(compile(source, path, "exec"), module.__dict__)
    return module


def synthetic(point, days=8):
    latitude, longitude = point
    cloud = max(
        0, min(80, 32 + (latitude - ORIGIN[0]) * 80 - (longitude - ORIGIN[1]) * 90)
    )
    return payload(point, days=days, cloud=cloud)


def transport(params):
    sleep(DELAY)
    points = zip(
        map(float, params["latitude"].split(",")),
        map(float, params["longitude"].split(",")),
    )
    forecasts = [synthetic(point) for point in points]
    return response(forecasts if len(forecasts) > 1 else forecasts[0])


def benchmark():
    baseline = baseline_module("astrolover/best_location.py", "baseline_best_location")
    baseline.is_land = baseline_module(
        "astrolover/landmask.py", "baseline_landmask"
    ).is_land
    parser = baseline_module(
        "astrolover/providers/open_meteo.py", "baseline_open_meteo"
    )

    def legacy_provider(points, day):
        sleep(DELAY)
        return tuple(
            parser._parse_multi_forecast(synthetic(point, days=2), day)
            for point in points
        )

    print("rayon | ancien ms / HTTP / unités | nouveau ms / HTTP / unités / arrêt")
    for radius in RADII:
        old_times, new_times, warm_times = [], [], []
        for _ in range(3):
            started = perf_counter()
            old = baseline._compute_search_best_location(
                *ORIGIN, DAY, radius, forecast_provider=legacy_provider
            )
            old_times.append(1000 * (perf_counter() - started))
            with TemporaryDirectory() as temp:
                path = os.path.join(temp, "weather.sqlite")
                with (
                    patch.object(
                        open_meteo,
                        "stores",
                        return_value=(WeatherCache(path), QuotaManager(path)),
                    ),
                    patch.object(open_meteo, "_transport", side_effect=transport),
                ):
                    started = perf_counter()
                    new = best_location.search_best_location(*ORIGIN, DAY, radius)
                    new_times.append(1000 * (perf_counter() - started))
                    started = perf_counter()
                    warm = best_location.search_best_location(*ORIGIN, DAY, radius)
                    warm_times.append(1000 * (perf_counter() - started))
                    assert (
                        warm["analysis"]["search_cache_hit"]
                        and warm["analysis"]["http_requests"] == 0
                    )
                    best_location._search_cache.clear()
        stats = new["analysis"]
        print(
            radius,
            "|",
            round(median(old_times), 1),
            1,
            old["analysis"]["locations_analyzed"],
            "|",
            round(median(new_times), 1),
            stats["http_requests"],
            stats["quota_units"],
            stats["stop_reason"],
            "\tchaud",
            round(median(warm_times), 3),
            "ms / 0 HTTP",
        )


if __name__ == "__main__":
    benchmark()
