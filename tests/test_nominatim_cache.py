import multiprocessing
import os
import sqlite3
import os
os.environ.setdefault("NOMINATIM_AUTO_ENABLED", "1")

from tempfile import TemporaryDirectory
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor
from time import monotonic, sleep
from unittest import TestCase
from unittest.mock import Mock, patch

import requests

from astrolover.nominatim_cache import GeocodeCache, GeocodeUnavailable
from astrolover.providers import nominatim

GENEVA = (46.2044, 6.1432)


def response(status=200, data=None, headers=None):
    return Mock(status_code=status, headers=headers or {}, **{
        "json.return_value": {"name": "Genève"} if data is None else data,
    })


def worker(directory, point, barrier, sends, results, crash=False):
    cache = GeocodeCache(directory)

    def send(*args, **kwargs):
        sends.put(monotonic())
        if crash:
            os._exit(12)
        sleep(0.25)
        return response()

    with patch.object(nominatim, "geocode_cache", return_value=cache), patch.object(nominatim.requests, "get", side_effect=send):
        if barrier:
            barrier.wait(timeout=5)
        try:
            results.put(nominatim.reverse_geocode(*point)["name"])
        except GeocodeUnavailable as error:
            results.put(error.reason)


class NominatimCacheTests(TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.now = 100.0
        self.cache = GeocodeCache(self.directory.name, clock=lambda: self.now, elapsed=lambda: self.now, wait=self.advance)
        patched = patch.object(nominatim, "geocode_cache", return_value=self.cache)
        patched.start()
        self.addCleanup(patched.stop)

    def advance(self, seconds):
        self.now += seconds

    def test_six_identical_loads_and_shared_cache(self):
        with patch.object(nominatim.requests, "get", return_value=response()) as send:
            for _ in range(6):
                self.assertEqual(nominatim.reverse_geocode(*GENEVA)["name"], "Genève")
            with patch.object(nominatim, "geocode_cache", return_value=GeocodeCache(self.directory.name, clock=lambda: self.now)):
                self.assertEqual(nominatim.reverse_geocode(*GENEVA)["name"], "Genève")
        send.assert_called_once()

    def test_exact_coordinates_and_antimeridian(self):
        with patch.object(nominatim.requests, "get", side_effect=[response(data={"name": n}) for n in ("Date line", "A", "B")]) as send:
            self.assertEqual(nominatim.reverse_geocode(0, 180), nominatim.reverse_geocode(-0.0, -180))
            self.advance(2)
            self.assertEqual(nominatim.reverse_geocode(46.204401, 6.1432)["name"], "A")
            self.advance(2)
            self.assertEqual(nominatim.reverse_geocode(46.204402, 6.1432)["name"], "B")
        self.assertEqual(send.call_count, 3)
        self.assertEqual(send.call_args_list[0].kwargs["params"]["lon"], -180)

    def test_positive_and_negative_expiration(self):
        with patch.object(nominatim.requests, "get", side_effect=[response(), response(404, {"error": "Unable to geocode"}), response(), response()]) as send:
            nominatim.reverse_geocode(*GENEVA)
            self.advance(2)
            point = (0, 0)
            self.assertIsNone(nominatim.reverse_geocode(*point)["name"])
            self.advance(86399)
            self.assertIsNone(nominatim.reverse_geocode(*point)["name"])
            self.advance(1)
            self.assertEqual(nominatim.reverse_geocode(*point)["name"], "Genève")
            self.advance(27 * 86400)
            nominatim.reverse_geocode(*GENEVA)
            self.assertEqual(send.call_count, 3)
            self.advance(2 * 86400)
            nominatim.reverse_geocode(*GENEVA)
            self.assertEqual(send.call_count, 4)

    def test_eviction_and_digest_storage(self):
        with patch("astrolover.nominatim_cache.CAPACITY", 2):
            for key in ("a", "b", "c"):
                self.cache.store(self.cache.digest(key), {"name": key}, missing=False)
        self.assertIsNone(self.cache.lookup(self.cache.digest("a")))
        self.assertEqual(self.cache.lookup(self.cache.digest("b")), {"name": "b"})

    def test_minimum_interval_after_transport_and_restart(self):
        starts = []
        def send(*args, **kwargs):
            starts.append(self.now)
            self.advance(0.4)
            return response()
        with patch.object(nominatim.requests, "get", side_effect=send):
            nominatim.reverse_geocode(*GENEVA)
            self.advance(1.19)
            with self.assertRaisesRegex(GeocodeUnavailable, "busy"):
                nominatim.reverse_geocode(1, 1)
            self.advance(0.02)
            with patch.object(nominatim, "geocode_cache", return_value=GeocodeCache(self.directory.name, clock=lambda: self.now, elapsed=lambda: self.now)):
                nominatim.reverse_geocode(1, 1)
        self.assertGreaterEqual(starts[1] - starts[0], 1.2)

    def test_failures_and_suspensions(self):
        cases = [
            (response(403), "forbidden", "suspended"),
            (response(429), "http_429", "suspended"),
            (response(500), "http_500", "suspended"),
            (response(502), "http_502", "suspended"),
            (response(503, headers={"Retry-After": "120"}), "http_503", "suspended"),
            (response(504), "http_504", "suspended"),
            (requests.Timeout(), "timeout", "busy"),
            (requests.ConnectionError(), "network", "busy"),
            (response(404, {}), "invalid_response", "busy"),
            (response(data=[]), "invalid_response", "busy"),
        ]
        for i, (reply, reason, retry) in enumerate(cases):
            with self.subTest(reason=reason), patch.dict(os.environ, {"NOMINATIM_URL": f"https://example.invalid/{i}"}):
                self.advance(15)
                with patch.object(nominatim.requests, "get", side_effect=[reply]) as send:
                    with self.assertRaisesRegex(GeocodeUnavailable, reason):
                        nominatim.reverse_geocode(*GENEVA)
                    with self.assertRaisesRegex(GeocodeUnavailable, retry):
                        nominatim.reverse_geocode(*GENEVA)
                    send.assert_called_once()

    def test_retry_after_and_coordination_failure(self):
        with patch.object(nominatim.requests, "get", side_effect=[response(429, headers={"Retry-After": "120"}), response()]) as send:
            with self.assertRaisesRegex(GeocodeUnavailable, "http_429"):
                nominatim.reverse_geocode(*GENEVA)
            self.advance(119)
            with self.assertRaisesRegex(GeocodeUnavailable, "suspended"):
                nominatim.reverse_geocode(*GENEVA)
            self.advance(1)
            nominatim.reverse_geocode(*GENEVA)
            with patch.object(self.cache, "connect", side_effect=sqlite3.OperationalError):
                with self.assertRaisesRegex(GeocodeUnavailable, "coordination"):
                    nominatim.reverse_geocode(*GENEVA)
            self.assertEqual(send.call_count, 2)

    def test_disabled_provider_and_invalid_endpoint_send_nothing(self):
        with patch.object(nominatim.requests, "get") as send:
            for url, reason in (("", "disabled"), ("file:///tmp/example", "configuration")):
                with patch.dict(os.environ, {"NOMINATIM_URL": url}):
                    with self.assertRaisesRegex(GeocodeUnavailable, reason):
                        nominatim.reverse_geocode(*GENEVA)
        send.assert_not_called()

    def test_shared_result_published_between_cache_and_owner_reads(self):
        result = {"name": "Genève"}
        with patch.object(self.cache, "lookup", side_effect=[None, None, result]), patch.object(
            self.cache, "active_key", side_effect=["same-key", None]
        ):
            self.assertEqual(self.cache.await_shared("same-key"), result)

    def test_identical_threads_share_one_flight(self):
        cache = GeocodeCache(self.directory.name)
        barrier = Barrier(6)
        def lookup():
            barrier.wait(timeout=5)
            return nominatim.reverse_geocode(*GENEVA)["name"]
        def send(*args, **kwargs):
            sleep(0.2)
            return response()
        with patch.object(nominatim, "geocode_cache", return_value=cache), patch.object(nominatim.requests, "get", side_effect=send) as http, ThreadPoolExecutor(6) as pool:
            self.assertEqual(list(pool.map(lambda _: lookup(), range(6))), ["Genève"] * 6)
            http.assert_called_once()

    def test_three_independent_processes(self):
        ctx = multiprocessing.get_context("fork")
        for points in ([GENEVA] * 3, [(1, 1), (2, 2), (3, 3)]):
            with self.subTest(points=points), TemporaryDirectory() as directory:
                GeocodeCache(directory)
                self.run_workers(ctx, directory, points, ["Genève"] * 3 if points[0] == GENEVA else ["Genève", "busy", "busy"])

    def run_workers(self, ctx, directory, points, expected):
        barrier, sends, results = ctx.Barrier(3), ctx.Queue(), ctx.Queue()
        jobs = [ctx.Process(target=worker, args=(directory, point, barrier, sends, results)) for point in points]
        for job in jobs:
            job.start()
        for job in jobs:
            job.join(6)
            self.assertEqual(job.exitcode, 0)
        self.assertCountEqual([results.get(timeout=1) for _ in jobs], expected)
        self.assertFalse(sends.empty())
        sends.get(timeout=1)
        self.assertTrue(sends.empty())

    def test_worker_death_releases_lock_but_preserves_cooldown(self):
        ctx = multiprocessing.get_context("fork")
        sends, results = ctx.Queue(), ctx.Queue()
        child = ctx.Process(target=worker, args=(self.directory.name, GENEVA, None, sends, results, True))
        child.start()
        child.join(6)
        self.assertEqual(child.exitcode, 12)
        cache = GeocodeCache(self.directory.name, elapsed=monotonic)
        with cache.dispatch_lock() as acquired:
            self.assertTrue(acquired)
        with patch.object(nominatim, "geocode_cache", return_value=cache), patch.object(nominatim.requests, "get", return_value=response()) as send:
            with self.assertRaisesRegex(GeocodeUnavailable, "busy"):
                nominatim.reverse_geocode(*GENEVA)
            with patch.object(cache, "elapsed", lambda: monotonic() + 11):
                self.assertEqual(nominatim.reverse_geocode(*GENEVA)["name"], "Genève")
            send.assert_called_once()
