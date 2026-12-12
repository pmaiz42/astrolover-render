import unittest
from unittest.mock import Mock, patch

from astrolover.providers import met_locationforecast as compact


class MetRedirectTests(unittest.TestCase):
    def _response(self, status, location=None):
        response = Mock(status_code=status, headers={})
        if location:
            response.headers["Location"] = location
        return response

    def test_compact_accepts_bounded_official_redirect(self):
        target = "/weatherapi/locationforecast/2.0/compact"
        with patch.object(compact, "_transport", side_effect=[self._response(302, target), self._response(200)]) as call:
            result = compact._safe_compact_transport(compact.URL, {}, {})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(call.call_count, 2)

    def test_compact_rejects_external_redirect(self):
        with patch.object(compact, "_transport", return_value=self._response(302, "https://example.invalid/")):
            with self.assertRaises(Exception):
                compact._safe_compact_transport(compact.URL, {}, {})


if __name__ == "__main__":
    unittest.main()
