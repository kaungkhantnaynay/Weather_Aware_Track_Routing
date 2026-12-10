import json
import os
from urllib.parse import quote, urlencode
from urllib.request import urlopen


def search_cities(query):
    api_key = os.environ.get("TOMTOM_API_KEY")

    if not api_key:
        raise RuntimeError("TomTom API key is missing.")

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