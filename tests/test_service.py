import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo

from astrolover.service import build_observation, recommend_window

LOCAL = ZoneInfo("Europe/Zurich")


class AstroLoverServiceTests(unittest.TestCase):
    def test_recommendation_requires_consecutive_qualifying_hours(self):
        hours = [
            {"time": datetime(2026, 12, 8, 22, tzinfo=LOCAL), "clear_sky": 80},
            {"time": datetime(2026, 12, 8, 23, tzinfo=LOCAL), "clear_sky": 70},
            {"time": datetime(2026, 12, 9, 1, tzinfo=LOCAL), "clear_sky": 100},
        ]
        result = recommend_window(hours, clear_sky_threshold=50, minimum_hours=2)
        self.assertEqual(result["duration_hours"], 2)
        self.assertEqual(result["mean_clear_sky"], 75)

    def test_build_observation_joins_night_weather_and_moon_events(self):
        def astronomy(_lat, _lon, day):
            if day == date(2026, 12, 8):
                return {
                    "sunset": ["2026-12-08T16:30:00+01:00"],
                    "sunrise": [],
                    "moonrise": ["2026-12-08T20:00:00+01:00"],
                    "moonset": [],
                    "moon_phase": 180,
                }
            return {
                "sunset": [],
                "sunrise": ["2026-12-09T08:00:00+01:00"],
                "moonrise": [],
                "moonset": ["2026-12-09T02:00:00+01:00"],
                "moon_phase": 181,
            }

        forecast = [
            {"time": datetime(2026, 12, 8, 17, tzinfo=LOCAL), "cloud_cover": 20},
            {"time": datetime(2026, 12, 8, 18, tzinfo=LOCAL), "cloud_cover": 40},
            {"time": datetime(2026, 12, 8, 19, tzinfo=LOCAL), "cloud_cover": None},
            {"time": datetime(2026, 12, 9, 9, tzinfo=LOCAL), "cloud_cover": 0},
        ]
        result = build_observation(
            46.2,
            6.1,
            date(2026, 12, 8),
            weather_provider=lambda _lat, _lon: forecast,
            astronomy_provider=astronomy,
        )
        self.assertEqual(result["forecast"]["expected_hours"], 15)
        self.assertEqual(result["forecast"]["available_hours"], 2)
        self.assertEqual(result["forecast"]["hours"][0]["clear_sky"], 80)
        self.assertEqual(result["moon"]["moonset"], ["2026-12-09T02:00:00+01:00"])
        self.assertEqual(result["recommendation"]["duration_hours"], 2)

    def test_missing_forecast_hour_is_reported_as_partial_coverage(self):
        def astronomy(_lat, _lon, day):
            return {
                "sunset": ["2026-12-08T16:30:00+01:00"] if day.day == 8 else [],
                "sunrise": ["2026-12-09T08:00:00+01:00"] if day.day == 9 else [],
                "moonrise": [],
                "moonset": [],
                "moon_phase": None,
            }

        result = build_observation(
            46.2,
            6.1,
            date(2026, 12, 8),
            weather_provider=lambda _lat, _lon: [
                {"time": datetime(2026, 12, 8, hour, tzinfo=LOCAL), "cloud_cover": 10}
                for hour in range(17, 24)
                if hour != 18
            ]
            + [
                {"time": datetime(2026, 12, 9, hour, tzinfo=LOCAL), "cloud_cover": 10}
                for hour in range(8)
            ],
            astronomy_provider=astronomy,
        )
        self.assertEqual(result["forecast"]["expected_hours"], 15)
        self.assertEqual(result["forecast"]["available_hours"], 14)
        self.assertEqual(result["forecast"]["status"], "partial")


if __name__ == "__main__":
    unittest.main()
