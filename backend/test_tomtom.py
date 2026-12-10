import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


api_key = os.environ.get("TOMTOM_API_KEY")

if not api_key:
    raise SystemExit("TomTom API key is missing from the environment.")

# Example trip: Dallas, Texas to Austin, Texas.
origin = "32.7767,-96.7970"
destination = "30.2672,-97.7431"

base_url = (
    "https://api.tomtom.com/routing/1/calculateRoute/"
    f"{origin}:{destination}/json"
)

parameters = {
    "key": api_key,
    "travelMode": "truck",
    "maxAlternatives": 2,
    "extendedRouteRepresentation": "travelTime",
}

url = f"{base_url}?{urlencode(parameters)}"

try:
    with urlopen(url, timeout=15) as response:
        data = json.load(response)
except HTTPError as error:
    raise SystemExit(f"TomTom returned HTTP {error.code}. Check API access.")
except URLError as error:
    raise SystemExit(f"Could not reach TomTom: {error.reason}")

routes = data.get("routes", [])
print(f"Routes returned: {len(routes)}")

route_geometries = []

for index, route in enumerate(routes, start=1):
    summary = route["summary"]
    points = [
        point
        for leg in route["legs"]
        for point in leg["points"]
    ]
    geometry = tuple(
        (point["latitude"], point["longitude"])
            for point in points
        )
    route_geometries.append(geometry)

    print(f"  First point fields: {list(points[0].keys())}")

    print(f"\nRoute {index}")
    print(f"  Distance: {summary['lengthInMeters']} meters")
    print(f"  Travel time: {summary['travelTimeInSeconds']} seconds")
    print(f"  Geometry points: {len(points)}")

    progress = route.get("progress", [])
    print(f"  Progress points: {len(progress)}")

    if progress:
        print(f"  First progress point: {progress[0]}")
        print(f"  Last progress point: {progress[-1]}")

print(f"\nDistinct geometry sequences: {len(set(route_geometries))}")