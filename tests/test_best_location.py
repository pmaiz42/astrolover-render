from datetime import date, datetime, time, timedelta, timezone
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from app import app
from astrolover import best_location as best_location_module
from astrolover.best_location import generate_candidates, search_best_location
from astrolover.landmask import is_land
from astrolover.providers import open_meteo
from astrolover.providers.open_meteo import Forecast, fetch_hourly_cloud_cover_many
from astrolover.quota_manager import QuotaManager
from astrolover.weather_cache import WeatherCache

UTC = timezone.utc
NIGHT_DATE = date(2026, 8, 1)
SUNSET = datetime(2026, 8, 1, 18, tzinfo=UTC)
SUNRISE = datetime(2026, 8, 2, 6, tzinfo=UTC)


def _night_forecast(cloud_cover: float | None) -> Forecast:
    hours = []
    instant = SUNSET
    while instant < SUNRISE:
        hours.append({"time": instant, "cloud_cover": cloud_cover})
        instant += timedelta(hours=1)
    return Forecast(
        "UTC",
        tuple(hours),
        sunset=SUNSET,
        sunrise=SUNRISE,
    )


class LandMaskTests(TestCase):
    def test_land_and_major_lake_are_classified_differently(self):
        self.assertTrue(is_land(46.2044, 6.1432))
        self.assertFalse(is_land(46.45, 6.55))
        self.assertFalse(is_land(47.7, -87.5))
        self.assertFalse(is_land(0, 0))


class CandidateGenerationTests(TestCase):
    def test_candidates_are_deterministic_inside_radius_and_bounded(self):
        for radius in range(1, 51):
            with self.subTest(radius=radius):
                points = generate_candidates(46.2044, 6.1432, radius)
                self.assertEqual(points[0].distance_km, 0)
                self.assertTrue(
                    all(point.distance_km <= radius + 1e-6 for point in points)
                )
                self.assertLessEqual(len(points), 61)
                self.assertEqual(
                    points,
                    generate_candidates(46.2044, 6.1432, radius),
                )

    def test_candidate_longitudes_wrap_at_the_date_line(self):
        points = generate_candidates(80, 179.99, 50)

        self.assertTrue(all(-180 <= point.longitude < 180 for point in points))
        self.assertTrue(all(point.distance_km <= 50 + 1e-6 for point in points))


class BestLocationSearchTests(TestCase):
    def setUp(self):
        self.origin = (46.2044, 6.1432)
        self.points = generate_candidates(*self.origin, 5)
        self.land_points = [
            point
            for point in self.points[1:]
            if is_land(point.latitude, point.longitude)
        ]

    def _provider(self, clouds: dict[tuple[float, float], float | None]):
        def provide(locations, selected_date):
            self.assertEqual(selected_date, NIGHT_DATE)
            forecasts = []
            for location in locations:
                cloud = clouds.get(location, 40)
                forecasts.append(_night_forecast(cloud))
            return tuple(forecasts)

        return provide

    def test_selects_better_land_candidate_and_reports_comparable_improvement(self):
        best = self.land_points[0]
        result = search_best_location(
            *self.origin,
            NIGHT_DATE,
            5,
            forecast_provider=self._provider(
                {(best.latitude, best.longitude): 10}
            ),
        )

        self.assertEqual(result["status"], "better_found")
        self.assertEqual(result["best_location"]["latitude"], best.latitude)
        self.assertEqual(result["best_location"]["longitude"], best.longitude)
        self.assertGreater(result["improvement"]["estimated_clear_hours"], 0)
        self.assertEqual(
            result["analysis"]["locations_analyzed"], len(self.land_points) + 1
        )

    def test_equal_or_worse_conditions_keep_the_origin(self):
        result = search_best_location(
            *self.origin,
            NIGHT_DATE,
            5,
            forecast_provider=self._provider({}),
        )

        self.assertEqual(result["status"], "no_better_location")
        self.assertIsNone(result["best_location"])
        self.assertIn("Aucun meilleur emplacement", result["message"])

    def test_unavailable_weather_does_not_select_another_point(self):
        result = search_best_location(
            *self.origin,
            NIGHT_DATE,
            5,
            forecast_provider=self._provider({self.origin: None}),
        )

        self.assertEqual(result["status"], "weather_unavailable")
        self.assertIsNone(result["best_location"])

    def test_search_does_not_select_a_candidate_over_water(self):
        ocean_origin = (0.0, 0.0)
        result = search_best_location(
            *ocean_origin,
            NIGHT_DATE,
            5,
            forecast_provider=lambda locations, _day: tuple(
                _night_forecast(10) for _ in locations
            ),
        )

        self.assertEqual(result["status"], "no_land_candidates")
        self.assertEqual(result["analysis"]["land_candidates"], 0)
        self.assertGreater(result["analysis"]["water_points_skipped"], 0)

    def test_polar_day_is_not_reported_as_missing_weather(self):
        polar = Forecast(
            "Arctic/Longyearbyen",
            tuple(
                {
                    "time": datetime(2026, 6, 21, hour, tzinfo=UTC),
                    "cloud_cover": 20,
                }
                for hour in range(24)
            ),
            is_day=tuple(
                (
                    datetime(2026, 6, 21, hour, tzinfo=UTC),
                    1,
                )
                for hour in range(24)
            ),
        )
        result = search_best_location(
            78.2232, 15.6469,
            date(2026, 6, 21),
            5,
            forecast_provider=lambda locations, _day: tuple(
                polar for _ in locations
            ),
        )

        self.assertEqual(result["status"], "no_better_location")

    def test_polar_night_uses_the_local_day_for_the_search(self):
        night_date = date(2026, 12, 21)
        timezone_name = "Arctic/Longyearbyen"
        local_timezone = ZoneInfo(timezone_name)
        local_start = datetime.combine(night_date, time.min, tzinfo=local_timezone)
        local_end = datetime.combine(
            night_date + timedelta(days=1), time.min, tzinfo=local_timezone
        )
        cursor = local_start.astimezone(UTC).replace(second=0, microsecond=0)
        if cursor < local_start.astimezone(UTC):
            cursor += timedelta(minutes=1)
        hours, daylight = [], []
        while cursor < local_end.astimezone(UTC):
            if cursor.astimezone(local_timezone).minute == 0:
                hours.append({"time": cursor, "cloud_cover": 20})
                daylight.append((cursor, 0))
            cursor += timedelta(minutes=1)
        polar_night = Forecast(
            timezone_name,
            tuple(hours),
            is_day=tuple(daylight),
        )
        result = search_best_location(
            78.2232, 15.6469,
            night_date,
            5,
            forecast_provider=lambda locations, _day: tuple(
                polar_night for _ in locations
            ),
        )

        self.assertEqual(result["status"], "no_better_location")
        self.assertEqual(result["origin"]["recommendation"]["duration_hours"], 24)

    def test_search_supports_a_half_hour_local_timezone(self):
        timezone_name = "Asia/Kolkata"
        local_timezone = ZoneInfo(timezone_name)
        sunset = datetime(2026, 8, 1, 18, tzinfo=local_timezone)
        sunrise = datetime(2026, 8, 2, 6, tzinfo=local_timezone)
        cursor = sunset.astimezone(UTC).replace(second=0, microsecond=0)
        if cursor < sunset.astimezone(UTC):
            cursor += timedelta(minutes=1)
        hours = []
        while cursor < sunrise.astimezone(UTC):
            if cursor.astimezone(local_timezone).minute == 0:
                hours.append({"time": cursor, "cloud_cover": 20})
            cursor += timedelta(minutes=1)
        forecast = Forecast(
            timezone_name,
            tuple(hours),
            sunset=sunset.astimezone(UTC),
            sunrise=sunrise.astimezone(UTC),
        )
        result = search_best_location(
            *self.origin,
            NIGHT_DATE,
            5,
            forecast_provider=lambda locations, _day: tuple(
                forecast for _ in locations
            ),
        )

        self.assertEqual(result["status"], "no_better_location")


class BestLocationCacheTests(TestCase):
    def setUp(self):
        with best_location_module._search_cache_lock:
            best_location_module._search_cache.clear()

    def test_cached_search_results_are_reused_without_sharing_mutable_data(self):
        expected = {"status": "no_better_location", "analysis": {"count": 4}}
        with patch.object(
            best_location_module,
            "_compute_search_best_location",
            return_value=expected,
        ) as compute:
            first = search_best_location(46.2044, 6.1432, NIGHT_DATE, 5)
            first["analysis"]["count"] = 0
            second = search_best_location(46.2044, 6.1432, NIGHT_DATE, 5)

        self.assertEqual(compute.call_count, 1)
        self.assertEqual(second["analysis"]["count"], 4)


class MultiLocationForecastTests(TestCase):
    def test_fetches_multiple_locations_with_auto_timezone_and_caches_results(self):
        day = date(2026, 8, 1)
        coordinates = ((46.2044, 6.1432), (-41.2865, 174.7762))
        hourly_times = [SUNSET.timestamp(), SUNRISE.timestamp()]
        daily_times = [day.isoformat(), (day + timedelta(days=1)).isoformat()]
        payloads = [
            {
                "timezone": name,
                "hourly": {
                    "time": hourly_times,
                    "cloud_cover": [20, 30],
                    "is_day": [0, 0],
                },
                "daily": {
                    "time": daily_times,
                    "sunrise": [SUNSET.timestamp(), SUNRISE.timestamp()],
                    "sunset": [SUNSET.timestamp(), None],
                },
            }
            for name in ("Europe/Zurich", "Pacific/Auckland")
        ]
        with TemporaryDirectory() as temp:
            path = f"{temp}/weather.sqlite3"
            with patch.object(open_meteo, "stores", return_value=(WeatherCache(path), QuotaManager(path))), patch.object(open_meteo, "_transport") as mock_get:
                mock_get.return_value.status_code = 200
                mock_get.return_value.json.return_value = payloads

                first = fetch_hourly_cloud_cover_many(coordinates, day)
                second = fetch_hourly_cloud_cover_many(coordinates, day)
                selected = open_meteo.fetch_hourly_cloud_cover(*coordinates[0], night_date=day)

        self.assertEqual(mock_get.call_count, 1)
        params = mock_get.call_args.args[0]
        self.assertEqual(params["timezone"], "auto")
        self.assertEqual(params["models"], "best_match")
        self.assertEqual(params["start_date"], day.isoformat())
        self.assertEqual(params["end_date"], (day + timedelta(days=1)).isoformat())
        self.assertEqual(len(first), 2)
        self.assertEqual(first[1].timezone, "Pacific/Auckland")
        self.assertEqual(first[0].sunrise, SUNRISE)
        self.assertEqual(second[0].hours[0]["cloud_cover"], 20.0)
        self.assertEqual(selected.hours[0]["cloud_cover"], 20.0)


class BestLocationRouteTests(TestCase):
    def setUp(self):
        self.client = app.test_client()

    @patch("app.search_best_location")
    def test_route_forwards_date_radius_and_coordinates(self, search):
        search.return_value = {"status": "no_better_location"}

        response = self.client.get(
            "/api/v1/best-location"
            "?lat=46.2044&lon=6.1432&date=2026-08-01&radius_km=25"
        )

        self.assertEqual(response.status_code, 200)
        search.assert_called_once_with(
            46.2044,
            6.1432,
            date(2026, 8, 1),
            25,
            clear_sky_threshold=50.0,
            minimum_hours=2,
        )

    @patch("app.search_best_location", return_value={"status": "no_better_location"})
    def test_route_accepts_each_integer_radius(self, search):
        for radius in range(1, 51):
            with self.subTest(radius=radius):
                response = self.client.get(
                    "/api/v1/best-location",
                    query_string={
                        "lat": 46.2044,
                        "lon": 6.1432,
                        "date": "2026-08-01",
                        "radius_km": radius,
                    },
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(search.call_args.args[3], radius)
        self.assertEqual(search.call_count, 50)

    def test_route_rejects_radii_outside_range_and_fractional_values(self):
        for radius in ("0", "51", "22.5"):
            with self.subTest(radius=radius):
                response = self.client.get(
                    "/api/v1/best-location",
                    query_string={
                        "lat": 46.2044,
                        "lon": 6.1432,
                        "date": "2026-08-01",
                        "radius_km": radius,
                    },
                )

                self.assertEqual(response.status_code, 400)
