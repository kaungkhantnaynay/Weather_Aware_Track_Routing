import json
import os
from urllib.parse import quote, urlencode
from urllib.request import urlopen
from datetime import timezone

class TomTomKeyMissing(Exception):
    pass

def search_cities(query):
    api_key = os.environ.get("TOMTOM_API_KEY")

    if not api_key:
        raise TomTomKeyMissing("TomTom API key is missing.")

    encoded_query = quote(query, safe="")
    base_url = f"https://api.tomtom.com/search/2/search/{encoded_query}.json"

    parameters = {
        "key": api_key,
        "countrySet": "US",
        "entityTypeSet": "Municipality",
        "limit": 5,
    }

    url = f"{base_url}?{urlencode(parameters)}"

    with urlopen(url, timeout=15) as response:
        return json.load(response)

def get_truck_routes(origin, destination, departure=None):
    api_key = os.environ.get("TOMTOM_API_KEY")

    if not api_key:
        raise TomTomKeyMissing("TomTom API key is missing.")

    origin_string = f"{origin['latitude']},{origin['longitude']}"
    destination_string = f"{destination['latitude']},{destination['longitude']}"

    base_url = (
        "https://api.tomtom.com/routing/1/calculateRoute/"
        f"{origin_string}:{destination_string}/json"
    )

    parameters = {
        "key": api_key,
        "travelMode": "truck",
        "maxAlternatives": 2,
        "extendedRouteRepresentation": "travelTime",
    }

    if departure is not None:
        if departure.tzinfo is None or departure.utcoffset() is None:
            raise ValueError("Departure must include a time zone.")

        departure_utc = departure.astimezone(timezone.utc)
        parameters["departAt"] = departure_utc.isoformat()

    url = f"{base_url}?{urlencode(parameters)}"

    with urlopen(url, timeout=15) as response:
        return json.load(response)