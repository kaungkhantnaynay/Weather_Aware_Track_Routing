from urllib.error import HTTPError
from unittest.mock import patch

from django.test import SimpleTestCase

from .services.open_meteo import get_forecasts


class WeatherProviderDiagnosticsTests(SimpleTestCase):
    @patch("trips.services.open_meteo.urlopen")
    def test_http_failure_is_logged_and_preserved(self, request):
        request.side_effect = HTTPError(
            "https://api.open-meteo.com/v1/forecast", 429, "Too Many Requests", {}, None
        )
        with self.assertLogs("trips.services.open_meteo", level="WARNING") as logs:
            with self.assertRaises(HTTPError) as failure:
                get_forecasts([{"latitude": 32.78, "longitude": -96.8}])
        self.assertEqual(failure.exception.code, 429)
        self.assertIn("HTTP 429 for 1 locations", logs.output[0])
        self.assertNotIn("latitude", logs.output[0])

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.addCleanup(cache.clear)

    @patch("trips.services.open_meteo.urlopen")
    def test_rate_limit_cooldown_prevents_repeated_requests(self, request):
        request.side_effect = HTTPError(
            "https://api.open-meteo.com/v1/forecast", 429, "Too Many Requests",
            {"Retry-After": "120"}, None,
        )
        for _ in range(2):
            with self.assertRaises(HTTPError):
                get_forecasts([{"latitude": 32.78, "longitude": -96.8}])
        self.assertEqual(request.call_count, 1)
