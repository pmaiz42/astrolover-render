from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, get_ident
from unittest import TestCase
from unittest.mock import patch

from astrolover import best_location, landmask
from astrolover.best_location import search_best_location
from astrolover.sampling import virtual_points
from test_best_location import NIGHT_DATE, _night_forecast


ORIGIN = (46.2044, 6.1432)


class LandMaskLoadingTests(TestCase):
    def setUp(self):
        self.enterContext(patch.object(landmask, "_loaded_shapes", None))

    def test_isolated_initialization_and_warm_reads_do_not_take_the_lock(self):
        with patch.object(landmask, "_load_shapes", wraps=landmask._load_shapes) as load:
            shapes = landmask._shapes()
            self.assertTrue(all(shapes))
            with patch.object(landmask, "_shapes_lock", None):
                self.assertIs(landmask._shapes(), shapes)
                self.assertTrue(landmask.is_land(*ORIGIN))
        load.assert_called_once()

    def test_four_threads_share_a_fully_initialized_mask(self):
        started, release = Event(), Event()
        arrived = Barrier(5)
        load_shapes = landmask._load_shapes

        def load():
            started.set()
            if not release.wait(5):
                raise AssertionError("initialization was not released")
            return load_shapes()

        def read():
            arrived.wait(5)
            return landmask._shapes()

        with patch.object(landmask, "_load_shapes", side_effect=load) as decode:
            with ThreadPoolExecutor(4) as pool:
                futures = [pool.submit(read) for _ in range(4)]
                try:
                    arrived.wait(5)
                    self.assertTrue(started.wait(5))
                    self.assertIsNone(landmask._loaded_shapes)
                    self.assertTrue(all(not future.done() for future in futures))
                finally:
                    release.set()
                masks = [future.result(timeout=5) for future in futures]
            self.assertTrue(all(mask is masks[0] for mask in masks))
            self.assertTrue(all(masks[0]))
        decode.assert_called_once()

    def test_a_waiting_thread_can_retry_after_a_failed_initialization(self):
        started, release = Event(), Event()
        load_shapes = landmask._load_shapes

        def fail():
            started.set()
            if not release.wait(5):
                raise AssertionError("initialization was not released")
            raise OSError("unreadable mask")

        with patch.object(landmask, "_load_shapes") as decode:
            attempts = iter((fail, load_shapes))
            decode.side_effect = lambda: next(attempts)()
            with ThreadPoolExecutor(2) as pool:
                first = pool.submit(landmask._shapes)
                try:
                    self.assertTrue(started.wait(5))
                    second = pool.submit(landmask._shapes)
                    self.assertIsNone(landmask._loaded_shapes)
                finally:
                    release.set()
                with self.assertRaisesRegex(OSError, "unreadable mask"):
                    first.result(timeout=5)
                self.assertIs(landmask._shapes(), second.result(timeout=5))
            self.assertEqual(decode.call_count, 2)

    def test_geographic_classification_matches_direct_mask_at_all_radii(self):
        points = [ORIGIN, (46.45, 6.55), (47.7, -87.5), (0, 0), (80, 179.99), (80, -179.99)]
        for radius in (1, 10, 25, 50):
            points.extend(point.coordinates for point in virtual_points(*ORIGIN, radius))
        shapes = landmask._load_shapes()
        with patch.object(landmask, "_shapes", return_value=shapes):
            expected = [landmask.is_land(*point) for point in points]
        self.assertEqual([landmask.is_land(*point) for point in points], expected)

    def test_concurrent_cold_searches_cover_each_radius_and_cancel_before_weather(self):
        radii = (1, 10, 25, 50)
        started, release, cancelled = Event(), Event(), Event()
        cancelling_in_filter = Event()
        cancelling_thread = None
        arrive = Barrier(len(radii) + 1)
        load_shapes = landmask._load_shapes

        def load():
            started.set()
            if not release.wait(5):
                raise AssertionError("initialization was not released")
            return load_shapes()

        def weather(locations, day):
            return tuple(_night_forecast(99 if point == ORIGIN else 5) for point in locations)

        def search(radius, provider=weather, stop=None):
            return search_best_location(*ORIGIN, NIGHT_DATE, radius, forecast_provider=provider, cancelled=stop)

        def classify(*coordinates):
            if get_ident() == cancelling_thread:
                cancelling_in_filter.set()
            return landmask.is_land(*coordinates)

        def unexpected_weather(locations, day):
            self.fail("cancelled search reached the weather provider")

        def run(radius):
            nonlocal cancelling_thread
            if radius == 50:
                cancelling_thread = get_ident()
            arrive.wait(5)
            if radius == 50:
                return search(radius, provider=unexpected_weather, stop=cancelled.is_set)
            return search(radius)

        with (
            patch.object(landmask, "_load_shapes", side_effect=load) as decode,
            patch.object(best_location, "is_land", side_effect=classify),
        ):
            with ThreadPoolExecutor(len(radii)) as pool:
                futures = [pool.submit(run, radius) for radius in radii]
                try:
                    arrive.wait(5)
                    self.assertTrue(started.wait(5))
                    self.assertTrue(cancelling_in_filter.wait(5))
                    cancelled.set()
                finally:
                    release.set()
                results = [future.result(timeout=10) for future in futures]
            decode.assert_called_once()
        self.assertEqual(results[-1]["analysis"]["stop_reason"], "cancelled")
        self.assertEqual(results[-1]["analysis"]["locations_analyzed"], 0)
        for radius, result in zip(radii, results[:-1]):
            expected = search(radius)
            for field in ("status", "best_location", "improvement"):
                self.assertEqual(result[field], expected[field])
        self.assertEqual(search(50)["status"], "better_found")
