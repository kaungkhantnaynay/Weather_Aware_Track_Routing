import json
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


# Dallas, Texas, from our city search.
parameters = {
    "latitude": 32.777976,
    "longitude": -96.796215,
    "hourly": "wind_speed_10m,rain,showers,snowfall",
    "wind_speed_unit": "mph",
    "precipitation_unit": "inch",
    "timezone": "GMT",
    "forecast_days": 4,
}

url = "https://api.open-meteo.com/v1/forecast?" + urlencode(parameters)

try:
    with urlopen(url, timeout=15) as response:
        data = json.load(response)
except HTTPError as error:
    raise SystemExit(f"Open-Meteo returned HTTP {error.code}.")
except URLError as error:
    raise SystemExit(f"Could not reach Open-Meteo: {error.reason}")

print("Timezone:", data.get("timezone"))
print("Hourly units:", data.get("hourly_units"))

hourly = data["hourly"]

for index in range(3):
    print(f"\nTime: {hourly['time'][index]} UTC")
    print(f"  Wind: {hourly['wind_speed_10m'][index]}")
    print(f"  Rain: {hourly['rain'][index]}")
    print(f"  Showers: {hourly['showers'][index]}")
    print(f"  Snowfall: {hourly['snowfall'][index]}")

current_hour = datetime.now(timezone.utc).replace(
    minute=0, second=0, microsecond=0
)

print("\nForecast coverage:")
for hours_ahead in (0, 24, 48):
    target = current_hour + timedelta(hours=hours_ahead)
    target_string = target.strftime("%Y-%m-%dT%H:%M")
    available = target_string in hourly["time"]

    print(f"  +{hours_ahead}h: {target_string} UTC — available: {available}")