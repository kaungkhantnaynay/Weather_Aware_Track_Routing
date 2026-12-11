import json
import logging
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


logger = logging.getLogger(__name__)

MAX_LOCATIONS_PER_REQUEST = 50


def get_forecasts(locations):
    """Request hourly forecasts for a bounded list of locations."""
    if not 1 <= len(locations) <= MAX_LOCATIONS_PER_REQUEST:
        raise ValueError("Request between 1 and 50 forecast locations.")

    parameters = {
        "latitude": ",".join(str(location["latitude"]) for location in locations),
        "longitude": ",".join(str(location["longitude"]) for location in locations),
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
        logger.warning("Open-Meteo HTTP %s for %s locations", error.code, len(locations))
        raise
    except (URLError, TimeoutError) as error:
        logger.warning("Open-Meteo connection failure: %s", type(error).__name__)
        raise

    # Open-Meteo returns an object for one location and a list for several.
    forecasts = data if isinstance(data, list) else [data]

    if len(forecasts) != len(locations):
        raise ValueError("Weather provider returned an unexpected location count.")

    expected_units = {
        "wind_speed_10m": "mp/h",
        "rain": "inch",
        "showers": "inch",
        "snowfall": "inch",
    }

    for forecast in forecasts:
        units = forecast.get("hourly_units", {})

        if any(units.get(name) != unit for name, unit in expected_units.items()):
            raise ValueError("Weather provider returned unexpected units.")

    return forecasts
