from bisect import bisect_left
from datetime import datetime, timezone
from .services.open_meteo import MAX_LOCATIONS_PER_REQUEST, get_forecasts
from django.core.cache import cache


def match_checkpoint_weather(eta, forecast):
    """Match a checkpoint ETA to the first forecast hour at or after it."""
    if eta.tzinfo is None or eta.utcoffset() is None:
        raise ValueError("Checkpoint ETA must include a time zone.")

    if forecast.get("timezone") not in ("GMT", "UTC"):
        raise ValueError("Forecast must use UTC or GMT.")

    hourly = forecast["hourly"]
    forecast_times = [
        datetime.fromisoformat(value).replace(tzinfo=timezone.utc)
        for value in hourly["time"]
    ]

    eta_utc = eta.astimezone(timezone.utc)
    index = bisect_left(forecast_times, eta_utc)

    if index == len(forecast_times):
        return None

    # A forecast outside the available range must not be treated as zero.
    if eta_utc < forecast_times[0]:
        return None

    rain = hourly["rain"][index]
    showers = hourly["showers"][index]
    wind = hourly["wind_speed_10m"][index]
    snowfall = hourly["snowfall"][index]

    liquid_rain = None
    if rain is not None and showers is not None:
        liquid_rain = rain + showers

    return {
        "forecast_time_utc": forecast_times[index],
        "wind_mph": wind,
        "liquid_rain_in_per_hour": liquid_rain,
        "snowfall_in_per_hour": snowfall,
        "source": "Open-Meteo",
    }

def add_checkpoint_weather(checkpoints):
    """Fetch, cache, and match a forecast for each checkpoint."""
    if not checkpoints:
        return []

    forecasts_by_key = {}
    missing_locations = {}

    for checkpoint in checkpoints:
        latitude = checkpoint["latitude"]
        longitude = checkpoint["longitude"]
        key = f"weather:{latitude}:{longitude}"

        if key in forecasts_by_key or key in missing_locations:
            continue

        forecast = cache.get(key)

        if forecast is not None:
            forecasts_by_key[key] = forecast
        else:
            missing_locations[key] = {
                "latitude": latitude,
                "longitude": longitude,
            }

    missing_items = list(missing_locations.items())

    for start in range(0, len(missing_items), MAX_LOCATIONS_PER_REQUEST):
        batch = missing_items[start : start + MAX_LOCATIONS_PER_REQUEST]
        forecasts = get_forecasts([location for _, location in batch])

        for (key, _), forecast in zip(batch, forecasts):
            forecasts_by_key[key] = forecast
            cache.set(key, forecast, timeout=15 * 60)

    result = []

    for checkpoint in checkpoints:
        key = f"weather:{checkpoint['latitude']}:{checkpoint['longitude']}"
        weather = match_checkpoint_weather(
            checkpoint["eta_utc"],
            forecasts_by_key[key],
        )

        result.append({**checkpoint, "weather": weather})

    return result