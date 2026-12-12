from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import formatdate
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

import requests
from requests.structures import CaseInsensitiveDict

from app import app
from astrolover.astronomy import civil_window, local_moon_events, local_solar_night
from astrolover.met_cache import MetCache
from astrolover.providers import met_norway, open_meteo
from astrolover.providers.open_meteo import Forecast
from astrolover.quota_manager import QuotaUnavailable
from astrolover.timezones import resolve_timezone

DAY = date(2026, 12, 11)
POINT = (46.2044, 6.1432)
ZONE = "Europe/Zurich"
UTC = timezone.utc


def response(status=200, headers=None, data=None):
    return Mock(
        status_code=status,
        headers=CaseInsensitiveDict(headers or {}),
        **{
            "json.return_value": data
            if data is not None
            else {
                "properties": {
                    "moonphase": {"value": 20},
                    "moonrise": None,
                    "moonset": None,
                }
            }
        },
    )


def weather():
    return (
        Forecast(
            ZONE,
            (),
            sunset=datetime(2026, 12, 11, 16, tzinfo=UTC),
            sunrise=datetime(2026, 12, 12, 7, tzinfo=UTC),
        ),
    )


class MetNorwayTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "met.sqlite"
        self.now = 1800000000
        self.cache = MetCache(self.path, clock=lambda: self.now, wait=self.advance)
        cache_patch = patch.object(met_norway, "met_cache", return_value=self.cache)
        cache_patch.start()
        self.addCleanup(cache_patch.stop)

    def advance(self, seconds):
        self.now += seconds

    def moon(self, day=DAY, point=POINT, zone=ZONE):
        return met_norway.fetch_moon_day(*point, day, zone)

    def observation(self, day=DAY):
        return app.test_client().get(
            "/api/v1/observation",
            query_string={
                "lat": POINT[0],
                "lon": POINT[1],
                "date": day.isoformat(),
            },
        )

    def test_six_bulletins_use_two_requests_then_one_for_the_next_night(self):
        with (
            patch.object(
                met_norway,
                "_transport",
                side_effect=lambda *args: response(
                    headers={"Cache-Control": "max-age=1800"}
                ),
            ) as transport,
            patch(
                "astrolover.service.fetch_hourly_cloud_cover_many",
                return_value=weather(),
            ),
        ):
            data = [self.observation().get_json() for _ in range(6)]
            self.assertEqual(transport.call_count, 2)
            self.assertEqual(
                [entry["met_status"] for entry in data[0]["moon"]["days"]],
                ["fresh", "fresh"],
            )
            self.assertEqual(
                [entry["met_status"] for entry in data[-1]["moon"]["days"]],
                ["cached", "cached"],
            )
            self.assertEqual(self.observation(DAY + timedelta(days=1)).status_code, 200)
            self.assertEqual(transport.call_count, 3)
            self.assertEqual(self.observation().status_code, 200)
            self.assertEqual(transport.call_count, 3)

    def test_expires_and_conditional_304_reuse_body_without_parsing(self):
        last_modified = formatdate(self.now - 300, usegmt=True)
        first = response(
            headers={
                "Expires": formatdate(self.now + 15, usegmt=True),
                "Date": formatdate(self.now, usegmt=True),
                "Last-Modified": last_modified,
            }
        )
        renewed = response(304, headers={"Cache-Control": "max-age=90"})
        renewed.json.side_effect = AssertionError("Pas de corps pour HTTP 304")
        with patch.object(
            met_norway, "_transport", side_effect=[first, renewed]
        ) as get:
            self.assertEqual(self.moon()["met_status"], "fresh")
            self.advance(14)
            self.assertEqual(self.moon()["met_status"], "cached")
            self.advance(2)
            data = self.moon()
            self.assertEqual(data["moon_phase"], 20)
            self.assertEqual(data["met_status"], "cached")
            self.assertEqual(get.call_args.args[2]["If-Modified-Since"], last_modified)
            self.advance(89)
            self.assertEqual(self.moon()["met_status"], "cached")
            self.assertEqual(get.call_count, 2)
            renewed.json.assert_not_called()

    def test_disk_cache_shared_and_identical_concurrent_calls_mutualized(self):
        started, release = Event(), Event()

        def fetch(*_):
            started.set()
            self.assertTrue(release.wait(3))
            return response(headers={"Cache-Control": "max-age=60"})

        with (
            patch.object(met_norway, "_transport", side_effect=fetch) as get,
            ThreadPoolExecutor(2) as pool,
        ):
            first = pool.submit(self.moon)
            try:
                self.assertTrue(started.wait(3))
                second = pool.submit(self.moon)
            finally:
                release.set()
            self.assertEqual(first.result(3)["met_status"], "fresh")
            self.assertEqual(second.result(3)["met_status"], "cached")
            with patch.object(
                met_norway,
                "met_cache",
                return_value=MetCache(self.path, clock=lambda: self.now),
            ):
                self.assertEqual(self.moon()["met_status"], "cached")
            get.assert_called_once()

    def test_coordinates_and_offset_are_normalized_and_part_of_key(self):
        with patch.object(
            met_norway, "_transport", side_effect=lambda *args: response()
        ) as get:
            self.moon(point=(46.20449, 180))
            self.moon(point=(46.20441, -180))
            self.assertEqual(get.call_count, 1)
            self.assertEqual(get.call_args.args[1]["lat"], "46.2044")
            self.assertEqual(get.call_args.args[1]["lon"], "-180.0000")
            self.moon(point=(46.20449, 180), zone="Asia/Kathmandu")
            self.assertEqual(get.call_count, 2)
            self.assertEqual(get.call_args.args[1]["offset"], "+05:45")
            self.assertIn("User-Agent", get.call_args.args[2])

    def test_429_stops_other_dates_until_retry_after(self):
        with patch.object(
            met_norway,
            "_transport",
            side_effect=[response(429, {"Retry-After": "120"}), response()],
        ) as get:
            with self.assertRaises(met_norway.LunarUnavailable) as error:
                self.moon()
            self.assertEqual(error.exception.retry_at, self.now + 120)
            with self.assertRaises(met_norway.LunarUnavailable):
                self.moon(DAY + timedelta(days=1))
            get.assert_called_once()
            self.advance(120)
            self.assertEqual(self.moon()["met_status"], "fresh")

    def test_invalid_or_transient_failures_cool_down_without_erasing_expired_entry(
        self,
    ):
        for index, failure in enumerate(
            (
                response(403),
                response(500),
                response(502),
                response(503),
                response(504),
                requests.Timeout(),
                response(data={"properties": {"moonphase": "nan"}}),
            )
        ):
            with self.subTest(index=index):
                day = DAY + timedelta(days=index)
                with patch.object(
                    met_norway,
                    "_transport",
                    side_effect=[
                        response(headers={"Cache-Control": "max-age=1"}),
                        failure,
                    ],
                ) as get:
                    self.moon(day)
                    self.advance(2)
                    with self.assertRaises(met_norway.LunarUnavailable) as error:
                        self.moon(day)
                    self.assertTrue(error.exception.expired)
                    with self.assertRaises(met_norway.LunarUnavailable):
                        self.moon(day)
                    self.assertEqual(get.call_count, 2)
                self.advance(301)

    def test_no_cache_revalidates_without_waiting_for_max_age(self):
        modified = formatdate(self.now - 300, usegmt=True)
        initial = response(headers={
            "Cache-Control": "no-cache, max-age=1800",
            "Last-Modified": modified,
        })
        revalidated = response(304)
        with patch.object(met_norway, "_transport", side_effect=[initial, revalidated]) as send:
            self.assertEqual(self.moon()["met_status"], "fresh")
            self.advance(2)
            self.assertEqual(self.moon()["met_status"], "cached")
        self.assertEqual(send.call_args.args[2]["If-Modified-Since"], modified)
        revalidated.json.assert_not_called()

    def test_provider_solar_day_preserves_events_on_the_next_civil_date(self):
        first = response(data={
            "when": {"interval": ["2026-12-11T00:20:00+01:00", "2026-12-12T00:20:00+01:00"]},
            "properties": {
                "moonrise": {"time": "2026-12-12T00:10:00+01:00"},
                "moonset": None,
                "moonphase": {"value": 20},
            },
        })
        second = response(data={
            "when": {"interval": ["2026-12-12T00:20:00+01:00", "2026-12-13T00:20:00+01:00"]},
            "properties": {"moonrise": None, "moonset": None, "moonphase": {"value": 35}},
        })
        with (
            patch.object(met_norway, "_transport", side_effect=[first, second]),
            patch("astrolover.service.fetch_hourly_cloud_cover_many", return_value=weather()),
            patch("astrolover.lunar_observation.local_moon_events") as fallback,
        ):
            moon = self.observation().get_json()["moon"]
        self.assertEqual(moon["moonrise"], ["2026-12-12T00:10:00+01:00"])
        self.assertEqual(moon["moonset"], [])
        fallback.assert_not_called()

    def test_cache_storage_respects_no_store(self):
        with patch.object(
            met_norway,
            "_transport",
            return_value=response(headers={"Cache-Control": "no-store"}),
        ):
            self.moon()
        from contextlib import closing
        with closing(self.cache.connect()) as db, db:
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM moon_cache").fetchone()[0], 0
            )

    def test_one_failed_day_preserves_met_event_and_uses_local_for_gap(self):
        first = response(
            data={
                "properties": {
                    "moonphase": {"value": 20},
                    "moonrise": {"time": "2026-12-11T20:00:00+01:00"},
                    "moonset": None,
                },
            }
        )
        with (
            patch.object(met_norway, "_transport", side_effect=[first, response(502)]),
            patch(
                "astrolover.service.fetch_hourly_cloud_cover_many",
                return_value=weather(),
            ),
            patch(
                "astrolover.lunar_observation.local_moon_events",
                return_value={
                    "moonrise": [],
                    "moonset": [datetime(2026, 12, 12, 3, tzinfo=UTC)],
                },
            ),
        ):
            body = self.observation().get_json()
        self.assertEqual(body["moon"]["source"], "mixed")
        self.assertEqual(body["moon"]["phase_source"], "met_norway")
        self.assertEqual(body["moon"]["moonrise"], ["2026-12-11T20:00:00+01:00"])
        self.assertEqual(body["moon"]["moonset"], ["2026-12-12T04:00:00+01:00"])
        self.assertEqual(body["moon"]["days"][1]["met_status"], "unavailable")

    def test_open_meteo_panne_preserves_sun_and_moon_and_exposes_quota(self):
        with (
            patch(
                "astrolover.service.fetch_hourly_cloud_cover_many",
                side_effect=QuotaUnavailable(120),
            ),
            patch(
                "astrolover.service.stores",
                return_value=(Mock(known_timezone=lambda _: ZONE), None),
            ),
            patch.object(
                met_norway, "_transport", side_effect=lambda *args: response()
            ),
        ):
            r = self.observation()
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["timezone_source"], "known")
        self.assertEqual(data["night"]["source"], "local")
        self.assertIsNotNone(data["night"]["sunset"])
        self.assertEqual(data["moon"]["phase_source"], "met_norway")
        self.assertEqual(
            data["forecast"]["error"], {"code": "quota", "retry_after_seconds": 120}
        )
        self.assertEqual(data["forecast"]["hours"], [])
        self.assertIsNone(data["recommendation"])

    def test_met_and_simultaneous_failures_preserve_available_observation(self):
        scenarios = ((weather(), None), (None, requests.Timeout()))
        for value, error in scenarios:
            with (
                self.subTest(error=error),
                patch(
                    "astrolover.service.fetch_hourly_cloud_cover_many",
                    return_value=value,
                    side_effect=error,
                ),
                patch(
                    "astrolover.service.stores",
                    return_value=(Mock(known_timezone=lambda _: None), None),
                ),
                patch.object(
                    met_norway, "_transport", side_effect=requests.Timeout()
                ),
            ):
                r = self.observation()
            self.assertEqual(r.status_code, 200)
            data = r.get_json()
            self.assertEqual(data["moon"]["phase_source"], "local")
            self.assertEqual(
                data["night"]["source"], "local" if error else "open_meteo"
            )
            self.assertEqual(
                data["forecast"]["status"], "unavailable" if error else "partial"
            )


class OfflineAstronomyTests(TestCase):
    def test_independent_timezone_precedence_fractional_dateline_and_unknown(self):
        self.assertEqual(
            resolve_timezone(0, 0, "Pacific/Kiritimati")[0].key, "Pacific/Kiritimati"
        )
        self.assertEqual(
            resolve_timezone(27.72, 85.32, "bad-zone")[0].key, "Asia/Kathmandu"
        )
        self.assertEqual(resolve_timezone(1.87, -157.4)[0].key, "Pacific/Kiritimati")
        self.assertEqual(resolve_timezone(0, 0)[1], "utc_fallback")

    def test_civil_windows_preserve_dst_and_order_of_events_after_midnight(self):
        zone = ZoneInfo(ZONE)
        for day, hours in ((date(2026, 3, 29), 23), (date(2026, 10, 25), 25)):
            start, end = civil_window(day, zone)
            self.assertEqual((end - start).total_seconds() / 3600, hours)
            status, sunset, sunrise = local_solar_night(*POINT, day, zone)
            self.assertEqual(status, "normal")
            self.assertGreater(sunrise, sunset)
            self.assertEqual(sunrise.date(), day + timedelta(days=1))
            for events in local_moon_events(*POINT, start, end).values():
                self.assertTrue(all(start <= event < end for event in events))

    def test_polar_status_and_absent_crossings(self):
        zone = ZoneInfo("Europe/Oslo")
        site = (69.65, 18.96)
        summer = local_solar_night(*site, date(2026, 6, 21), zone)
        self.assertEqual(summer, ("polar_day", None, None))
        winter = local_solar_night(*site, date(2026, 12, 21), zone)
        self.assertEqual(winter[0], "polar_night")
        self.assertEqual(
            local_moon_events(*site, *winter[1:]), {"moonrise": (), "moonset": ()}
        )
