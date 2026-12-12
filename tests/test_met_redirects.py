import unittest
from unittest.mock import Mock, patch

from astrolover.providers import met_locationforecast as compact
from astrolover.providers import met_norway as sunrise


class MetRedirectTests(unittest.TestCase):
    def _response(self, status, location=None):
        response = Mock(status_code=status, headers={})
        if location:
            response.headers["Location"] = location
        return response

    def test_sunrise_accepts_bounded_official_redirect(self):
        with patch.object(sunrise, "_transport", side_effect=[self._response(302, "/weatherapi/sunrise/3.0/moon"), self._response(200)]) as call:
            result = sunrise._safe_transport("https://api.met.no/weatherapi/sunrise/3.0/moon", {}, {})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(call.call_count, 2)

    def test_compact_rejects_external_redirect(self):
        with patch.object(compact, "_transport", return_value=self._response(302, "https://example.invalid/")):
            with self.assertRaises(Exception):
                compact._safe_compact_transport(compact.URL, {}, {})


if __name__ == "__main__":
    unittest.main()
