import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from email.utils import formatdate
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

import requests
from test_weather_optimization import DAY, STAMP, payload

from app import app
from astrolover import service
from astrolover.best_location import search_best_location
from astrolover.met_cache import MetCache, MetForecastCache
from astrolover.providers import met_locationforecast as met
from astrolover.providers import met_norway as moon
from astrolover.providers import open_meteo as om
from astrolover.quota_manager import QuotaManager
from astrolover.weather_cache import WeatherCache

ORIGIN = (46.2044, 6.1432)
AGENT = "AstroLover-test/1.0 https://example.invalid/contact"
START = datetime(2026, 12, 11, 16, tzinfo=timezone.utc)


def compact():
    times = [START + timedelta(hours=i) for i in (1, 2, 8, 26, 32)]
    series = []
    for offset, instant in enumerate(times):
        values = {"relative_humidity": 67}
        if offset != 1:
            values["cloud_area_fraction"] = 29
        size = 1 if offset < 2 else 6
        series.append(
            {
                "time": instant.isoformat(),
                "data": {
                    "instant": {"details": values},
                    f"next_{size}_hours": {
                        "details": {"precipitation_amount": 0.6 if offset else 0}
                    },
                },
            }
        )
    return {
        "type": "Feature",
        "geometry": {"coordinates": [6.142, 46.205, 389]},
        "properties": {
            "meta": {
                "updated_at": START.isoformat(),
                "units": {
                    "cloud_area_fraction": "%",
                    "relative_humidity": "%",
                    "precipitation_amount": "mm",
                },
            },
            "timeseries": series,
        },
    }


def reply(body=None, status=200, **headers):
    response = requests.Response()
    response.status_code = status
    response.headers.update(headers)
    response._content = json.dumps(body).encode() if body is not None else b""
    return response


class MetLocationforecastTests(TestCase):
    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory())
        self.path = Path(tmp) / "met.sqlite"
        self.now = STAMP
        self.moon_cache = MetCache(self.path, clock=lambda: self.now, wait=self.wait)
        self.cache = MetForecastCache(self.path, clock=lambda: self.now, wait=self.wait)
        self.enterContext(patch.dict("os.environ", {"MET_NORWAY_USER_AGENT": AGENT}))
        self.enterContext(patch.object(met, "met_cache", return_value=self.moon_cache))
        self.enterContext(patch.object(met, "forecast_cache", return_value=self.cache))
        self.enterContext(patch.object(moon, "met_cache", return_value=self.moon_cache))
        self.transport = self.enterContext(
            patch.object(met, "_transport", return_value=reply(compact()))
        )

    def wait(self, delay):
        self.now += delay

    def test_fresh_block_normalization_and_reuse_across_workers(self):
        first = met.fetch_locationforecast(*ORIGIN)
        self.now += 1800
        with patch.object(
            met,
            "forecast_cache",
            return_value=MetForecastCache(self.path, clock=lambda: self.now),
        ):
            again = met.fetch_locationforecast(46.20449, 6.14329)
        self.assertEqual(first["data"], again["data"])
        self.assertEqual(again["cache"], "hit")
        self.assertEqual(again["fetched"], first["fetched"])
        self.transport.assert_called_once()
        self.assertEqual(
            self.transport.call_args.args[1], {"lat": "46.2044", "lon": "6.1432"}
        )
        self.assertEqual(first["data"]["samples"][1]["cloud"], None)
        self.assertEqual(first["data"]["precipitation"][0]["amount_mm"], 0)
        self.assertEqual(first["data"]["precipitation"][2]["amount_mm"], 0.6)
        self.assertNotIn("visibility", first["data"]["samples"][0])

    def test_expiry_304_and_no_artificial_refresh_on_hit(self):
        last = formatdate(self.now - 60, usegmt=True)
        deadline = self.now + 4 * 3600
        self.transport.side_effect = [
            reply(
                compact(),
                **{
                    "Cache-Control": "max-age=60",
                    "Expires": formatdate(deadline, usegmt=True),
                    "Last-Modified": last,
                },
            ),
            reply(status=304, **{"Cache-Control": "max-age=600"}),
        ]
        first = met.fetch_locationforecast(*ORIGIN)
        self.now = deadline - 1
        with self.assertRaisesRegex(met.ForecastUnavailable, "revalidation_deferred"):
            met.fetch_locationforecast(*ORIGIN, allow_stale=False)
        self.assertTrue(met.fetch_locationforecast(*ORIGIN)["stale"])
        self.assertEqual(self.transport.call_count, 1)
        self.now = deadline
        refreshed = met.fetch_locationforecast(*ORIGIN)
        self.assertEqual(self.transport.call_args.args[2]["If-Modified-Since"], last)
        self.assertEqual(refreshed["data"], first["data"])
        self.assertEqual(refreshed["fetched"], deadline)
        self.assertFalse(refreshed["stale"])

    def test_must_revalidate_and_no_store_do_not_leak_expired_data(self):
        for offset, policy in enumerate(("max-age=1, must-revalidate", "no-store")):
            coordinates = 46 + offset, 6
            self.transport.return_value = reply(compact(), **{"Cache-Control": policy})
            met.fetch_locationforecast(*coordinates)
            self.now += 60
            with self.assertRaises(met.ForecastUnavailable):
                met.fetch_locationforecast(*coordinates)
        self.assertEqual(self.transport.call_count, 2)

    def test_concurrent_identical_requests_share_one_response(self):
        def delayed(*args, **kwargs):
            sleep(0.08)
            return reply(compact())

        self.transport.side_effect = delayed
        with ThreadPoolExecutor(4) as pool:
            data = list(
                pool.map(lambda _: met.fetch_locationforecast(*ORIGIN), range(4))
            )
        self.assertEqual({entry["cache"] for entry in data}, {"hit", "validated"})
        self.transport.assert_called_once()

    def test_weather_429_pauses_sunrise_and_weather_for_other_points(self):
        self.transport.return_value = reply(status=429, **{"Retry-After": "240"})
        with self.assertRaisesRegex(met.ForecastUnavailable, "quota"):
            met.fetch_locationforecast(*ORIGIN)
        with patch.object(moon, "_transport") as transport:
            with self.assertRaises(moon.LunarUnavailable):
                moon.fetch_moon_day(*ORIGIN, DAY, "Europe/Zurich")
            transport.assert_not_called()
        with self.assertRaisesRegex(met.ForecastUnavailable, "quota"):
            met.fetch_locationforecast(47, 6)
        self.assertEqual(self.moon_cache.pause("any")[0], self.now + 240)
        self.transport.assert_called_once()

    def test_sunrise_429_pauses_weather(self):
        with patch.object(
            moon, "_transport", return_value=reply(status=429, **{"Retry-After": "100"})
        ):
            with self.assertRaises(moon.LunarUnavailable):
                moon.fetch_moon_day(*ORIGIN, DAY, "Europe/Zurich")
        with self.assertRaises(met.ForecastUnavailable):
            met.fetch_locationforecast(*ORIGIN)
        self.transport.assert_not_called()

    def test_shared_normal_pacing_and_no_cache_mix(self):
        sends = []

        def timing(*args, **kwargs):
            sends.append(self.now)
            return reply(compact())

        with patch.object(
            moon, "_transport", side_effect=lambda *a: self.record_lunar(sends)
        ):
            moon.fetch_moon_day(*ORIGIN, DAY, "Europe/Zurich")
        self.transport.side_effect = timing
        met.fetch_locationforecast(*ORIGIN)
        self.assertAlmostEqual(sends[1] - sends[0], 0.11, places=4)
        with closing(self.cache.connect()) as db:
            self.assertEqual(
                db.execute("SELECT count(*) FROM moon_cache").fetchone()[0], 1
            )
            self.assertEqual(
                db.execute("SELECT count(*) FROM forecast_cache").fetchone()[0], 1
            )

    def record_lunar(self, sends):
        sends.append(self.now)
        return reply({"properties": {"moonphase": {"value": 5}}})

    def test_evicted_payload_keeps_minimum_request_delay(self):
        met.fetch_locationforecast(*ORIGIN)
        self.cache.capacity = 1
        met.fetch_locationforecast(47, 6)
        with self.assertRaisesRegex(met.ForecastUnavailable, "revalidation_deferred"):
            met.fetch_locationforecast(*ORIGIN)
        self.assertEqual(self.transport.call_count, 2)


class BulletinFallbackTests(TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.now = STAMP
        self.weather = WeatherCache(directory / "open.sqlite", clock=lambda: self.now)
        self.quota = QuotaManager(directory / "open.sqlite", clock=lambda: self.now)
        self.met_cache = MetForecastCache(
            directory / "met.sqlite", clock=lambda: self.now, wait=self.wait
        )
        self.enterContext(
            patch.object(om, "stores", return_value=(self.weather, self.quota))
        )
        self.enterContext(patch.object(met, "met_cache", return_value=self.met_cache))
        self.enterContext(
            patch.object(met, "forecast_cache", return_value=self.met_cache)
        )
        self.enterContext(patch.dict("os.environ", {"MET_NORWAY_USER_AGENT": AGENT}))
        self.enterContext(
            patch.dict(app.config, {"MET_WEATHER_FALLBACK_ENABLED": True})
        )
        self.enterContext(
            patch.object(
                om, "_forecast_end", side_effect=lambda day: DAY + timedelta(days=7)
            )
        )
        self.enterContext(
            patch.object(service, "wall_time", side_effect=lambda: self.now)
        )
        self.enterContext(
            patch.object(
                service, "fetch_moon_day", side_effect=moon.LunarUnavailable("network")
            )
        )
        self.primary = self.enterContext(
            patch.object(om, "_transport", return_value=reply(payload(ORIGIN)))
        )
        self.secondary = self.enterContext(
            patch.object(met, "_transport", return_value=reply(compact()))
        )

    def wait(self, delay):
        self.now += delay

    def bulletin(self, day=DAY):
        response = app.test_client().get(
            f"/api/v1/observation?lat={ORIGIN[0]}&lon={ORIGIN[1]}&date={day}"
        )
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    def test_available_open_meteo_never_calls_secondary_including_cache_hit(self):
        self.assertEqual(self.bulletin()["forecast"]["source"], "open_meteo")
        self.assertEqual(self.bulletin()["forecast"]["source"], "open_meteo")
        self.primary.assert_called_once()
        self.secondary.assert_not_called()

    def test_429_uses_met_and_next_night_uses_same_block_without_new_attempt(self):
        self.primary.return_value = reply(status=429, **{"Retry-After": "600"})
        data = self.bulletin()
        forecast = data["forecast"]
        self.assertEqual(forecast["source"], "met_norway")
        self.assertEqual(forecast["error"]["code"], "quota")
        self.assertIsNone(data["recommendation"])
        self.assertIn(21600, forecast["sample_steps_seconds"])
        self.assertIsNone(forecast["available_hours"])
        self.assertIn(forecast["hours"][0]["time"][-6:], ("+01:00", "+00:00"))
        self.assertIn(
            0.6, [x["amount_mm"] for x in forecast["precipitation_intervals"]]
        )
        self.assertEqual(
            self.bulletin(DAY + timedelta(days=1))["forecast"]["source"], "met_norway"
        )
        self.primary.assert_called_once()
        self.secondary.assert_called_once()

    def test_replay_geneva_capture_with_real_vary(self):
        fixture = (
            Path(__file__).with_name("fixtures") / "met_locationforecast_geneva.json"
        )
        recorded = json.loads(fixture.read_bytes())
        self.now = datetime(2026, 12, 11, 19, 13, 8, tzinfo=timezone.utc).timestamp()
        self.primary.side_effect = requests.Timeout()
        self.secondary.return_value = reply(
            recorded,
            **{
                "Date": "Fri, 11 Dec 2026 19:13:08 GMT",
                "Expires": "Fri, 11 Dec 2026 19:35:05 GMT",
                "Last-Modified": "Fri, 11 Dec 2026 19:04:09 GMT",
                "Vary": "Accept, Accept-Encoding",
                "Age": "539",
            },
        )
        for offset in (0, 1, 2, 5):
            data = self.bulletin(DAY + timedelta(days=offset))
            forecast = data["forecast"]
            self.assertEqual(forecast["source"], "met_norway")
            self.assertFalse(forecast["stale"])
            self.assertIsNone(data["recommendation"])
            self.assertTrue(forecast["hours"])
            self.assertEqual(forecast["attribution"]["license"], met.LICENSE)
            self.assertNotIn("visibility", forecast["hours"][0])
            self.assertEqual(forecast["updated_at"], "2026-12-11T17:19:58+00:00")
        self.secondary.assert_called_once()
        self.assertEqual(self.secondary.call_args.args[2]["Accept"], "application/json")
        later = self.bulletin(DAY + timedelta(days=10))
        self.assertEqual(later["forecast"]["status"], "unavailable")
        self.secondary.assert_called_once()

    def test_network_failure_dual_panne_and_recovery(self):
        self.primary.side_effect = requests.Timeout()
        self.secondary.return_value = reply(status=503)
        data = self.bulletin()
        self.assertEqual(data["forecast"]["status"], "unavailable")
        self.assertEqual(
            data["forecast"]["fallback_error"]["code"], "upstream_unavailable"
        )
        self.assertEqual(data["moon"]["source"], "local")
        self.assertEqual(data["night"]["source"], "local")
        self.primary.side_effect = None
        self.assertEqual(self.bulletin()["forecast"]["source"], "open_meteo")
        self.secondary.assert_called_once()

    def test_suspension_recovers_open_meteo_at_expiry(self):
        self.quota.blocked(reply(status=429, **{"Retry-After": "120"}))
        self.assertEqual(self.bulletin()["forecast"]["source"], "met_norway")
        self.primary.assert_not_called()
        self.now += 120
        self.assertEqual(self.bulletin()["forecast"]["source"], "open_meteo")
        self.secondary.assert_called_once()

    def test_invalid_payload_vs_configuration_and_disabled_fallback(self):
        self.primary.return_value = reply({"bad": True})
        self.assertEqual(self.bulletin()["forecast"]["source"], "met_norway")
        self.secondary.reset_mock()
        self.primary.return_value = reply(status=403)
        self.assertEqual(
            self.bulletin()["forecast"]["error"]["code"], "upstream_rejected"
        )
        with patch.dict(app.config, {"MET_WEATHER_FALLBACK_ENABLED": False}):
            self.primary.side_effect = requests.Timeout()
            self.assertIsNone(self.bulletin()["forecast"]["source"])
        self.secondary.assert_not_called()

    def test_fallback_has_no_synthetic_samples_or_score_when_coverage_missing(self):
        self.primary.side_effect = requests.Timeout()
        data = self.bulletin(DAY + timedelta(days=4))
        self.assertEqual(data["forecast"]["fallback_error"]["code"], "coverage")
        self.assertIsNone(data["recommendation"])

    def test_suspended_search_reuses_fresh_om_cache_only(self):
        self.bulletin()
        self.quota.blocked(reply(status=429, **{"Retry-After": "120"}))
        result = search_best_location(*ORIGIN, DAY, 5)
        self.assertTrue(result["analysis"]["cache_hits"])
        self.assertIsNone(result["best_location"])
        self.primary.assert_called_once()
        self.secondary.assert_not_called()

    def test_fully_cached_open_meteo_search_can_recommend_during_suspension(self):
        from astrolover import best_location

        def full_batch(params):
            points = zip(
                map(float, params["latitude"].split(",")),
                map(float, params["longitude"].split(",")),
            )
            values = [
                payload(point, cloud=99 if point == ORIGIN else 5) for point in points
            ]
            return reply(values[0] if len(values) == 1 else values)

        self.primary.side_effect = full_batch
        origin = search_best_location(*ORIGIN, DAY, 5)
        self.assertEqual(origin["status"], "better_found")
        with best_location._search_cache_lock:
            best_location._search_cache.clear()
        self.quota.blocked(reply(status=429, **{"Retry-After": "120"}))
        self.primary.reset_mock()
        same = search_best_location(*ORIGIN, DAY, 5)
        self.assertEqual(same["status"], "better_found")
        self.assertEqual(same["best_location"], origin["best_location"])
        self.primary.assert_not_called()
        self.secondary.assert_not_called()

    def test_native_utc_times_project_to_fractional_zone_without_creating_hours(self):
        entry = {"data": met._compact(compact()), "stale": False, "fetched": self.now}
        result = service._secondary_night(
            entry, START, START + timedelta(hours=12), ZoneInfo("Asia/Kathmandu")
        )
        self.assertEqual(len(result["hours"]), 3)
        self.assertEqual(result["hours"][0]["time"], "2026-12-11T22:45:00+05:45")
        self.assertEqual(result["hours"][0]["time_utc"], "2026-12-11T17:00:00+00:00")
        self.assertEqual(result["sample_steps_seconds"], [3600, 21600])
