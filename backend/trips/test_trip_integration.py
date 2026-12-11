from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.error import URLError

from django.core.cache import cache
from django.test import SimpleTestCase

from .overlay import corridor_overlay


class TripIntegrationTests(SimpleTestCase):
    start = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
    coordinates = [{"latitude": 32, "longitude": -97}, {"latitude": 32.1, "longitude": -97}]

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.query = dict(origin_latitude=32, origin_longitude=-97, destination_latitude=32.1,
                          destination_longitude=-97, cargo_weight_lb=41000, spacing_miles=10,
                          departure=self.start.isoformat())
        self.route = {"legs": [{"points": self.coordinates}],
                      "summary": {"lengthInMeters": 11100, "travelTimeInSeconds": 900}}
        self.forecast = {"timezone": "GMT", "hourly": {
            "time": [(self.start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(49)],
            "wind_speed_10m": [10] * 49, "rain": [0.1] * 49, "showers": [0.05] * 49,
            "snowfall": [0] * 49,
        }}

    @patch("trips.services.trip.corridor_overlay", return_value={})
    @patch("trips.weather.get_forecasts")
    @patch("trips.services.trip.get_truck_routes")
    def test_routes_share_one_deduplicated_forecast_batch(self, routing, weather, overlay):
        routing.return_value = {"routes": [self.route] * 3}
        weather.side_effect = lambda locations: [self.forecast] * len(locations)
        data = self.client.get("/api/trip/", self.query).json()
        self.assertIsNotNone(data["recommendation"]["recommended_index"])
        self.assertEqual(weather.call_count, 1)
        self.assertEqual(len(weather.call_args.args[0]), 2)

    @patch("trips.weather.get_forecasts")
    def test_overlay_hours_units_missing_and_cache(self, weather):
        self.forecast["hourly"]["showers"][24] = None
        weather.side_effect = lambda locations: [self.forecast] * len(locations)
        routes = [{"geometry": self.coordinates}]
        first = corridor_overlay(routes, self.start)
        self.assertEqual(first, corridor_overlay(routes, self.start))
        self.assertEqual(weather.call_count, 1)
        self.assertEqual(len(first["hours"]), 49)
        self.assertEqual(first["hours"][-1], self.start + timedelta(hours=48))
        for cell in first["cells"]:
            self.assertEqual(len(cell["rain"]), 49)
            self.assertIsNone(cell["rain"][24])
            self.assertAlmostEqual(cell["rain"][48], 0.15)

    @patch("trips.weather.get_forecasts")
    @patch("trips.services.trip.get_truck_routes")
    def test_single_route_eta_and_incomplete_destination(self, routing, weather):
        routing.return_value = {"routes": [self.route]}
        self.forecast["hourly"]["snowfall"][1] = None
        weather.side_effect = lambda locations: [self.forecast] * len(locations)
        response = self.client.get("/api/trip/", self.query)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["route_count"], 1)
        route = data["routes"][0]
        self.assertLess(route["segments"][0]["distance_miles"], 10)
        arrival = route["checkpoints"][-1]
        self.assertEqual(arrival["eta_utc"], "2026-12-10T12:15:00Z")
        self.assertEqual(arrival["weather"]["forecast_time_utc"], "2026-12-10T13:00:00Z")
        self.assertIsNone(arrival["assessment"]["risk"])
        self.assertIsNone(data["recommendation"]["recommended_index"])

    @patch("trips.weather.get_forecasts", side_effect=URLError("offline"))
    @patch("trips.services.trip.get_truck_routes")
    def test_outages_and_empty_route_response(self, routing, weather):
        routing.return_value = {"routes": [self.route]}
        data = self.client.get("/api/trip/", self.query).json()
        self.assertFalse(data["routes"][0]["risk_summary"]["eligible"])
        self.assertIn("error", data["overlay"])
        routing.return_value = {"routes": []}
        self.assertEqual(self.client.get("/api/trip/", self.query).json()["route_count"], 0)
        routing.side_effect = URLError("offline")
        self.assertEqual(self.client.get("/api/trip/", self.query).status_code, 502)


class CitySearchResponseTests(SimpleTestCase):
    @patch("trips.views.search_cities")
    def test_invalid_provider_json_returns_actionable_error(self, search):
        from json import JSONDecodeError

        search.side_effect = JSONDecodeError("Empty response", "", 0)
        response = self.client.get("/api/cities/", {"q": "Dallas"})
        self.assertEqual(response.status_code, 502)
        self.assertIn("invalid provider response", response.json()["error"])
