import json
import os
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from unittest.mock import Mock, patch

import astronomy
import requests

from app import app
from astrolover import best_location
from astrolover.astronomy import sky_geometry
from astrolover.optimization import upper_confidence
from astrolover.providers import open_meteo
from astrolover.quota_manager import QuotaManager, QuotaUnavailable
from astrolover.sampling import budgets, project
from astrolover.scoring import astronomical_quality, best_quality_window
from astrolover.service import build_observation
from astrolover.weather_cache import WeatherCache

UTC = timezone.utc
DAY = date(2026, 12, 11)
STAMP = datetime(2026, 12, 11, 12, tzinfo=UTC).timestamp()
A = (46.2, 6.1)
B = (46.21, 6.11)
C = (46.22, 6.12)


def payload(point=A, *, days=8, cloud=20):
    start = datetime.combine(DAY, datetime.min.time(), UTC)
    calendar = [start + timedelta(days=i) for i in range(days)]
    times = [(start + timedelta(hours=i)).timestamp() for i in range(days * 24)]
    return {
        "latitude": point[0],
        "longitude": point[1],
        "elevation": 420,
        "timezone": "UTC",
        "hourly_units": dict(open_meteo.HOURLY_UNITS),
        "hourly": {
            "time": times,
            "cloud_cover": [cloud] * len(times),
            "is_day": [0] * len(times),
            "visibility": [16000] * len(times),
            "precipitation": [0] * len(times),
            "cloud_cover_low": [15] * len(times),
            "cloud_cover_mid": [8] * len(times),
            "cloud_cover_high": [1] * len(times),
            "relative_humidity_2m": [80] * len(times),
        },
        "daily": {
            "time": [day.timestamp() for day in calendar],
            "sunrise": [(day + timedelta(hours=7)).timestamp() for day in calendar],
            "sunset": [(day + timedelta(hours=16)).timestamp() for day in calendar],
        },
    }


def response(data, status=200, headers=None):
    result = Mock(status_code=status, headers=headers or {})
    result.json.return_value = data
    return result


class WeatherTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = f"{directory.name}/weather.sqlite3"
        self.now = STAMP
        self.cache = WeatherCache(self.path, clock=lambda: self.now)
        self.quota = QuotaManager(self.path, clock=lambda: self.now)
        self.addCleanup(patch.stopall)
        patch.object(
            open_meteo, "stores", return_value=(self.cache, self.quota)
        ).start()
        patch("app.stores", return_value=(self.cache, self.quota)).start()
        patch.object(
            open_meteo, "_forecast_end", side_effect=lambda day: day + timedelta(days=7)
        ).start()
        with best_location._search_cache_lock:
            best_location._search_cache.clear()

    def relay_environment(self, **overrides):
        settings = {
            "OPEN_METEO_RELAY_ENABLED": "1",
            "OPEN_METEO_RELAY_URL": open_meteo.RELAY_URL,
            "OPEN_METEO_RELAY_SECRET": "synthetic-relay-token-45d12b",
            **overrides,
        }
        return patch.dict(os.environ, settings)

    def relay_response(self, data, status=200, headers=None):
        result = requests.Response()
        result.status_code = status
        result.url = open_meteo.RELAY_URL
        result.request = requests.Request(
            "GET", result.url,
            headers={"Authorization": "Bearer " + os.environ["OPEN_METEO_RELAY_SECRET"]},
        ).prepare()
        result._content = json.dumps(data).encode()
        result.headers.update(headers or {})
        return result

    def test_direct_transport_when_relay_is_unset_or_disabled(self):
        params = {"latitude": "46.2000", "longitude": "6.1000"}
        with patch.dict(os.environ, {}, clear=True), patch.object(requests.Session, "get") as get:
            open_meteo._transport(params)
            get.assert_called_once_with(open_meteo.API_URL, params=params, timeout=(5, 20), allow_redirects=False)
            get.reset_mock()
            with self.relay_environment(OPEN_METEO_RELAY_ENABLED="0"):
                open_meteo._transport(params)
            get.assert_called_once_with(open_meteo.API_URL, params=params, timeout=(5, 20), allow_redirects=False)

    def test_relay_transmits_exact_batch_and_reuses_cache(self):
        with self.relay_environment(), patch.object(requests.Session, "get") as get:
            reply = self.relay_response([payload(A), payload(B)], headers={"X-RateLimit-Cost": "2.5"})
            get.return_value = reply
            forecasts = open_meteo.fetch_hourly_cloud_cover_many([A, B, A], DAY)
            self.assertEqual([f.latitude for f in forecasts], [A[0], B[0], A[0]])
            self.assertEqual(open_meteo.fetch_hourly_cloud_cover_many([B, A], DAY), (forecasts[1], forecasts[0]))
            get.assert_called_once_with(
                "https://astrolover-weather-relay.pablo-mzcll.workers.dev/v1/forecast",
                params={
                    "latitude": "46.2000,46.2100", "longitude": "6.1000,6.1100",
                    "models": "best_match", "hourly": ",".join(open_meteo.HOURLY_UNITS),
                    "daily": "sunrise,sunset", "start_date": "2026-12-11", "end_date": "2026-12-18",
                    "timezone": "auto", "timeformat": "unixtime",
                },
                headers={"Authorization": "Bearer synthetic-relay-token-45d12b"},
                timeout=(5, 20), allow_redirects=False,
            )
            self.assertNotIn("Authorization", reply.request.headers)
        self.assertEqual(self.quota.snapshot(), {"http_requests": 1, "locations": 2, "quota_units": 2.5})

    def test_invalid_relay_configuration_fails_closed_without_charging(self):
        for overrides in (
            {"OPEN_METEO_RELAY_ENABLED": "typo"},
            {"OPEN_METEO_RELAY_SECRET": ""},
            {"OPEN_METEO_RELAY_SECRET": "bad secret\r\n"},
            {"OPEN_METEO_RELAY_URL": ""},
            {"OPEN_METEO_RELAY_URL": open_meteo.RELAY_URL.replace("https:", "http:")},
            {"OPEN_METEO_RELAY_URL": open_meteo.RELAY_URL + "?other=1"},
            {"OPEN_METEO_RELAY_URL": open_meteo.RELAY_URL.replace("workers.dev", "workers.dev.example.org")},
            {"OPEN_METEO_RELAY_URL": open_meteo.RELAY_URL.replace("/v1/forecast", "/health")},
        ):
            with self.subTest(overrides=overrides), self.relay_environment(**overrides), patch.object(requests.Session, "get") as get:
                with self.assertRaises(open_meteo.RelayConfigurationError) as error:
                    open_meteo._request({}, 1)
                self.assertNotIn(os.environ["OPEN_METEO_RELAY_SECRET"] or "synthetic-relay-token-45d12b", str(error.exception))
                get.assert_not_called()
        self.assertEqual(self.quota.snapshot()["http_requests"], 0)

    def test_relay_http_errors_preserve_status_without_retry_or_direct_fallback(self):
        with self.relay_environment(), patch.object(requests.Session, "get") as get:
            for status in (400, 401, 403, 502, 503, 504):
                with self.subTest(status=status):
                    get.reset_mock()
                    get.return_value = self.relay_response({"reason": "Erreur simulée"}, status)
                    with self.assertRaises(requests.HTTPError) as error:
                        open_meteo._request({}, 1)
                    self.assertEqual(error.exception.response.status_code, status)
                    self.assertEqual(error.exception.response.json(), {"reason": "Erreur simulée"})
                    self.assertNotIn("Authorization", error.exception.response.request.headers)
                    get.assert_called_once()
                    self.assertEqual(get.call_args.args[0], open_meteo.RELAY_URL)

    def test_relay_429_preserves_cost_and_persistent_suspension(self):
        with self.relay_environment(), patch.object(requests.Session, "get") as get:
            get.return_value = self.relay_response(
                {"retry_after_seconds": 30}, 429,
                {"Retry-After": "60", "X-RateLimit-Cost": "0.25"},
            )
            with self.assertRaises(QuotaUnavailable) as error:
                open_meteo._request({}, 1)
            self.assertEqual(error.exception.retry_after, 60)
            reopened = QuotaManager(self.path, clock=lambda: self.now)
            with patch.object(open_meteo, "stores", return_value=(self.cache, reopened)):
                with self.assertRaises(QuotaUnavailable) as blocked:
                    open_meteo._request({}, 1)
                self.assertEqual(blocked.exception.retry_after, 60)
            get.assert_called_once()
        self.assertEqual(self.quota.snapshot()["quota_units"], 0.25)

    def test_relay_cancellation_releases_reservation_before_send(self):
        with self.relay_environment(), patch.object(requests.Session, "get") as get:
            needed = Mock(side_effect=[True, False])
            with self.assertRaises(open_meteo.BatchCancelled):
                open_meteo._request({}, 1, search=True, needed=needed)
            get.assert_not_called()
        self.assertEqual(self.quota.snapshot()["http_requests"], 0)

    def test_relay_transport_errors_and_reflections_do_not_expose_token(self):
        with self.relay_environment(), patch.object(requests.Session, "get") as get:
            secret = os.environ["OPEN_METEO_RELAY_SECRET"]
            for failure in (requests.Timeout, requests.ConnectionError, requests.exceptions.SSLError):
                with self.subTest(failure=failure):
                    get.reset_mock()
                    get.side_effect = failure(secret)
                    with self.assertRaises(failure) as caught:
                        open_meteo._request({}, 1)
                    self.assertNotIn(secret, "".join(traceback.format_exception(caught.exception)))
                    self.assertIsNone(caught.exception.__context__)
                    self.assertIsNone(caught.exception.request)
                    get.assert_called_once()
                    self.assertEqual(get.call_args.args[0], open_meteo.RELAY_URL)
            get.reset_mock(side_effect=True)
            get.return_value = self.relay_response({"reason": secret}, 403)
            with self.assertRaises(requests.RequestException) as reflected:
                open_meteo._request({}, 1)
            self.assertNotIn(secret, str(reflected.exception))
            self.assertIsNone(reflected.exception.response)
            get.assert_called_once()

    def test_relay_secret_does_not_reach_bulletin_or_application_logs(self):
        with self.relay_environment(), patch.dict(app.config, {"MET_WEATHER_FALLBACK_ENABLED": False}):
            secret = os.environ["OPEN_METEO_RELAY_SECRET"]
            with patch.object(requests.Session, "get", side_effect=requests.Timeout(secret)) as get:
                with self.assertLogs(open_meteo.__name__, level="INFO") as logs:
                    result = app.test_client().get(
                        "/api/v1/observation",
                        query_string={"lat": A[0], "lon": A[1], "date": DAY.isoformat()},
                    )
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json["forecast"]["error"]["code"], "network")
            self.assertNotIn(secret, result.get_data(as_text=True))
            self.assertNotIn(secret, "\n".join(logs.output))
            get.assert_called_once()

    def test_quota_reserves_normal_budget_and_records_attempts_atomically(self):
        self.quota.limits = ((60, 10),)
        other = QuotaManager(self.path, clock=lambda: self.now)
        other.limits = self.quota.limits
        with ThreadPoolExecutor(2) as executor:
            accepted = list(
                executor.map(
                    lambda manager: manager.authorize(
                        5, search=True, allow_partial=True
                    ),
                    (self.quota, other),
                )
            )
        self.assertEqual(sorted(accepted), [3, 5])
        with self.assertRaises(QuotaUnavailable):
            self.quota.authorize(1, search=True)
        other.authorize(2)
        self.assertEqual(
            self.quota.snapshot(),
            {"http_requests": 3, "locations": 10, "quota_units": 10},
        )
        self.now += 60
        self.assertEqual(self.quota.authorize(8, search=True), 8)

    def test_reported_cost_replaces_the_estimate_in_local_windows(self):
        self.quota.limits = ((3600, 4), (86400, 6))
        reservation = self.quota.reserve(2)
        self.assertEqual(self.quota.snapshot()["quota_units"], 2)
        self.assertEqual(
            self.quota.reconcile(reservation, {"X-RateLimit-Cost": "3.5"}), 3.5
        )
        self.assertEqual(
            self.quota.snapshot(),
            {"http_requests": 1, "locations": 2, "quota_units": 3.5},
        )
        with self.assertRaises(QuotaUnavailable):
            self.quota.authorize(1)
        self.now += 3601
        self.assertEqual(self.quota.authorize(2), 2)
        with self.assertRaises(QuotaUnavailable):
            self.quota.authorize(1)

    def test_upstream_window_shared_and_stale_snapshot_cannot_restore_budget(self):
        one = self.quota.reserve(1)
        two = self.quota.reserve(1)
        reset = self.now + 45
        headers = {
            "X-RateLimit-Cost": "1",
            "X-RateLimit-Limit": "10",
            "X-RateLimit-Remaining": "3",
            "X-RateLimit-Reset": str(int(reset * 1000)),
            "X-RateLimit-Window": "60",
        }
        self.quota.reconcile(two, headers)
        self.quota.reconcile(one, {**headers, "X-RateLimit-Remaining": "7"})
        other = QuotaManager(self.path, clock=lambda: self.now)
        self.assertEqual(other.authorize(3, allow_partial=True), 2)
        with self.assertRaises(QuotaUnavailable) as blocked:
            self.quota.authorize(1)
        self.assertEqual(blocked.exception.retry_after, 45)
        self.now = reset
        self.assertEqual(self.quota.authorize(3), 3)

    def test_invalid_and_missing_headers_keep_estimates_and_do_not_block(self):
        for headers in (
            {},
            {
                "X-RateLimit-Cost": "NaN",
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": "180",
                "X-RateLimit-Window": "malformed",
            },
            {
                "X-RateLimit-Cost": "-1",
                "X-RateLimit-Limit": "1",
                "X-RateLimit-Remaining": "2",
                "X-RateLimit-Reset": str(self.now + 20),
                "X-RateLimit-Window": "minute",
            },
        ):
            reservation = self.quota.reserve(2)
            self.assertEqual(self.quota.reconcile(reservation, headers), 2)
        self.assertEqual(self.quota.snapshot()["quota_units"], 6)

    def test_transport_uses_reported_cost_and_anticipates_exhaustion(self):
        limited = {
            "X-RateLimit-Cost": "1.25",
            "X-RateLimit-Limit": "10",
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(self.now + 40),
            "X-RateLimit-Window": "60s",
        }
        stats = dict.fromkeys(
            ("http_requests", "new_locations", "quota_units", "network_seconds"), 0
        )
        with patch.object(
            open_meteo, "_transport", return_value=response(payload(), headers=limited)
        ) as get:
            open_meteo._request({}, 1, stats=stats)
            with self.assertRaises(QuotaUnavailable) as blocked:
                open_meteo._request({}, 1, stats=stats)
            self.assertEqual(blocked.exception.retry_after, 40)
            get.assert_called_once()
        self.assertEqual(stats["quota_units"], 1.25)
        self.assertEqual(
            self.quota.snapshot(),
            {"http_requests": 1, "locations": 1, "quota_units": 1.25},
        )

    def test_429_can_use_reset_and_a_zero_reported_charge(self):
        limited = response(
            {"reason": "Daily API request limit reached"},
            status=429,
            headers={
                "X-RateLimit-Cost": "0",
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(self.now + 37),
                "X-RateLimit-Window": "minute",
            },
        )
        with patch.object(open_meteo, "_transport", return_value=limited) as get:
            with self.assertRaises(QuotaUnavailable) as blocked:
                open_meteo._request({}, 1)
            self.assertEqual(blocked.exception.retry_after, 37)
            get.assert_called_once()
        self.assertEqual(
            self.quota.snapshot(),
            {"http_requests": 1, "locations": 1, "quota_units": 0},
        )

    def test_upstream_reserves_twenty_percent_and_learns_cost(self):
        reservation = self.quota.reserve(2)
        self.quota.reconcile(
            reservation,
            {
                "X-RateLimit-Cost": "3",
                "X-RateLimit-Limit": "10",
                "X-RateLimit-Remaining": "5",
                "X-RateLimit-Reset": str(self.now + 30),
                "X-RateLimit-Window": "minute",
            },
        )
        search = self.quota.reserve(5, search=True, allow_partial=True)
        self.assertEqual((search.locations, search.units), (2, 3))
        self.quota.reconcile(search, {"X-RateLimit-Cost": "3"})
        with self.assertRaises(QuotaUnavailable):
            self.quota.reserve(1, search=True)
        self.assertEqual(self.quota.authorize(1), 1)

    def test_result_cache_revalidates_night_after_midnight(self):
        night = DAY + timedelta(days=1)
        self.now = STAMP + 11 * 3600
        coordinates = A

        def transport(params):
            points = zip(
                map(float, params["latitude"].split(",")),
                map(float, params["longitude"].split(",")),
            )
            forecasts = [payload(point) for point in points]
            return response(forecasts if len(forecasts) > 1 else forecasts[0])

        with (
            patch.object(best_location, "time", side_effect=lambda: self.now),
            patch.object(open_meteo, "_transport", side_effect=transport) as get,
        ):
            args = (*coordinates, night, 1)
            first = best_location.search_best_location(*args)
            self.assertFalse(first["partial"])
            count = get.call_count
            self.now += 30 * 60
            self.assertTrue(
                best_location.search_best_location(*args)["analysis"][
                    "search_cache_hit"
                ]
            )
            self.assertEqual(get.call_count, count)
            self.now += 45 * 60
            after = best_location.search_best_location(*args)
            self.assertFalse(after["analysis"].get("search_cache_hit", False))
            self.assertGreater(get.call_count, count)

    def test_result_cache_revalidates_at_sunset_and_on_ttl_change(self):
        self.now = STAMP + 3 * 3600 + 25 * 60

        def transport(params):
            points = zip(
                map(float, params["latitude"].split(",")),
                map(float, params["longitude"].split(",")),
            )
            data = [payload(point) for point in points]
            return response(data if len(data) > 1 else data[0])

        with (
            patch.object(best_location, "time", side_effect=lambda: self.now),
            patch.object(open_meteo, "_transport", side_effect=transport) as get,
        ):
            args = (*A, DAY, 1)
            self.assertFalse(best_location.search_best_location(*args)["partial"])
            before = get.call_count
            self.now += 36 * 60
            self.assertFalse(
                best_location.search_best_location(*args)["analysis"].get(
                    "search_cache_hit"
                )
            )
            self.assertGreater(get.call_count, before)
            before = get.call_count
            self.cache.ttls = (60, 3600, 7200, 10800)
            self.now += 61
            self.assertFalse(
                best_location.search_best_location(*args)["analysis"].get(
                    "search_cache_hit"
                )
            )
            self.assertGreater(get.call_count, before)

    def test_invalid_member_does_not_discard_valid_member_or_future_days(self):
        items = [payload(A), None, payload(C, days=2)]
        with patch.object(
            open_meteo, "_transport", return_value=response(items)
        ) as get:
            with self.assertRaises(open_meteo.PartialBatch) as partial:
                open_meteo.fetch_hourly_cloud_cover_many([A, B, C], DAY, search=True)
            self.assertEqual(set(partial.exception.forecasts), {A, C})
            (later,) = open_meteo.fetch_hourly_cloud_cover_many(
                [A], DAY + timedelta(days=1)
            )
            self.assertFalse(later.stale)
            self.assertIsNone(self.cache.get(C, DAY + timedelta(days=1)))
            get.assert_called_once()

    def test_queued_cancelled_search_never_sends_and_normal_request_has_priority(self):
        cancelled, occupying, release = Event(), Event(), Event()
        transports = []

        def network(params):
            label = params["label"]
            transports.append(label)
            if label == "first":
                occupying.set()
                self.assertTrue(release.wait(5))
            return response({})

        with (
            patch.object(open_meteo, "MAX_CONCURRENCY", 2),
            patch.object(open_meteo, "_transport", side_effect=network),
        ):
            with ThreadPoolExecutor(4) as pool:
                first = pool.submit(
                    open_meteo._request, {"label": "first"}, 1, search=True
                )
                self.assertTrue(occupying.wait(5))
                queued = pool.submit(
                    open_meteo._request,
                    {"label": "cancelled"},
                    1,
                    search=True,
                    needed=lambda: not cancelled.is_set(),
                )
                normal = pool.submit(open_meteo._request, {"label": "normal"}, 1)
                normal.result(5)
                cancelled.set()
                release.set()
                first.result(5)
                with self.assertRaises(open_meteo.BatchCancelled):
                    queued.result(5)
        self.assertEqual(transports, ["first", "normal"])
        self.assertEqual(self.quota.snapshot()["http_requests"], 2)

    def test_short_shared_window_requests_only_uncovered_start_date(self):
        from time import monotonic, sleep

        started, release = Event(), Event()
        next_day = DAY + timedelta(days=1)

        def transport(params):
            if params["start_date"] == DAY.isoformat():
                started.set()
                self.assertTrue(release.wait(5))
                return response(payload(A, days=2))
            self.assertEqual(params["start_date"], next_day.isoformat())
            return response(payload(A))

        stats = {"cache_hits": 0, "shared_locations": 0}
        with patch.object(open_meteo, "_transport", side_effect=transport) as get:
            with ThreadPoolExecutor(2) as pool:
                first = pool.submit(open_meteo.fetch_hourly_cloud_cover_many, [A], DAY)
                self.assertTrue(started.wait(5))
                second = pool.submit(
                    open_meteo.fetch_hourly_cloud_cover_many, [A], next_day, stats=stats
                )
                try:
                    deadline = monotonic() + 5
                    while stats["shared_locations"] == 0 and monotonic() < deadline:
                        sleep(0.005)
                    self.assertEqual(stats["shared_locations"], 1)
                    # The follow-up itself will report these counters.
                    stats.update(
                        http_requests=0,
                        new_locations=0,
                        network_seconds=0,
                        quota_units=0,
                    )
                finally:
                    release.set()
                self.assertEqual(first.result(5)[0].sunrise.date(), next_day)
                self.assertEqual(
                    second.result(5)[0].sunrise.date(), next_day + timedelta(days=1)
                )
            self.assertEqual(get.call_count, 2)

    def test_cancelled_owner_keeps_flight_needed_by_observation(self):
        from contextlib import contextmanager
        from time import monotonic, sleep

        queued, release, cancelled = Event(), Event(), Event()

        @contextmanager
        def slot(_search):
            queued.set()
            self.assertTrue(release.wait(5))
            yield

        stats = {"cache_hits": 0, "shared_locations": 0}
        with (
            patch.object(open_meteo, "_request_slot", slot),
            patch.object(
                open_meteo, "_transport", return_value=response(payload(A))
            ) as get,
        ):
            with ThreadPoolExecutor(2) as pool:
                search = pool.submit(
                    open_meteo.fetch_hourly_cloud_cover_many,
                    [A],
                    DAY,
                    search=True,
                    cancelled=cancelled.is_set,
                )
                self.assertTrue(queued.wait(5))
                normal = pool.submit(
                    open_meteo.fetch_hourly_cloud_cover_many, [A], DAY, stats=stats
                )
                try:
                    deadline = monotonic() + 5
                    while stats["shared_locations"] == 0 and monotonic() < deadline:
                        sleep(0.005)
                    self.assertEqual(stats["shared_locations"], 1)
                    cancelled.set()
                finally:
                    release.set()
                self.assertEqual(search.result(5), normal.result(5))
            get.assert_called_once()

    def test_cancellation_after_reservation_refunds_quota(self):
        checks = iter((True, False))
        with patch.object(open_meteo, "_transport") as get:
            with self.assertRaises(open_meteo.BatchCancelled):
                open_meteo._request({}, 1, search=True, needed=lambda: next(checks))
            get.assert_not_called()
        self.assertEqual(self.quota.snapshot()["http_requests"], 0)

    def test_antimeridian_reuse_with_changed_origin_radius_and_date(self):
        origin, reused = (0.0, 179.98), (0.0, 180.0)
        self.cache.put_many([(reused, payload(reused))], DAY, DAY + timedelta(days=7))
        with patch.object(open_meteo, "_transport") as get:
            (direct,) = open_meteo.fetch_hourly_cloud_cover_many([(0.0, -180.0)], DAY)
            (moved,) = open_meteo.fetch_hourly_cloud_cover_many(
                [reused], DAY + timedelta(days=1)
            )
            get.assert_not_called()
        self.assertEqual(direct.fetched_at, moved.fetched_at)
        with (
            patch.object(best_location, "is_land", return_value=True),
            patch.object(
                open_meteo,
                "_transport",
                side_effect=AssertionError("interdiction de requête non prévue"),
            ) as get,
        ):
            # Limit the virtual pool to the existing cell. Only the changed origin is new.
            self.cache.put_many(
                [(origin, payload(origin))], DAY, DAY + timedelta(days=7)
            )
            with patch.object(best_location, "virtual_points", return_value=()):
                for position, day, radius in (
                    (origin, DAY, 5),
                    (reused, DAY + timedelta(days=1), 3),
                ):
                    result = best_location.search_best_location(*position, day, radius)
                    self.assertEqual(result["analysis"]["cache_hits"], 2)
            get.assert_not_called()

    def test_production_pipeline_runs_all_50_radii_within_budget(self):
        def transport(params):
            points = zip(
                map(float, params["latitude"].split(",")),
                map(float, params["longitude"].split(",")),
            )
            data = [
                payload(point, cloud=max(0, min(49, 30 + (point[0] - A[0]) * 60)))
                for point in points
            ]
            return response(data if len(data) > 1 else data[0])

        with (
            patch.object(open_meteo, "_transport", side_effect=transport),
            patch.object(best_location, "is_land", return_value=True),
            patch("astrolover.scoring.sky_geometry", return_value=(-20, -10, 0)),
        ):
            for radius in range(1, 51):
                with self.subTest(radius=radius):
                    analysis = best_location.search_best_location(*A, DAY, radius)[
                        "analysis"
                    ]
                    self.assertLessEqual(
                        analysis["selected_points"], sum(budgets(radius))
                    )
                    self.assertGreater(analysis["locations_analyzed"], 1)

    def test_429_cooldown_shared_and_stale_cache_explicit(self):
        self.cache.put_many([(A, payload())], DAY, DAY + timedelta(days=7))
        self.now += 4000
        limited = response(
            {"reason": "Please try again in 3 minutes."}, 429, {"Retry-After": "120"}
        )
        with patch.object(open_meteo, "_transport", return_value=limited) as get:
            (cached,) = open_meteo.fetch_hourly_cloud_cover_many([A], DAY)
            self.assertTrue(cached.stale)
            self.assertEqual(cached.fetched_at, STAMP)
            with self.assertRaises(QuotaUnavailable) as blocked:
                open_meteo.fetch_hourly_cloud_cover_many([B], DAY)
            self.assertEqual(blocked.exception.retry_after, 180)
            get.assert_called_once()

    def test_no_retry_after_backoff_increases_on_repeated_429(self):
        limited = response({}, 429)
        self.assertEqual(self.quota.blocked(limited).retry_after, 15)
        self.now += 15
        other = QuotaManager(self.path, clock=lambda: self.now)
        self.assertEqual(other.blocked(limited).retry_after, 30)

    def test_all_seven_nights_reuse_one_forecast_after_memory_restart(self):
        with patch.object(
            open_meteo, "_transport", return_value=response(payload())
        ) as get:
            (first,) = open_meteo.fetch_hourly_cloud_cover_many([A], DAY)
            another = WeatherCache(self.path, clock=lambda: self.now)
            with patch.object(open_meteo, "stores", return_value=(another, self.quota)):
                for offset in range(1, 7):
                    night = DAY + timedelta(days=offset)
                    (later,) = open_meteo.fetch_hourly_cloud_cover_many([A], night)
                    self.assertEqual(later.sunrise.date(), night + timedelta(days=1))
                    self.assertEqual(later.elevation, 420)
            self.assertEqual(first.hours[0]["visibility"], 16000)
            self.assertEqual(another.coordinates(DAY, A[0], 1), (A,))
            self.assertEqual(len(get.call_args.args[0]["hourly"].split(",")), 8)
            get.assert_called_once()

    def test_truncated_upstream_coverage_is_not_cached_for_future_day(self):
        with patch.object(
            open_meteo, "_transport", return_value=response(payload(days=2))
        ):
            open_meteo.fetch_hourly_cloud_cover_many([A], DAY)
        self.assertIsNone(self.cache.get(A, DAY + timedelta(days=1)))

    def test_partially_overlapping_flights_progress_and_share_failure(self):
        started, independent, release = Event(), Event(), Event()

        def transport(params):
            if params["latitude"] == "46.2000":
                started.set()
                if not release.wait(5):
                    raise AssertionError("lot indépendant bloqué")
                raise requests.Timeout("timeout simulé")
            self.assertEqual(params["latitude"], "46.2100")
            independent.set()
            return response(payload(B))

        with patch.object(open_meteo, "_transport", side_effect=transport) as get:
            with ThreadPoolExecutor(2) as executor:
                first = executor.submit(
                    open_meteo.fetch_hourly_cloud_cover_many, [A], DAY
                )
                try:
                    self.assertTrue(started.wait(5))
                    second = executor.submit(
                        open_meteo.fetch_hourly_cloud_cover_many, [A, B], DAY
                    )
                    self.assertTrue(independent.wait(5))
                finally:
                    release.set()
                for future in (first, second):
                    with self.assertRaises(requests.Timeout):
                        future.result()
            self.assertEqual(get.call_count, 2)
            self.assertIsNotNone(self.cache.get(B, DAY))

    def test_quota_trims_batch_and_returns_successful_locations(self):
        self.quota.limits = ((60, 3),)
        with patch.object(
            open_meteo, "_transport", return_value=response([payload(A), payload(B)])
        ) as get:
            with self.assertRaises(open_meteo.LimitedBatch) as partial:
                open_meteo.fetch_hourly_cloud_cover_many([A, B, C], DAY, search=True)
            self.assertEqual(tuple(partial.exception.forecasts), (A, B))
            self.assertEqual(get.call_args.args[0]["latitude"], "46.2000,46.2100")
        self.assertEqual(self.quota.snapshot()["quota_units"], 2)

    def test_repeated_cancellation_is_idempotent_and_keeps_tokens_separate(self):
        client = app.test_client()
        token = "79bda836c1b04c18ab4d497159ecb247"
        other = "19bda836c1b04c18ab4d497159ecb248"
        url = "/api/v1/best-location/cancel"
        self.assertEqual(
            client.post(url, query_string={"search_id": token}).status_code, 204
        )
        from contextlib import closing
        with closing(self.cache.connect()) as db, db:
            first = db.execute(
                "SELECT token,expires FROM cancelled_searches"
            ).fetchall()
        self.now += 10
        self.assertEqual(
            client.post(url, query_string={"search_id": token}).status_code, 204
        )
        from contextlib import closing
        with closing(self.cache.connect()) as db, db:
            self.assertEqual(
                db.execute("SELECT token,expires FROM cancelled_searches").fetchall(),
                first,
            )
        self.assertTrue(self.cache.is_cancelled(token))
        self.assertFalse(self.cache.is_cancelled(other))

    def test_search_deadline_stops_refinement_when_no_cancellation_arrives(self):
        elapsed = 0

        def transport(params):
            nonlocal elapsed
            elapsed = best_location.SEARCH_TIMEOUT_SECONDS + 1
            points = zip(
                map(float, params["latitude"].split(",")),
                map(float, params["longitude"].split(",")),
            )
            return response([payload(point) for point in points])

        with (
            patch.object(best_location, "monotonic", side_effect=lambda: elapsed),
            patch.object(open_meteo, "monotonic", side_effect=lambda: elapsed),
            patch.object(open_meteo, "_transport", side_effect=transport) as get,
        ):
            client = app.test_client()
            result = client.get(
                "/api/v1/best-location",
                query_string={
                    "lat": A[0],
                    "lon": A[1],
                    "date": DAY.isoformat(),
                    "radius_km": 5,
                    "search_id": "79bda836c1b04c18ab4d497159ecb247",
                },
            ).get_json()
        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(result["analysis"]["stop_reason"], "deadline")
        self.assertEqual(result["analysis"]["refinements"], 0)
        self.assertIsNone(result["best_location"])
        get.assert_called_once()

    def test_search_slot_deadline_prevents_sending_a_queued_batch(self):
        from time import monotonic

        occupying, release = Event(), Event()

        def transport(params):
            self.assertEqual(params["label"], "first")
            occupying.set()
            self.assertTrue(release.wait(5))
            return response({})

        with (
            patch.object(open_meteo, "MAX_CONCURRENCY", 2),
            patch.object(open_meteo, "_transport", side_effect=transport) as get,
            ThreadPoolExecutor(2) as pool,
        ):
            first = pool.submit(open_meteo._request, {"label": "first"}, 1, search=True)
            try:
                self.assertTrue(occupying.wait(5))
                deadline = monotonic() + 0.05
                queued = pool.submit(
                    open_meteo._request,
                    {"label": "queued"},
                    1,
                    search=True,
                    deadline=deadline,
                    needed=lambda: monotonic() < deadline,
                )
                with self.assertRaises(open_meteo.BatchCancelled):
                    queued.result(2)
                get.assert_called_once()
            finally:
                release.set()
            first.result(5)
        self.assertEqual(self.quota.snapshot()["http_requests"], 1)

    def test_cancel_route_prevents_first_or_further_weather_batch(self):
        token = "79bda836c1b04c18ab4d497159ecb247"
        client = app.test_client()
        args = dict(
            lat=A[0], lon=A[1], date=DAY.isoformat(), radius_km=5, search_id=token
        )
        with patch.object(open_meteo, "_transport") as get:
            self.assertEqual(
                client.post(
                    "/api/v1/best-location/cancel", query_string=args
                ).status_code,
                204,
            )
            result = client.get("/api/v1/best-location", query_string=args).get_json()
            self.assertEqual(result["status"], "cancelled")
            self.assertEqual(result["analysis"]["http_requests"], 0)
            get.assert_not_called()
        token = "19bda836c1b04c18ab4d497159ecb248"
        args["search_id"] = token

        def transport(params):
            self.cache.cancel_search(token)
            points = zip(
                map(float, params["latitude"].split(",")),
                map(float, params["longitude"].split(",")),
            )
            return response([payload(point) for point in points])

        with patch.object(open_meteo, "_transport", side_effect=transport) as get:
            result = client.get("/api/v1/best-location", query_string=args).get_json()
            self.assertEqual(result["status"], "cancelled")
            self.assertEqual(result["analysis"]["refinements"], 0)
            get.assert_called_once()

    def test_partial_result_preserves_evaluated_point_and_quota_diagnostics(self):
        self.quota.limits = ((60, 3),)

        def transport(params):
            points = zip(
                map(float, params["latitude"].split(",")),
                map(float, params["longitude"].split(",")),
            )
            return response(
                [payload(point, cloud=40 if point == A else 0) for point in points]
            )

        with patch.object(open_meteo, "_transport", side_effect=transport):
            result = best_location.search_best_location(*A, DAY, 5)
        self.assertTrue(result["partial"])
        self.assertEqual(result["analysis"]["stop_reason"], "quota")
        self.assertEqual(result["analysis"]["locations_analyzed"], 2)
        self.assertEqual(result["analysis"]["quota_units"], 2)
        self.assertEqual(result["status"], "better_found")
        self.assertGreater(result["improvement"]["estimated_quality_hours"], 0)

    def test_observation_and_search_use_same_objective(self):
        forecast = open_meteo._parse_multi_forecast(payload(), DAY)
        observation = build_observation(*A, DAY, weather_provider=lambda *_: forecast)
        evaluation = best_location._evaluate(
            project(*A, A), forecast, (forecast.sunset, forecast.sunrise), 50, 2
        )
        self.assertEqual(observation["recommendation"], evaluation["recommendation"])

    def test_missing_or_incompatible_units_produce_null_quality_input(self):
        data = payload()
        data["hourly_units"]["visibility"] = "km"
        data["hourly"].pop("precipitation")
        forecast = open_meteo._parse_multi_forecast(data, DAY)
        self.assertIsNone(forecast.hours[0]["visibility"])
        self.assertIsNone(forecast.hours[0]["precipitation"])
        self.assertIsNone(astronomical_quality(20, None, 0, -18, 0, 1))


class ScoreAndSamplingTests(TestCase):
    def test_shared_geocentric_geometry_matches_engine_equator(self):
        timestamp = datetime(2026, 12, 11, 23, tzinfo=UTC)
        instant = astronomy.Time.Make(2026, 12, 11, 23, 0, 0)
        for coords in ((46.2, 6.1, 420), (90, 179.99, 0), (-80, -179.99, 1000)):
            observer = astronomy.Observer(*coords)
            measured = sky_geometry(timestamp, *coords)
            for body, actual in zip(
                (astronomy.Body.Sun, astronomy.Body.Moon), measured
            ):
                equator = astronomy.Equator(body, instant, observer, True, True)
                expected = astronomy.Horizon(
                    instant,
                    observer,
                    equator.ra,
                    equator.dec,
                    astronomy.Refraction.Airless,
                ).altitude
                self.assertAlmostEqual(actual, expected, places=8)
            self.assertTrue(0 <= measured[2] <= 1)

    def test_quality_factors_use_metres_degrees_and_precipitation_threshold(self):
        self.assertAlmostEqual(astronomical_quality(20, 5000, 0.09, -12, 90, 1), 15)
        self.assertEqual(astronomical_quality(20, 20000, 0.1, -18, -90, 1), 0)
        self.assertEqual(astronomical_quality(0, 30000, 0, -18, -90, 1), 100)

    def test_integrated_score_favours_longer_run_with_fractional_limits(self):
        start = datetime(2026, 12, 11, 20, tzinfo=UTC)
        intervals = []
        for hour, duration, quality in (
            (0, 1, 90),
            (1, 1, 90),
            (2, 1, None),
            (3, 1, 65),
            (4, 1, 65),
            (5, 1, 65),
            (6, 0.5, 65),
        ):
            left = start + timedelta(hours=hour)
            intervals.append(
                dict(
                    time=left,
                    end=left + timedelta(hours=duration),
                    quality=quality,
                    clear_sky=90,
                )
            )
        result = best_quality_window(intervals, 50, 2, UTC)
        self.assertEqual(result["duration_hours"], 3.5)
        self.assertAlmostEqual(result["score_quality_hours"], 2.275)
        self.assertEqual(result["mean_clear_sky"], 90)

    def test_initial_budgets_and_alternatives_at_small_radii(self):
        for radius in range(1, 51):
            points = best_location.generate_candidates(*A, radius)
            self.assertLessEqual(len(points), budgets(radius)[0])
            self.assertTrue(all(point.distance_km <= radius for point in points))
            if radius <= 4:
                self.assertGreater(len(points), 1)

    def test_coastal_reservoir_excludes_sea_and_large_lake_from_selection(self):
        from astrolover.landmask import is_land
        from astrolover.sampling import virtual_points

        coast = (48.38, -4.5)
        pool = virtual_points(*coast, 5)
        self.assertTrue(any(is_land(*point.coordinates) for point in pool))
        self.assertTrue(any(not is_land(*point.coordinates) for point in pool))
        selected = best_location.generate_candidates(*coast, 5)
        self.assertGreater(len(selected), 1)
        self.assertTrue(all(is_land(*point.coordinates) for point in selected[1:]))
        self.assertEqual(len(best_location.generate_candidates(46.45, 6.55, 5)), 1)

    def test_polar_reservoir_stays_inside_circle_after_rounding(self):
        from astrolover.sampling import virtual_points

        for latitude in (-90, 90):
            for radius in (1, 5, 50):
                points = virtual_points(latitude, 179.99999, radius)
                self.assertTrue(points)
                self.assertTrue(
                    all(0 < point.distance_km <= radius for point in points)
                )
                self.assertTrue(all(-180 <= point.longitude < 180 for point in points))

    def test_ucb_at_known_points_matches_observations_to_small_jitter(self):
        points = [project(*A, point) for point in (A, B, C)]
        self.assertAlmostEqual(
            upper_confidence(points, [0, 1, 2], points, 2, kappa=0)[1], 1, places=4
        )
