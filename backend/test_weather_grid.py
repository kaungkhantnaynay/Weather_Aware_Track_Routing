import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from datetime import datetime, timedelta, timezone


parameters = {
    # Three example points between Dallas and Austin.
    "latitude": "32.78,31.55,30.27",
    "longitude": "-96.80,-97.15,-97.74",
    "hourly": "rain,showers",
    "precipitation_unit": "inch",
    "timezone": "GMT",
    "forecast_days": 4,
}

url = "https://api.open-meteo.com/v1/forecast?" + urlencode(parameters)

try:
    with urlopen(url, timeout=15) as response:
        forecasts = json.load(response)
except HTTPError as error:
    raise SystemExit(f"Open-Meteo returned HTTP {error.code}.")
except URLError as error:
    raise SystemExit(f"Could not reach Open-Meteo: {error.reason}")

print(f"Forecast locations returned: {len(forecasts)}")

for forecast in forecasts:
    print(
        f"Location: {forecast['latitude']}, {forecast['longitude']} | "
        f"Hourly values: {len(forecast['hourly']['time'])}"
    )

current_hour = datetime.now(timezone.utc).replace(
    minute=0, second=0, microsecond=0
)

for index, forecast in enumerate(forecasts, start=1):
    times = forecast["hourly"]["time"]
    print(f"\nLocation {index} coverage:")

    for hours_ahead in (0, 24, 48):
        target = current_hour + timedelta(hours=hours_ahead)
        target_string = target.strftime("%Y-%m-%dT%H:%M")

        print(f"  +{hours_ahead}h: {target_string in times}")