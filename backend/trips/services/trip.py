from urllib.error import HTTPError, URLError
from ..overlay import corridor_overlay
from ..geometry import (
    add_checkpoint_etas,
    add_checkpoint_times,
    sample_route,
)
from ..weather import add_checkpoint_weather
from .tomtom import get_truck_routes
from ..risk import assess_route, recommend_route


MAX_CHECKPOINTS_PER_ROUTE = 300


def build_trip(origin, destination, departure, spacing_miles, cargo_weight_lb):
    """Build route and checkpoint data for a validated trip request."""
    if spacing_miles not in (10, 25, 50):
        raise ValueError("Checkpoint spacing must be 10, 25, or 50 miles.")

    provider_data = get_truck_routes(origin, destination, departure)
    provider_routes = provider_data.get("routes", [])

    if len(provider_routes) > 3:
        raise ValueError("Routing provider returned too many routes.")

    routes = []

    for provider_route in provider_routes:
        points = [
            point
            for leg in provider_route["legs"]
            for point in leg["points"]
        ]

        checkpoints = sample_route(points, spacing_miles)

        if len(checkpoints) > MAX_CHECKPOINTS_PER_ROUTE:
            raise ValueError(
                "Route has too many checkpoints. Try a shorter trip "
                "or larger checkpoint spacing."
            )

        progress = provider_route.get("progress") or [
            {"pointIndex": 0, "travelTimeInSeconds": 0},
            {"pointIndex": len(points) - 1, "travelTimeInSeconds": provider_route["summary"]["travelTimeInSeconds"]},
        ]
        checkpoints = add_checkpoint_times(
            points,
            checkpoints,
            progress,
        )
        checkpoints = add_checkpoint_etas(checkpoints, departure)
        segments = [
            {
                "start_checkpoint": index,
                "end_checkpoint": index + 1,
                "distance_miles": (
                    checkpoints[index + 1]["distance_miles"]
                    - checkpoint["distance_miles"]
                ),
            }
            for index, checkpoint in enumerate(checkpoints[:-1])
        ]

        route = {
            "geometry": points,
            "provider_summary": provider_route["summary"],
            "checkpoints": checkpoints,
            "segments": segments,
        }

        routes.append(route)

    all_checkpoints = [point for route in routes for point in route["checkpoints"]]
    weather_error = None
    try:
        timed_weather = add_checkpoint_weather(all_checkpoints)
    except (URLError, TimeoutError, KeyError, ValueError, TypeError, IndexError) as error:
        timed_weather = [{**point, "weather": None} for point in all_checkpoints]
        weather_error = "Checkpoint forecasts are unavailable. Please try again later."
        if isinstance(error, HTTPError) and error.code == 429:
            weather_error = (
                "Open-Meteo is rate-limiting weather requests. "
                "Please wait at least one minute before trying again. "
                "The provider may require a longer reset period."
            )

    offset = 0
    for route in routes:
        count = len(route["checkpoints"])
        route["checkpoints"] = timed_weather[offset:offset + count]
        offset += count
    routes = [assess_route(route, cargo_weight_lb) for route in routes]
    recommendation = recommend_route(routes)
    if weather_error:
        recommendation["explanation"] += " " + weather_error

    return {
        "overlay": corridor_overlay(routes),
        "route_count": len(routes),
        "routes": routes,
        "recommendation": recommendation,
    }
