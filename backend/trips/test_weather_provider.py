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

    @patch.dict("os.environ", {
        "WEATHER_PROXY_URL": "https://routecast-weather.example.workers.dev/forecast",
        "WEATHER_PROXY_TOKEN": "test-secret",
    })
    @patch("trips.services.open_meteo.urlopen")
    def test_worker_request_authentication_and_units(self, request):
        import io
        import json
        from urllib.parse import parse_qs, urlsplit

        units = dict(wind_speed_10m="mp/h", rain="inch", showers="inch", snowfall="inch")
        request.return_value = io.StringIO(json.dumps({"hourly_units": units}))
        get_forecasts([{"latitude": 32.78, "longitude": -96.8}])
        outbound = request.call_args.args[0]
        self.assertEqual(outbound.get_header("Authorization"), "Bearer test-secret")
        self.assertEqual(outbound.get_header("User-agent"), "Routecast/1.0 (weather forecast service)")
        query = parse_qs(urlsplit(outbound.full_url).query)
        self.assertEqual(query["precipitation_unit"], ["inch"])
        self.assertNotIn("test-secret", outbound.full_url)

    @patch.dict("os.environ", {
        "WEATHER_PROXY_URL": "https://unrelated.example/forecast",
        "WEATHER_PROXY_TOKEN": "test-secret",
    })
    @patch("trips.services.open_meteo.urlopen")
    def test_invalid_worker_destination_is_rejected(self, request):
        with self.assertRaises(ValueError):
            get_forecasts([{"latitude": 32.78, "longitude": -96.8}])
        request.assert_not_called()
