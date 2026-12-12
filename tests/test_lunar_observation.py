from datetime import date, datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

import requests

from app import app
from astrolover.astronomy import civil_window, local_moon_events, local_solar_night
from astrolover.lunar_observation import lunar_observation
from astrolover.providers.open_meteo import Forecast
from astrolover.quota_manager import QuotaUnavailable
from astrolover.timezones import resolve_timezone

DAY = date(2026, 12, 11)
POINT = (46.2044, 6.1432)
ZONE = "Europe/Zurich"
UTC = timezone.utc


def weather(day=DAY):
    return (
        Forecast(
            ZONE,
            (),
            sunset=datetime.combine(day, datetime.min.time(), UTC) + timedelta(hours=16),
            sunrise=datetime.combine(day, datetime.min.time(), UTC) + timedelta(hours=31),
        ),
    )


class LunarObservationTests(TestCase):
    def observation(self, day=DAY):
        return app.test_client().get(
            "/api/v1/observation",
            query_string={
                "lat": POINT[0],
                "lon": POINT[1],
                "date": day.isoformat(),
            },
        )

    def test_geneva_civil_times_outside_the_observation_night_are_returned(self):
        day = date(2026, 12, 12)
        with patch("astrolover.service.fetch_hourly_cloud_cover_many", return_value=weather(day)):
            body = self.observation(day).get_json()
        self.assertEqual(body["night"]["analysis_start"], "2026-12-12T16:00:00+00:00")
        moon = body["moon"]
        self.assertEqual(moon["source"], "local")
        self.assertEqual(moon["status"], "available")
        self.assertEqual(moon["window"], {
            "start": "2026-12-12T00:00:00+01:00", "end": "2026-12-13T00:00:00+01:00",
        })
        self.assertTrue(moon["moonrise"][0].startswith("2026-12-12T10:53:"))
        self.assertTrue(moon["moonset"][0].startswith("2026-12-12T19:47:"))
        self.assertTrue(0 <= moon["illuminated_fraction"] <= 1)

    def test_weekly_phases_only_calculate_seven_civil_noons_and_match_the_bulletin(self):
        client = app.test_client()
        with patch("astrolover.lunar_observation.local_moon_events") as horizons:
            response = client.get("/api/v1/lunar-phases", query_string={
                "from": "2026-12-07", "timezone": ZONE,
            })
        horizons.assert_not_called()
        self.assertEqual(response.status_code, 200)
        phases = response.get_json()["phases"]
        self.assertEqual(list(phases), [f"2026-12-{day:02d}" for day in range(7, 14)])
        with patch("astrolover.service.fetch_hourly_cloud_cover_many", return_value=weather()):
            moon = self.observation().get_json()["moon"]
        self.assertEqual(phases[DAY.isoformat()], {
            "phase_value": moon["phase_value"], "illuminated_fraction": moon["illuminated_fraction"],
        })

    def test_weekly_phases_validate_start_date_and_timezone(self):
        client = app.test_client()
        for day, zone in (("9998-12-31", ZONE), ("2026-12-7", ZONE), ("2026-12-07", "bad-zone")):
            with self.subTest(day=day, zone=zone):
                response = client.get("/api/v1/lunar-phases", query_string={"from": day, "timezone": zone})
                self.assertEqual(response.status_code, 400)

    def test_civil_no_rise_and_a_failed_rise_are_distinct(self):
        zone = ZoneInfo(ZONE)
        day = date(2026, 12, 1)
        result = lunar_observation(*POINT, day, zone)
        self.assertEqual(result["moonrise"], [])
        self.assertEqual(result["moonrise_status"], "no_event")
        self.assertEqual(result["moonset_status"], "available")
        with patch("astrolover.astronomy._crossings", side_effect=[ArithmeticError(), ()]):
            result = lunar_observation(*POINT, day, zone)
        self.assertEqual(result["moonrise_status"], "unavailable")
        self.assertEqual(result["moonset_status"], "no_event")
        self.assertEqual(result["status"], "partial")

    def test_civil_events_are_available_during_polar_day(self):
        result = lunar_observation(69.65, 18.96, date(2026, 6, 21), ZoneInfo("Europe/Oslo"))
        self.assertEqual(result["moonrise_status"], "available")
        self.assertEqual(result["moonset_status"], "available")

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
        ):
            r = self.observation()
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data["timezone_source"], "known")
        self.assertEqual(data["night"]["source"], "local")
        self.assertIsNotNone(data["night"]["sunset"])
        self.assertEqual(data["moon"]["phase_source"], "local")
        self.assertEqual(
            data["forecast"]["error"], {"code": "quota", "retry_after_seconds": 120}
        )
        self.assertEqual(data["forecast"]["hours"], [])
        self.assertIsNone(data["recommendation"])

    def test_lunar_calculations_with_or_without_weather(self):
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
