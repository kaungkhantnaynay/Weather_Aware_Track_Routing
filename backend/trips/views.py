from json import JSONDecodeError
from urllib.error import HTTPError, URLError

from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .services.trip import build_trip
from .trip_input import parse_trip_input
from .services.tomtom import search_cities, TomTomKeyMissing, get_truck_routes
import math


@require_GET
def health_check(request):
    return JsonResponse({"status": "ok", "message": "Trips API is running"})


@require_GET
def city_search(request):
    query = request.GET.get("q", "").strip()

    if not 2 <= len(query) <= 100:
        return JsonResponse(
            {"error": "Enter a city name between 2 and 100 characters."},
            status=400,
        )

    try:
        data = search_cities(query)
    except TomTomKeyMissing:
        return JsonResponse(
            {"error": "City search is not configured on the server."},
            status=503,
        )
    except HTTPError as error:
        print(f"TomTom returned HTTP {error.code}")
        return JsonResponse(
            {"error": "City search is unavailable. Please try again."},
            status=502,
        )
    except URLError as error:
        print(f"TomTom connection failed: {error.reason}")
        return JsonResponse(
            {"error": "City search is unavailable. Please try again."},
            status=502,
        )
    except TimeoutError:
        print("TomTom request timed out")
        return JsonResponse(
            {"error": "City search timed out. Please try again."},
            status=502,
        )
    except (JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "City search received an invalid provider response. Please try again."},
            status=502,
        )

    cities = []

    for result in data.get("results", []):
        position = result.get("position", {})
        name = result.get("address", {}).get("freeformAddress")
        latitude = position.get("lat")
        longitude = position.get("lon")

        if name and latitude is not None and longitude is not None:
            cities.append(
                {
                    "name": name,
                    "latitude": latitude,
                    "longitude": longitude,
                }
            )

    return JsonResponse({"cities": cities})

@require_GET
def route_search(request):
    try:
        origin = {
            "latitude": float(request.GET["origin_lat"]),
            "longitude": float(request.GET["origin_lon"]),
        }
        destination = {
            "latitude": float(request.GET["destination_lat"]),
            "longitude": float(request.GET["destination_lon"]),
        }
    except (KeyError, ValueError):
        return JsonResponse(
            {"error": "Provide valid origin and destination coordinates."},
            status=400,
        )

    for location in (origin, destination):
        latitude = location["latitude"]
        longitude = location["longitude"]

        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            return JsonResponse(
                {"error": "Coordinates are outside the valid range."},
                status=400,
            )

    if origin == destination:
        return JsonResponse(
            {"error": "Origin and destination must be different."},
            status=400,
        )

    try:
        data = get_truck_routes(origin, destination)
    except TomTomKeyMissing:
        return JsonResponse(
            {"error": "Routing is not configured on the server."},
            status=503,
        )
    except (HTTPError, URLError, TimeoutError):
        return JsonResponse(
            {"error": "Routing is unavailable. Please try again."},
            status=502,
        )

    routes = data.get("routes", [])

    return JsonResponse({
        "route_count": len(routes),
        "routes": routes,
    })

@require_GET
def trip(request):
    if len(request.META.get("QUERY_STRING", "")) > 2048:
        return JsonResponse(
            {"error": "Trip request is too long."},
            status=400,
        )

    try:
        trip_data = parse_trip_input(request.GET)
    except ValueError as error:
        return JsonResponse({"error": str(error)}, status=400)

    try:
        result = build_trip(
            trip_data["origin"],
            trip_data["destination"],
            trip_data["departure"],
            trip_data["spacing_miles"],
            trip_data["cargo_weight_lb"],
        )
    except TomTomKeyMissing:
        return JsonResponse(
            {"error": "Routing is not configured on the server."},
            status=503,
        )
    except (HTTPError, URLError, TimeoutError):
        return JsonResponse(
            {"error": "A route or weather provider is unavailable. Try again."},
            status=502,
        )
    except (KeyError, TypeError, ValueError):
        return JsonResponse(
            {"error": "The trip could not be processed. Check the trip details."},
            status=422,
        )

    result["cargo_weight_lb"] = trip_data["cargo_weight_lb"]
    return JsonResponse(result)
