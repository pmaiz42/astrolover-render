from datetime import date, datetime, timedelta, timezone
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from astrolover.providers import open_meteo
from astrolover.providers.open_meteo import Forecast, fetch_hourly_cloud_cover
from astrolover.quota_manager import QuotaManager
from astrolover.service import build_observation, recommend_window
from astrolover.weather_cache import WeatherCache

UTC = timezone.utc


def _forecast_hours(start: datetime, end: datetime):
    hours = []
    instant = start.astimezone(UTC).replace(second=0, microsecond=0)
    if instant < start.astimezone(UTC):
        instant += timedelta(minutes=1)
    while instant < end.astimezone(UTC):
        if instant.astimezone(start.tzinfo).minute == 0:
            hours.append({"time": instant, "cloud_cover": 10.0})
        instant += timedelta(minutes=1)
    return tuple(hours)


def _build(
    night_date: date,
    timezone_name: str,
    sunset: str | None,
    sunrise: str | None,
    *,
    visibility: tuple[bool, bool] | None = None,
):
    local_timezone = ZoneInfo(timezone_name)
    first_sunset = [sunset] if sunset else []
    next_sunrise = [sunrise] if sunrise else []
    visible = visibility or (None, None)

    def weather_provider(_latitude, _longitude):
        if sunset and sunrise:
            start = datetime.fromisoformat(sunset)
            end = datetime.fromisoformat(sunrise)
            hours = _forecast_hours(start, end)
        elif visibility == (False, False):
            start = datetime.combine(night_date, datetime.min.time(), local_timezone)
            end = datetime.combine(
                night_date + timedelta(days=1), datetime.min.time(), local_timezone
            )
            hours = _forecast_hours(start, end)
        else:
            hours = ()
        return Forecast(timezone_name, hours)

    def astronomy_provider(_latitude, _longitude, day, _timezone_name):
        return {
            "sunset": first_sunset if day == night_date else [],
            "sunrise": next_sunrise if day == night_date + timedelta(days=1) else [],
            "solarnoon_visible": visible[0],
            "solarmidnight_visible": visible[1],
        }

    return build_observation(
        0,
        0,
        night_date,
        weather_provider=weather_provider,
        astronomy_provider=astronomy_provider,
    )


class GlobalObservationTests(TestCase):
    def test_moon_angle_below_one_degree_is_a_new_moon(self):
        with patch("astrolover.lunar_observation.local_moon_phase", return_value=(0.5, 0.001)):
            result = _build(date(2026, 12, 11), "Europe/Zurich", None, None)

        self.assertEqual(result["moon"]["phase_value"], 0.5)
        self.assertEqual(result["moon"]["phase_unit"], "degrees")
        self.assertEqual(result["moon"]["phase"], "Nouvelle Lune")
        self.assertEqual(result["moon"]["icon"], "🌑")

    def test_recommendation_stops_at_the_actual_sunrise(self):
        local_timezone = ZoneInfo("Europe/Zurich")
        sunrise = datetime.fromisoformat("2026-12-11T08:08:00+01:00")
        hours = [
            {
                "time": datetime(
                    2026, 12, 11, hour, tzinfo=local_timezone
                ),
                "clear_sky": 90.0,
            }
            for hour in range(2, 9)
        ]
        result = recommend_window(hours, night_end=sunrise)

        self.assertEqual(
            result["end"],
            "2026-12-11T08:08:00+01:00",
        )

    def test_recommendation_rejects_partial_hours_below_the_minimum(self):
        sunrise = datetime.fromisoformat("2026-12-11T06:10:00+00:00")
        hours = [
            {"time": sunrise.replace(hour=hour, minute=0), "clear_sky": 100}
            for hour in (5, 6)
        ]

        self.assertIsNone(recommend_window(hours, minimum_hours=2, night_end=sunrise))

    def test_dst_spring_transition_uses_elapsed_hours_and_location_timezone(self):
        result = _build(
            date(2026, 3, 7),
            "America/New_York",
            "2026-03-07T18:00:00-05:00",
            "2026-03-08T06:30:00-04:00",
        )

        self.assertEqual(result["timezone"], "America/New_York")
        self.assertEqual(result["forecast"]["expected_hours"], 12)
        self.assertTrue(result["forecast"]["status"] == "complete")
        self.assertNotIn(
            "2026-03-08T02:00:00-05:00",
            [hour["time"] for hour in result["forecast"]["hours"]],
        )
        self.assertEqual(result["recommendation"]["duration_hours"], 11.5)

    def test_dst_fall_transition_keeps_both_local_one_am_hours(self):
        result = _build(
            date(2026, 10, 31),
            "America/New_York",
            "2026-10-31T17:00:00-04:00",
            "2026-11-01T06:30:00-05:00",
        )
        one_am = [
            hour["time"]
            for hour in result["forecast"]["hours"]
            if hour["time"].startswith("2026-11-01T01:00:")
        ]

        self.assertEqual(len(one_am), 2)
        self.assertNotEqual(one_am[0][-6:], one_am[1][-6:])
        self.assertEqual(result["recommendation"]["duration_hours"], 14.5)

    def test_half_hour_timezone_uses_open_meteo_utc_hourly_instants(self):
        result = _build(
            date(2026, 12, 10),
            "Asia/Kolkata",
            "2026-12-10T18:00:00+05:30",
            "2026-12-11T06:00:00+05:30",
        )

        self.assertEqual(result["forecast"]["expected_hours"], 12)
        self.assertEqual(result["forecast"]["available_hours"], 12)
        self.assertEqual(result["recommendation"]["duration_hours"], 12)
        self.assertTrue(
            all(
                datetime.fromisoformat(hour["time"]).astimezone(UTC).minute == 30
                for hour in result["forecast"]["hours"]
            )
        )

    def test_polar_day_has_no_fabricated_sunset_or_night_hours(self):
        result = _build(
            date(2026, 6, 21),
            "Antarctica/McMurdo",
            None,
            None,
            visibility=(True, True),
        )

        self.assertEqual(result["night"]["status"], "polar_day")
        self.assertIsNone(result["night"]["sunset"])
        self.assertEqual(result["forecast"]["expected_hours"], 0)
        self.assertIsNone(result["recommendation"])

    def test_polar_night_analyzes_the_full_local_day(self):
        result = _build(
            date(2026, 12, 21),
            "Arctic/Longyearbyen",
            None,
            None,
            visibility=(False, False),
        )

        self.assertEqual(result["night"]["status"], "polar_night")
        self.assertIsNone(result["night"]["sunrise"])
        self.assertEqual(result["forecast"]["expected_hours"], 24)
        self.assertEqual(result["forecast"]["available_hours"], 24)


class OpenMeteoProviderTests(TestCase):
    def test_uses_global_auto_model_and_returns_utc_instants_and_timezone(self):
        timestamp = datetime(2026, 12, 10, 12, tzinfo=UTC).timestamp()
        key = (round(-41.2865, 4), round(174.7762, 4))
        open_meteo._cache.pop(key, None)
        with TemporaryDirectory() as temp:
            path = f"{temp}/weather.sqlite3"
            with patch("astrolover.providers.open_meteo.stores", return_value=(WeatherCache(path), QuotaManager(path))), patch("astrolover.providers.open_meteo._transport") as mock_get:
                mock_get.return_value.status_code = 200
                mock_get.return_value.json.return_value = {
                    "timezone": "Pacific/Auckland",
                    "hourly": {"time": [timestamp], "cloud_cover": [20]},
                }

                forecast = fetch_hourly_cloud_cover(-41.2865, 174.7762)

        params = mock_get.call_args.args[0]
        self.assertEqual(params["models"], "best_match")
        self.assertEqual(params["timezone"], "auto")
        self.assertEqual(params["timeformat"], "unixtime")
        self.assertEqual(forecast.timezone, "Pacific/Auckland")
        self.assertEqual(
            forecast.hours[0]["time"], datetime.fromtimestamp(timestamp, UTC)
        )
