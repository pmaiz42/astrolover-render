import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from astrolover.met_cache import MetCache
from astrolover.providers import met_norway
from astrolover.providers import nominatim


class ReliabilityPhase2Tests(unittest.TestCase):
    def test_sunrise_gate_survives_body_eviction(self):
        now = [1000.0]
        with tempfile.TemporaryDirectory() as directory:
            cache = MetCache(Path(directory) / "met.sqlite3", clock=lambda: now[0])
            key = "a"
            cache.remember_gate(key, 2000)
            cache.capacity = 1
            cache.put("first", {"fetched": 1000, "expires": 1100, "payload": {}})
            cache.put("second", {"fetched": 1001, "expires": 1101, "payload": {}})
            self.assertEqual(cache.gated_until(key), 2000)

    def test_oversized_sunrise_response_is_rejected_before_json(self):
        class Response:
            status_code = 200
            headers = {}
            content = b"x" * (met_norway.MAX_RESPONSE_BYTES + 1)

            def json(self):
                raise AssertionError("JSON must not be decoded")

        with tempfile.TemporaryDirectory() as directory:
            cache = MetCache(Path(directory) / "met.sqlite3")
            with patch.object(met_norway, "_transport", return_value=Response()):
                with self.assertRaises(met_norway.LunarUnavailable) as raised:
                    met_norway._refresh(cache, "key", {}, None)
            self.assertEqual(raised.exception.reason, "response_too_large")

    def test_sqlite_connections_close_on_repeated_cache_access(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = MetCache(Path(directory) / "met.sqlite3")
            for index in range(50):
                cache.get(str(index))
                cache.pause(str(index))
                cache.gated_until(str(index))
            with closing(cache.connect()) as db:
                self.assertEqual(db.execute("SELECT 1").fetchone()[0], 1)

    def test_nominatim_can_be_disabled_without_changing_coordinates(self):
        with patch.dict(os.environ, {"NOMINATIM_AUTO_ENABLED": "0"}):
            with self.assertRaisesRegex(nominatim.GeocodeUnavailable, "disabled"):
                nominatim.reverse_geocode(46.2044, 6.1432)

