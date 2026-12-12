import os
import unittest
from unittest.mock import patch

from app import app
from astrolover.providers import nominatim
from astrolover.nominatim_cache import GeocodeUnavailable


class NominatimDefaultTests(unittest.TestCase):
    def test_internal_provider_is_disabled_without_environment(self):
        with patch.dict(os.environ, {}, clear=True), patch("astrolover.providers.nominatim.requests.get") as request:
            with self.assertRaises(GeocodeUnavailable):
                nominatim.reverse_geocode(46.2044, 6.1432)
            request.assert_not_called()

    def test_public_route_is_disabled_without_environment(self):
        with patch.dict(os.environ, {}, clear=True), patch("app.reverse_geocode") as reverse:
            response = app.test_client().get("/api/v1/location?lat=46.2044&lon=6.1432")
            self.assertEqual(response.status_code, 503)
            reverse.assert_not_called()


if __name__ == "__main__":
    unittest.main()
