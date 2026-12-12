import os
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from astrolover.met_cache import MetForecastCache
from astrolover.providers import met_locationforecast as compact
from astrolover.providers import nominatim


class ReliabilityPhase2Tests(unittest.TestCase):
    def test_oversized_compact_response_is_rejected_before_json(self):
        class Response:
            status_code = 200
            headers = {}
            content = b"x" * (compact.MAX_RESPONSE_BYTES + 1)

            def json(self):
                raise AssertionError("JSON must not be decoded")

        with tempfile.TemporaryDirectory() as directory:
            cache = MetForecastCache(Path(directory) / "met.sqlite3")
            with patch.object(compact, "_transport", return_value=Response()):
                with self.assertRaisesRegex(compact.ForecastUnavailable, "response_too_large"):
                    compact._refresh(cache, "key", "request", {}, None, "AstroLover")

    def test_sqlite_connections_close_on_repeated_cache_access(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = MetForecastCache(Path(directory) / "met.sqlite3")
            for index in range(50):
                cache.get(str(index))
                cache.pause(str(index))
            with closing(cache.connect()) as db:
                self.assertEqual(db.execute("SELECT 1").fetchone()[0], 1)

    def test_nominatim_can_be_disabled_without_changing_coordinates(self):
        with patch.dict(os.environ, {"NOMINATIM_AUTO_ENABLED": "0"}):
            with self.assertRaisesRegex(nominatim.GeocodeUnavailable, "disabled"):
                nominatim.reverse_geocode(46.2044, 6.1432)

