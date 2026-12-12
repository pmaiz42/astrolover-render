"""Offline regressions from the final scientific audit."""
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from app import app
from astrolover import best_location, service
from astrolover.landmask import is_land
from astrolover.providers.open_meteo import Forecast, _daily_dates, _parse_multi_forecast
from astrolover.scoring import quality_intervals
from astrolover.timezones import resolve_timezone

UTC = timezone.utc
DAY = date(2026, 12, 11)
BASE = datetime(2026, 12, 11, 20, tzinfo=UTC)
STEP = timedelta(hours=1)


class ScientificAuditTests(unittest.TestCase):
    def test_a01_precipitation_ends_at_timestamp_and_tail_is_unknown(self):
        hours = tuple(dict(time=BASE + i * STEP, cloud_cover=0, visibility=25000,
                           precipitation=rain) for i, rain in enumerate((4, 0, 2)))
        with patch("astrolover.scoring.sky_geometry", return_value=(-25, -20, 0)):
            rows = quality_intervals(Forecast("UTC", hours), BASE, BASE + 3 * STEP, 46, 6)
        self.assertEqual([row["quality"] for row in rows], [100, 0, None])

    def test_a02_geographic_reference_points(self):
        for point, expected in (
            ((0, -150), False), ((-89, 0), True), ((-90, 0), True),
            ((-89, 180), True), ((-89, -180), True), ((-60, 180), False),
            ((47.6, -87.5), False), ((46.2044, 6.1432), True),
            ((-42, 147), True), ((64.85, -147.72), True), ((0, 0), False),
        ):
            with self.subTest(point=point):
                self.assertEqual(is_land(*point), expected)

    def test_a03_daily_boundary_uses_response_offset(self):
        boundary = datetime(2026, 10, 25, 22, tzinfo=UTC)
        payload = {"daily": {"time": [boundary.timestamp()]}, "utc_offset_seconds": 7200}
        self.assertEqual(_daily_dates(payload, ZoneInfo("Europe/Zurich")), [date(2026, 10, 26)])

    def test_a04_sparse_baseline_is_not_a_comparable_zero(self):
        def forecasts(coords, _):
            return [
                Forecast(
                    "UTC",
                    tuple(dict(time=BASE + i * STEP, cloud_cover=0, visibility=25000,
                               precipitation=0 if point != coords[0] or i == 1 else None)
                          for i in range(4)),
                    sunset=BASE, sunrise=BASE + 3 * STEP, enriched=True,
                )
                for point in coords
            ]
        with patch("astrolover.scoring.sky_geometry", return_value=(-25, -20, 0)), \
                patch("astrolover.best_location.is_land", return_value=True):
            result = best_location._compute_search_best_location(46, 6, DAY, 5,
                                                                 forecast_provider=forecasts)
        self.assertIsNone(result["best_location"])

    def test_a14_diomede_candidate_uses_origin_utc_window(self):
        origin = best_location._origin(65.76, -168.95)
        candidate = best_location.project(*origin.coordinates, (65.78, -169.05))
        def forecasts(coords, _):
            results = []
            for point in coords:
                original = point == origin.coordinates
                shift = 0 if original else -21
                hours = tuple(
                    dict(time=BASE + i * STEP, cloud_cover=80 if original else 0,
                         visibility=25000, precipitation=0)
                    for i in range(shift, 5 if original or covers_origin else shift + 5)
                )
                results.append(Forecast(
                    "America/Nome" if original else "Asia/Anadyr", hours,
                    sunset=BASE + shift * STEP, sunrise=BASE + (shift + 4) * STEP,
                    enriched=True,
                ))
            return results
        for covers_origin in (False, True):
            with self.subTest(covers_origin=covers_origin), \
                    patch("astrolover.scoring.sky_geometry", return_value=(-25, -20, 0)), \
                    patch("astrolover.best_location.virtual_points", return_value=(candidate,)), \
                    patch("astrolover.best_location.is_land", return_value=True):
                result = best_location._compute_search_best_location(
                    *origin.coordinates, DAY, 10, forecast_provider=forecasts
                )
                self.assertIsNone(result["best_location"])

    def test_a15_lord_howe_keeps_utc_native_lattice(self):
        start = datetime(2026, 10, 3, 14, 30, tzinfo=UTC)
        end = start + 4 * STEP
        stamps = [start + i * STEP for i in (0, 1, 3, 4)]
        body = {
            "timezone": "Australia/Lord_Howe", "utc_offset_seconds": 37800,
            "hourly": {"time": [t.timestamp() for t in stamps], "cloud_cover": [0]*4,
                       "is_day": [0]*4, "visibility": [25000]*4, "precipitation": [0]*4},
            "daily": {"time": ["2026-10-03", "2026-10-04"],
                      "sunset": [start.timestamp(), None], "sunrise": [None, end.timestamp()]},
        }
        day = date(2026, 10, 3)
        forecast = _parse_multi_forecast(body, day)
        with patch("astrolover.service.lunar_observation", return_value={"phase_value": None}):
            result = service.build_observation(-31.55, 159.08, day, weather_provider=lambda *_: forecast)
        self.assertEqual(result["forecast"]["expected_hours"], 4)
        self.assertEqual(result["forecast"]["available_hours"], 3)
        self.assertEqual(result["forecast"]["status"], "partial")
        self.assertEqual(result["forecast"]["quality_expected_seconds"], 14400)
        self.assertEqual(result["forecast"]["quality_available_seconds"], 7200)

    def test_a16_sparse_weather_cannot_override_solar_crossing(self):
        forecast = Forecast("UTC", (), sunset=BASE, is_day=((BASE, 0),))
        status, sunset, sunrise = service.forecast_night(forecast, DAY, UTC)
        self.assertEqual((status, sunset, sunrise), ("unavailable", BASE, None))

    def test_a17_darjeeling_does_not_inherit_thimphu(self):
        zone, source = resolve_timezone(27.041, 88.266)
        self.assertEqual((zone.key, source), ("UTC", "utc_fallback"))

    def test_a18_calendar_underflow_rejected_before_provider(self):
        with patch("app.build_observation", return_value={}) as build:
            result = app.test_client().get("/api/v1/observation?lat=0&lon=0&date=0001-01-01")
        self.assertEqual(result.status_code, 400)
        self.assertTrue(result.is_json)
        build.assert_not_called()

    def test_a01_bulletin_exposes_the_same_rain_as_the_score(self):
        hours = tuple(dict(time=BASE + i * STEP, cloud_cover=0, visibility=25000,
                           precipitation=rain) for i, rain in enumerate((7, 0.2, 0)))
        forecast = Forecast("UTC", hours, sunset=BASE, sunrise=BASE + STEP * 3,
                            enriched=True, utc_offset_seconds=0)
        with patch("astrolover.scoring.sky_geometry", return_value=(-25, -20, 0)), \
                patch("astrolover.service.lunar_observation", return_value={"phase_value": None}):
            result = service.build_observation(46, 6, DAY, weather_provider=lambda *_: forecast)
        self.assertEqual([row["precipitation_mm"] for row in result["forecast"]["hours"]],
                         [0.2, 0, None])
        self.assertEqual(result["forecast"]["quality_expected_seconds"], 10800)
        self.assertEqual(result["forecast"]["quality_available_seconds"], 7200)

    def test_a02_polygon_hole_keeps_encoded_coordinates(self):
        from astrolover.landmask import _contains, _polygons

        polygon, = _polygons({
            "type": "Polygon",
            "coordinates": [
                [[170, 0], [180, 0], [180, 10], [170, 10], [170, 0]],
                [[173, 3], [177, 3], [177, 7], [173, 7], [173, 3]],
            ]
        })
        self.assertTrue(_contains(polygon, 5, 179))
        self.assertFalse(_contains(polygon, 5, 175))
        self.assertFalse(_contains(polygon, 5, -179))

    def test_a03_cache_and_ephemerides_use_distinct_time_conventions(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from astrolover.weather_cache import WeatherCache

        day = date(2026, 10, 26)
        boundary = datetime(2026, 10, 25, 22, tzinfo=UTC)
        sunset = boundary + STEP * 18
        sunrise = boundary + STEP * 32
        body = {
            "timezone": "Europe/Zurich", "utc_offset_seconds": 7200,
            "hourly": {"time": [], "cloud_cover": [], "is_day": []},
            "daily": {"time": [boundary.timestamp(), (boundary + STEP * 24).timestamp()],
                      "sunset": [sunset.timestamp(), None], "sunrise": [None, sunrise.timestamp()]},
        }
        forecast = _parse_multi_forecast(body, day)
        self.assertEqual((forecast.sunset, forecast.sunrise), (sunset, sunrise))
        self.assertEqual(forecast.sunset.astimezone(ZoneInfo(forecast.timezone)).hour, 17)
        now = sunset.timestamp() - 60
        with TemporaryDirectory() as temp:
            cache = WeatherCache(Path(temp) / "weather.sqlite", clock=lambda: now)
            fetched = now - 2300
            self.assertEqual(cache.expires(fetched, day, forecast.timezone, body),
                             sunset.timestamp())

    def test_a16_real_polar_solstices_and_midnight_crossing(self):
        from astrolover.astronomy import local_solar_night

        coords = (78.2232, 15.6469)
        zone = ZoneInfo("Arctic/Longyearbyen")
        self.assertEqual(local_solar_night(*coords, date(2026, 6, 21), zone)[0], "polar_day")
        status, start, end = local_solar_night(*coords, date(2026, 12, 21), zone)
        self.assertEqual(status, "polar_night")
        self.assertEqual(end.astimezone(UTC) - start.astimezone(UTC), timedelta(days=1))

        status, start, end = local_solar_night(*coords, date(2026, 10, 26), zone)
        self.assertEqual(status, "unavailable")
        self.assertIsNotNone(start)
        self.assertIsNone(end)

        status, start, end = local_solar_night(46.2044, 6.1432, DAY, ZoneInfo("Europe/Zurich"))
        self.assertEqual(status, "normal")
        self.assertEqual((start.date(), end.date()), (DAY, DAY + timedelta(days=1)))

    def test_a18_nonfinite_and_negative_exploitation_parameters(self):
        import importlib
        import os

        from astrolover import optimization, sampling, scoring

        for module, key, value in (
            (optimization, "ASTRO_UCB_KAPPA", "nan"),
            (sampling, "ASTRO_SAMPLE_MIN_KM", "-1"),
            (scoring, "ASTRO_TWILIGHT_DEGREES", "inf"),
        ):
            with self.subTest(key=key):
                try:
                    with patch.dict(os.environ, {key: value}):
                        with self.assertRaises(ValueError):
                            importlib.reload(module)
                finally:
                    importlib.reload(module)
