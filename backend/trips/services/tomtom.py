import json
import os
from urllib.parse import quote, urlencode
from urllib.request import urlopen
from datetime import timezone

class TomTomKeyMissing(Exception):
    pass

def _request_json(base_url, parameters):
    api_key = os.environ.get("TOMTOM_API_KEY")

    if not api_key:
        raise TomTomKeyMissing("TomTom API key is missing.")

    url = base_url + "?" + urlencode({**parameters, "key": api_key})

    with urlopen(url, timeout=15) as response:
        return json.load(response)


def search_cities(query):
    encoded_query = quote(query, safe="")
    base_url = f"https://api.tomtom.com/search/2/search/{encoded_query}.json"

    parameters = {
        "countrySet": "US",
        "entityTypeSet": "Municipality",
        "limit": 5,
    }

    return _request_json(base_url, parameters)

def get_truck_routes(origin, destination, departure=None):
    origin_string = f"{origin['latitude']},{origin['longitude']}"
    destination_string = f"{destination['latitude']},{destination['longitude']}"

    base_url = (
        "https://api.tomtom.com/routing/1/calculateRoute/"
        f"{origin_string}:{destination_string}/json"
    )

    parameters = {
        "travelMode": "truck",
        "maxAlternatives": 2,
        "extendedRouteRepresentation": "travelTime",
    }

    if departure is not None:
        if departure.tzinfo is None or departure.utcoffset() is None:
            raise ValueError("Departure must include a time zone.")

        departure_utc = departure.astimezone(timezone.utc)
        parameters["departAt"] = departure_utc.isoformat()

    return _request_json(base_url, parameters)
