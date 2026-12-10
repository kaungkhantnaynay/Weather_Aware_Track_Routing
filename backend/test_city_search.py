import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import urlopen


api_key = os.environ.get("TOMTOM_API_KEY")

if not api_key:
    raise SystemExit("TomTom API key is missing from the environment.")

city = "Dallas"

base_url = f"https://api.tomtom.com/search/2/search/{quote(city)}.json"

parameters = {
    "key": api_key,
    "countrySet": "US",
    "entityTypeSet": "Municipality",
    "limit": 5,
}

url = f"{base_url}?{urlencode(parameters)}"

try:
    with urlopen(url, timeout=15) as response:
        data = json.load(response)
except HTTPError as error:
    raise SystemExit(f"TomTom returned HTTP {error.code}. Check API access.")
except URLError as error:
    raise SystemExit(f"Could not reach TomTom: {error.reason}")

results = data.get("results", [])
print(f"Cities returned: {len(results)}")

for result in results:
    address = result.get("address", {})
    position = result.get("position", {})

    print(
        f"{address.get('freeformAddress', 'Unknown location')}: "
        f"{position.get('lat')}, {position.get('lon')}"
    )