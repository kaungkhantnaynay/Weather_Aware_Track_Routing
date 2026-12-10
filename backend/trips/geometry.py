import math
from bisect import bisect_right
from datetime import timedelta, timezone

EARTH_RADIUS_MILES = 3958.7613


def distance_miles(start, end):
    """Calculate the distance between two latitude/longitude points."""
    latitude_1 = math.radians(start["latitude"])
    latitude_2 = math.radians(end["latitude"])

    latitude_difference = latitude_2 - latitude_1
    longitude_difference = math.radians(
        end["longitude"] - start["longitude"]
    )

    haversine = (
        math.sin(latitude_difference / 2) ** 2
        + math.cos(latitude_1)
        * math.cos(latitude_2)
        * math.sin(longitude_difference / 2) ** 2
    )

    central_angle = 2 * math.asin(math.sqrt(min(1, haversine)))
    return EARTH_RADIUS_MILES * central_angle

def sample_route(points, spacing_miles):
    """Sample route points at regular distances and include the destination."""
    if len(points) < 2:
        raise ValueError("A route needs at least two geometry points.")

    if not math.isfinite(spacing_miles) or spacing_miles <= 0:
        raise ValueError("Checkpoint spacing must be greater than zero.")

    checkpoints = [
        {
            "latitude": points[0]["latitude"],
            "longitude": points[0]["longitude"],
            "distance_miles": 0.0,
            "point_index": 0,
            "segment_fraction": 0.0,
        }
    ]

    distance_so_far = 0.0
    next_checkpoint_distance = spacing_miles

    for point_index, (start, end) in enumerate(zip(points, points[1:])):
        segment_length = distance_miles(start, end)

        if segment_length == 0:
            continue

        segment_end_distance = distance_so_far + segment_length

        while next_checkpoint_distance < segment_end_distance:
            fraction = (
                (next_checkpoint_distance - distance_so_far)
                / segment_length
            )

            checkpoints.append(
                {
                    "latitude": start["latitude"]
                    + fraction * (end["latitude"] - start["latitude"]),
                    "longitude": start["longitude"]
                    + fraction * (end["longitude"] - start["longitude"]),
                    "distance_miles": next_checkpoint_distance,
                    "point_index": point_index,
                    "segment_fraction": fraction,
                }
            )

            next_checkpoint_distance += spacing_miles

        distance_so_far = segment_end_distance

    destination = points[-1]

    # Avoid adding the destination twice if it falls on a checkpoint.
    if math.isclose(
        checkpoints[-1]["distance_miles"],
        distance_so_far,
        rel_tol=0,
        abs_tol=1e-9,
    ):
        checkpoints[-1]["latitude"] = destination["latitude"]
        checkpoints[-1]["longitude"] = destination["longitude"]
        checkpoints[-1]["point_index"] = len(points) - 1
        checkpoints[-1]["segment_fraction"] = 0.0
    else:
        checkpoints.append(
            {
                "latitude": destination["latitude"],
                "longitude": destination["longitude"],
                "distance_miles": distance_so_far,
                "point_index": len(points) - 1,
                "segment_fraction": 0.0,
            }
        )

    return checkpoints

def add_checkpoint_times(points, checkpoints, progress):
    """Add estimated elapsed seconds using TomTom's progress points."""
    if not progress:
        raise ValueError("Route has no travel-time progress points.")

    progress_indices = [item["pointIndex"] for item in progress]
    progress_times = [item["travelTimeInSeconds"] for item in progress]

    if progress_indices[0] != 0 or progress_indices[-1] != len(points) - 1:
        raise ValueError("Progress points must cover the full route.")

    if any(
        current <= previous
        for previous, current in zip(progress_indices, progress_indices[1:])
    ):
        raise ValueError("Progress point indices must be increasing.")

    if any(
        current < previous
        for previous, current in zip(progress_times, progress_times[1:])
    ):
        raise ValueError("Progress travel times must be increasing.")

    # Measure distance along the geometry at each route point.
    cumulative_distances = [0.0]

    for start, end in zip(points, points[1:]):
        cumulative_distances.append(
            cumulative_distances[-1] + distance_miles(start, end)
        )

    timed_checkpoints = []

    for checkpoint in checkpoints:
        point_index = checkpoint["point_index"]
        fraction = checkpoint["segment_fraction"]

        if point_index == len(points) - 1:
            elapsed_seconds = progress_times[-1]
        else:
            right = bisect_right(progress_indices, point_index)

            if right == 0 or right >= len(progress_indices):
                raise ValueError("Checkpoint is outside progress coverage.")

            left = right - 1
            left_index = progress_indices[left]
            right_index = progress_indices[right]

            checkpoint_distance = cumulative_distances[point_index] + (
                fraction
                * (cumulative_distances[point_index + 1]
                   - cumulative_distances[point_index])
            )

            left_distance = cumulative_distances[left_index]
            right_distance = cumulative_distances[right_index]
            interval_distance = right_distance - left_distance

            if interval_distance <= 0:
                raise ValueError("Progress interval has no geometry distance.")

            interval_fraction = (
                (checkpoint_distance - left_distance) / interval_distance
            )

            elapsed_seconds = progress_times[left] + (
                interval_fraction
                * (progress_times[right] - progress_times[left])
            )

        timed_checkpoints.append(
            {**checkpoint, "elapsed_seconds": elapsed_seconds}
        )

    return timed_checkpoints

def add_checkpoint_etas(checkpoints, departure):
    """Add UTC arrival times to checkpoints with elapsed travel seconds."""
    if departure.tzinfo is None or departure.utcoffset() is None:
        raise ValueError("Departure must include a time zone.")

    departure_utc = departure.astimezone(timezone.utc)

    return [
        {
            **checkpoint,
            "eta_utc": departure_utc
            + timedelta(seconds=checkpoint["elapsed_seconds"]),
        }
        for checkpoint in checkpoints
    ]