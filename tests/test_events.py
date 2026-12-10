from datetime import date
from unittest import TestCase
from unittest.mock import patch

import requests

from app import app
from astrolover.events import format_api_response, localize_event
from astrolover.providers import spacecatalog


class EventLocalizationTests(TestCase):
    def test_known_event_is_localized_and_utc_day_is_converted(self):
        event = {
            "id": "moon-q0-2026-12-09",
            "kind": "moon",
            "time": "2026-12-09T00:52:31.284Z",
            "title": "New moon",
            "url": "https://spacecatalog.org/events/moon-q0-2026-12-09",
            "source": None,
        }

        result = localize_event(event)

        self.assertEqual(result["date"], "2026-12-09")
        self.assertEqual(result["name"], "Nouvelle Lune")
        self.assertIn("même direction que le Soleil", result["description"])
        self.assertIsNone(result["source"])

    def test_unknown_event_keeps_source_title_and_uses_generic_description(self):
        event = {
            "id": "conjunction-unknown",
            "kind": "conjunction",
            "time": "2026-12-08T23:30:00Z",
            "title": "Uncatalogued pairing",
            "url": "https://spacecatalog.org/events/example",
            "source": None,
        }

        result = localize_event(event)

        self.assertEqual(result["date"], "2026-12-09")
        self.assertEqual(result["name"], "Uncatalogued pairing")
        self.assertEqual(result["category"], "Conjonction planétaire")
        self.assertIn("Deux astres apparaissent rapprochés", result["description"])

    def test_jupiter_opposition_name_and_description_are_translated(self):
        result = localize_event(
            {
                "id": "jupiter-opposition",
                "kind": "opposition",
                "time": "2026-12-08T12:00:00Z",
                "title": "Opposition of Jupiter",
            }
        )

        self.assertEqual(result["name"], "Opposition de Jupiter")
        self.assertIn("période particulièrement favorable", result["description"])

    def test_known_conjunction_name_is_translated(self):
        result = localize_event(
            {
                "id": "moon-jupiter",
                "kind": "conjunction",
                "time": "2026-12-08T12:00:00Z",
                "title": "The Moon 1.1° from Jupiter",
            }
        )

        self.assertEqual(result["name"], "Conjonction de la Lune et Jupiter")

    def test_response_exposes_event_source_and_filters_by_local_date(self):
        payload = {
            "release": {"id": "DR1"},
            "attribution": "SpaceCatalog DR1",
            "meta": {"close_approaches": {"covers_through": "2028-04-10"}},
            "events": [
                {
                    "id": "flyby-example",
                    "kind": "flyby",
                    "time": "2026-12-06T23:30:00Z",
                    "title": "Asteroid flyby",
                    "url": "https://spacecatalog.org/events/example",
                    "source": {
                        "license": "No licence stated; citation requested",
                        "attribution": "JPL citation",
                    },
                },
                {
                    "id": "moon-example",
                    "kind": "moon",
                    "time": "2026-12-07T12:00:00Z",
                    "title": "Full moon",
                    "url": "https://spacecatalog.org/events/moon",
                    "source": None,
                },
            ],
        }

        result = format_api_response(payload, date(2026, 12, 7), date(2026, 12, 7))

        self.assertEqual(
            [event["id"] for event in result["events"]],
            ["flyby-example", "moon-example"],
        )
        self.assertEqual(
            result["events"][0]["source"]["license"],
            "No licence stated; citation requested",
        )
        self.assertEqual(result["source"]["coverage"]["covers_through"], "2028-04-10")


class AstronomicalEventsRouteTests(TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_invalid_period_is_rejected(self):
        response = self.client.get("/api/v1/events?from=2026-12-14&to=2026-12-07")

        self.assertEqual(response.status_code, 400)

    @patch("app.fetch_events")
    def test_empty_success_is_distinct_from_upstream_failure(self, fetch_events):
        fetch_events.return_value = {
            "events": [],
            "meta": {},
            "release": {},
            "attribution": "",
        }

        response = self.client.get("/api/v1/events?from=2026-12-07&to=2026-12-13")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["events"], [])

        fetch_events.side_effect = requests.ConnectionError("hors ligne")
        response = self.client.get("/api/v1/events?from=2026-12-07&to=2026-12-13")

        self.assertEqual(response.status_code, 502)
        self.assertIn("temporairement indisponibles", response.get_json()["error"])


class SpaceCatalogProviderTests(TestCase):
    def test_results_are_cached_and_returned_as_independent_values(self):
        key = (date(2026, 12, 7), date(2026, 12, 13))
        spacecatalog._cache.pop(key, None)
        with patch("astrolover.providers.spacecatalog.requests.get") as mock_get:
            mock_get.return_value.json.return_value = {"events": []}

            first = spacecatalog.fetch_events(*key)
            first["events"].append({"id": "caller-mutation"})
            second = spacecatalog.fetch_events(*key)

            self.assertEqual(mock_get.call_count, 1)
            self.assertEqual(second["events"], [])
