from django.test import SimpleTestCase

from .risk import assess_checkpoint, assess_route, classify_rain, classify_snow, classify_wind, recommend_route

from .geometry import sample_route

import math


class WeatherRiskTests(SimpleTestCase):
    def test_wind_thresholds(self):
        cases = [
            (24.99, "Low"),
            (25, "Moderate"),
            (35, "High"),
            (45, "Severe"),
            (55, "No Travel"),
        ]

        for value, expected in cases:
            with self.subTest(wind=value):
                self.assertEqual(classify_wind(value), expected)

    def test_rain_and_snow_no_travel_boundaries(self):
        self.assertEqual(classify_rain(1.0), "Severe")
        self.assertEqual(classify_rain(1.0001), "No Travel")
        self.assertEqual(classify_snow(3.0), "Severe")
        self.assertEqual(classify_snow(3.0001), "No Travel")

    def test_cargo_cutoffs_are_strict(self):
        weather = {
            "wind_mph": 35,
            "liquid_rain_in_per_hour": 0,
            "snowfall_in_per_hour": 0,
        }

        self.assertEqual(assess_checkpoint(weather, 40000)["risk"], "High")
        self.assertEqual(assess_checkpoint(weather, 40001)["risk"], "Severe")

        weather["wind_mph"] = 45

        self.assertEqual(assess_checkpoint(weather, 30000)["risk"], "Severe")
        self.assertEqual(assess_checkpoint(weather, 30001)["risk"], "No Travel")

    def test_missing_weather_is_not_scored(self):
        result = assess_checkpoint(None, 40000)

        self.assertIsNone(result["risk"])
        self.assertTrue(result["reasons"])

    def test_all_rain_and_snow_boundaries(self):
        cases = [
            (classify_rain, 0.10, "Low", "Moderate"),
            (classify_rain, 0.25, "Moderate", "High"),
            (classify_rain, 0.50, "High", "Severe"),
            (classify_snow, 0.5, "Low", "Moderate"),
            (classify_snow, 1.0, "Moderate", "High"),
            (classify_snow, 2.0, "High", "Severe"),
        ]

        for classify, boundary, below_risk, at_risk in cases:
            with self.subTest(measure=classify.__name__, boundary=boundary):
                just_below = math.nextafter(boundary, -math.inf)

                self.assertEqual(classify(just_below), below_risk)
                self.assertEqual(classify(boundary), at_risk)

class RouteRankingTests(SimpleTestCase):
    def make_route(self, severe=0, high=0, average=0, travel_time=100):
        return {
            "risk_summary": {
                "eligible": True,
                "miles_by_risk": {
                    "Severe": severe,
                    "High": high,
                },
                "distance_weighted_average": average,
            },
            "provider_summary": {
                "travelTimeInSeconds": travel_time,
            },
        }

    def test_ranking_criteria_in_order(self):
        cases = [
            (
                self.make_route(severe=1, high=10),
                self.make_route(severe=2, high=0),
                "Severe",
            ),
            (
                self.make_route(severe=1, high=1),
                self.make_route(severe=1, high=2),
                "High",
            ),
            (
                self.make_route(average=1.000000001),
                self.make_route(average=1.000000002),
                "average",
            ),
            (
                self.make_route(travel_time=100),
                self.make_route(travel_time=101),
                "time",
            ),
        ]

        for winner, other, expected_reason in cases:
            with self.subTest(criterion=expected_reason):
                result = recommend_route([other, winner])

                self.assertEqual(result["recommended_index"], 1)
                self.assertIn(expected_reason, result["explanation"])

    def test_tied_routes(self):
        result = recommend_route([self.make_route(), self.make_route()])

        self.assertEqual(result["tied_indices"], [0, 1])
        self.assertIn("tied", result["explanation"])

    def test_no_eligible_routes(self):
        route = self.make_route()
        route["risk_summary"]["eligible"] = False

        result = recommend_route([route])

        self.assertIsNone(result["recommended_index"])

    def test_no_travel_destination_blocks_route(self):
        safe_weather = {
            "wind_mph": 10,
            "liquid_rain_in_per_hour": 0,
            "snowfall_in_per_hour": 0,
        }

        destination_weather = {
            **safe_weather,
            "wind_mph": 55,
        }

        route = {
            "checkpoints": [
                {"weather": safe_weather},
                {"weather": destination_weather},
            ],
            "segments": [
                {
                    "start_checkpoint": 0,
                    "end_checkpoint": 1,
                    "distance_miles": 2.5,
                }
            ],
        }

        result = assess_route(route, cargo_weight_lb=30000)

        self.assertFalse(result["risk_summary"]["eligible"])
        self.assertEqual(
            result["risk_summary"]["miles_by_risk"]["Low"],
            2.5,
        )
        self.assertIsNone(
            result["risk_summary"]["distance_weighted_average"]
        )

    def test_short_final_segment_uses_actual_distance(self):
        points = [
            {"latitude": 0, "longitude": 0},
            {"latitude": 0, "longitude": 0.3},
        ]

        checkpoints = sample_route(points, spacing_miles=10)

        self.assertEqual(len(checkpoints), 4)
        self.assertEqual(checkpoints[-1]["longitude"], 0.3)

        final_segment = (
            checkpoints[-1]["distance_miles"]
            - checkpoints[-2]["distance_miles"]
        )

        self.assertAlmostEqual(final_segment, 0.7280257, places=6)

    def test_missing_checkpoint_weather_blocks_route(self):
        safe_weather = {
            "wind_mph": 10,
            "liquid_rain_in_per_hour": 0,
            "snowfall_in_per_hour": 0,
        }

        route = {
            "checkpoints": [
                {"weather": None},
                {"weather": safe_weather},
            ],
            "segments": [
                {
                    "start_checkpoint": 0,
                    "end_checkpoint": 1,
                    "distance_miles": 2.5,
                }
            ],
        }

        result = assess_route(route, cargo_weight_lb=30000)

        self.assertFalse(result["risk_summary"]["eligible"])
        self.assertEqual(result["risk_summary"]["unscored_miles"], 2.5)
        self.assertIsNone(result["risk_summary"]["distance_weighted_average"])