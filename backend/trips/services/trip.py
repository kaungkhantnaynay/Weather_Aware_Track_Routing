from ..geometry import (
    add_checkpoint_etas,
    add_checkpoint_times,
    sample_route,
)
from ..weather import add_checkpoint_weather
from .tomtom import get_truck_routes


MAX_CHECKPOINTS_PER_ROUTE = 300


def build_trip(origin, destination, departure, spacing_miles):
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

        checkpoints = add_checkpoint_times(
            points,
            checkpoints,
            provider_route.get("progress", []),
        )
        checkpoints = add_checkpoint_etas(checkpoints, departure)
        checkpoints = add_checkpoint_weather(checkpoints)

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

        routes.append(
            {
                "geometry": points,
                "provider_summary": provider_route["summary"],
                "checkpoints": checkpoints,
                "segments": segments,
            }
        )

    return {
        "route_count": len(routes),
        "routes": routes,
    }