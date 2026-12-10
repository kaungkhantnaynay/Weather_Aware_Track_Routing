import math
from datetime import datetime


def parse_trip_input(data):
    """Validate trip input and return values for the trip service."""

    numeric_fields = (
        "origin_latitude",
        "origin_longitude",
        "destination_latitude",
        "destination_longitude",
        "cargo_weight_lb",
        "spacing_miles",
    )

    if any(isinstance(data.get(field), bool) for field in numeric_fields):
        raise ValueError("Numeric trip fields cannot be true or false.")

    try:
        origin = {
            "latitude": float(data["origin_latitude"]),
            "longitude": float(data["origin_longitude"]),
        }
        destination = {
            "latitude": float(data["destination_latitude"]),
            "longitude": float(data["destination_longitude"]),
        }
        cargo_weight_lb = float(data["cargo_weight_lb"])
        spacing_miles = float(data["spacing_miles"])
        departure = datetime.fromisoformat(data["departure"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Provide all trip fields in the expected format.")

    for location in (origin, destination):
        latitude = location["latitude"]
        longitude = location["longitude"]

        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            raise ValueError("Coordinates are outside the valid range.")

    if origin == destination:
        raise ValueError("Origin and destination must be different.")

    if not math.isfinite(cargo_weight_lb) or cargo_weight_lb <= 0:
        raise ValueError("Cargo weight must be greater than zero.")

    if not math.isfinite(spacing_miles) or spacing_miles not in (10, 25, 50):
        raise ValueError("Checkpoint spacing must be 10, 25, or 50 miles.")

    if departure.tzinfo is None or departure.utcoffset() is None:
        raise ValueError("Departure must include a time zone.")

    return {
        "origin": origin,
        "destination": destination,
        "departure": departure,
        "cargo_weight_lb": cargo_weight_lb,
        "spacing_miles": spacing_miles,
    }