import json
import logging
import os
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from django.core.cache import cache
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


logger = logging.getLogger(__name__)

MAX_LOCATIONS_PER_REQUEST = 50
RATE_LIMIT_CACHE_KEY = "open-meteo:retry-after"


def get_forecasts(locations):
    """Request hourly forecasts for a bounded list of locations."""
    if not 1 <= len(locations) <= MAX_LOCATIONS_PER_REQUEST:
        raise ValueError("Request between 1 and 50 forecast locations.")

    retry_at = cache.get(RATE_LIMIT_CACHE_KEY, 0)
    if retry_at > time.time():
        raise HTTPError(
            "https://api.open-meteo.com/v1/forecast", 429,
            "Weather provider is rate-limited. Please try again later.",
            {"Retry-After": str(int(retry_at - time.time()) + 1)}, None,
        )

    parameters = {
        "latitude": ",".join(str(location["latitude"]) for location in locations),
        "longitude": ",".join(str(location["longitude"]) for location in locations),
        "hourly": "wind_speed_10m,rain,showers,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "forecast_days": 4,
    }

    endpoint = os.environ.get("WEATHER_PROXY_URL", "").strip()
    headers = {"User-Agent": "Routecast/1.0 (weather forecast service)"}
    if endpoint:
        parsed = urlsplit(endpoint)
        token = os.environ.get("WEATHER_PROXY_TOKEN", "")
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or not parsed.hostname.endswith(".workers.dev")
            or parsed.path != "/forecast"
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
            or parsed.port
            or not token
        ):
            raise ValueError("Configure the Worker HTTPS /forecast URL and WEATHER_PROXY_TOKEN.")
        headers["Authorization"] = f"Bearer {token}"
    else:
        endpoint = "https://api.open-meteo.com/v1/forecast"

    url = endpoint + "?" + urlencode(parameters)
    request = Request(url, headers=headers)

    try:
        with urlopen(request, timeout=15) as response:
            data = json.load(response)
    except HTTPError as error:
        logger.warning("Open-Meteo HTTP %s for %s locations", error.code, len(locations))
        if error.code == 429:
            retry_after = error.headers.get("Retry-After", "60")
            try:
                delay = float(retry_after)
            except ValueError:
                try:
                    delay = (parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)).total_seconds()
                except (TypeError, ValueError, OverflowError):
                    delay = 60
            delay = max(60, delay)
            cache.set(RATE_LIMIT_CACHE_KEY, time.time() + delay, timeout=delay)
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
