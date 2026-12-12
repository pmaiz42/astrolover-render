import os
os.environ.setdefault("NOMINATIM_AUTO_ENABLED", "1")

from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from app import app
from astrolover.nominatim_cache import GeocodeCache
from astrolover.providers import nominatim


class NominatimProviderTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        cache = patch.object(nominatim, "geocode_cache", return_value=GeocodeCache(directory.name))
        cache.start()
        self.addCleanup(cache.stop)

    def test_reverse_geocoding_returns_a_locality_and_caches_the_result(self):
        key = (46.2044, 6.1432)
        with patch("astrolover.providers.nominatim.requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.json.return_value = {
                "display_name": "Plainpalais, Genève, Suisse",
                "address": {"city": "Genève", "country": "Suisse", "postcode": "1205", "unrelated": "ignored"},
            }

            first = nominatim.reverse_geocode(*key)
            second = nominatim.reverse_geocode(*key)

        self.assertEqual(first["name"], "Genève")
        self.assertEqual(first["display_name"], "Plainpalais, Genève, Suisse")
        self.assertEqual(first["country"], "Suisse")
        self.assertEqual(first["address"], {"city": "Genève", "country": "Suisse", "postcode": "1205"})
        self.assertEqual(first, second)
        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(mock_get.call_args.kwargs["params"]["zoom"], 18)

    def test_reverse_geocoding_uses_the_nearest_named_feature_as_fallback(self):
        name, locality, country = nominatim._place_name(
            {
                "display_name": "Mount Erebus, Ross Island, Antarctica",
                "address": {"island": "Ross Island", "country": "Antarctica"},
            }
        )

        self.assertEqual(name, "Ross Island")
        self.assertEqual(locality, "Ross Island")
        self.assertEqual(country, "Antarctica")

    def test_reverse_geocoding_prefers_street_and_house_number(self):
        name, locality, country = nominatim._place_name(
            {
                "name": "Musée d’art",
                "address": {
                    "house_number": "25",
                    "road": "Rue du Rhône",
                    "quarter": "Plainpalais",
                    "city": "Genève",
                    "country": "Suisse",
                },
            }
        )

        self.assertEqual(name, "Musée d’art")
        self.assertEqual(locality, "Genève")
        self.assertEqual(country, "Suisse")

    def test_city_is_preferred_to_district(self):
        name, locality, country = nominatim._place_name(
            {
                "name": "Place de Bel-Air",
                "display_name": "Place de Bel-Air, Cité, Genève, Suisse",
                "address": {
                    "quarter": "Cité",
                    "city": "Genève",
                    "country": "Suisse",
                },
            }
        )

        self.assertEqual(name, "Place de Bel-Air")
        self.assertEqual(locality, "Genève")
        self.assertEqual(country, "Suisse")

    def test_missing_reverse_geocoding_result_is_a_valid_empty_location(self):
        key = (-90.0, -180.0)
        with patch("astrolover.providers.nominatim.requests.get") as mock_get:
            mock_get.return_value.status_code = 404
            mock_get.return_value.json.return_value = {"error": "Unable to geocode"}

            result = nominatim.reverse_geocode(*key)

        self.assertIsNone(result["name"])
        self.assertEqual(result["source"], "OpenStreetMap")


class LocationRouteTests(TestCase):
    def setUp(self):
        self.client = app.test_client()

    @patch("app.reverse_geocode")
    def test_global_location_lookup_returns_place_name_and_country(self, reverse):
        reverse.return_value = {
            "name": "Wellington",
            "country": "New Zealand",
            "source": "OpenStreetMap",
        }

        response = self.client.get(
            "/api/v1/location?lat=-41.2865&lon=174.7762"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["name"], "Wellington")
        reverse.assert_called_once_with(-41.2865, 174.7762)

    def test_out_of_range_location_is_rejected(self):
        response = self.client.get("/api/v1/location?lat=91&lon=0")

        self.assertEqual(response.status_code, 400)
