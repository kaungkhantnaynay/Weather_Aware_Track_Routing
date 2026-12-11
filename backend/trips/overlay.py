from datetime import datetime, timedelta, timezone
from math import floor
from urllib.error import URLError

from .weather import forecast_key, forecasts_for_locations, liquid_rain


def corridor_overlay(routes, now=None):
    """Cover road geometry with at most 48 occupied latitude/longitude cells."""
    start = (now or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0)
    hours = [start + timedelta(hours=i) for i in range(49)]
    geometries = [route["geometry"] for route in routes]
    size = 0.25
    while True:
        cells = sorted({(floor(p["latitude"] / size), floor(p["longitude"] / size)) for geometry in geometries for p in geometry})
        if len(cells) <= 48:
            break
        size *= 2

    locations = [
        {"latitude": min(90, (row + 0.5) * size), "longitude": min(180, (col + 0.5) * size)}
        for row, col in cells
    ]
    result = {"hours": hours, "cells": [], "source": "Open-Meteo"}
    try:
        forecasts = forecasts_for_locations(locations)
        for (row, col), location in zip(cells, locations):
            hourly = forecasts[forecast_key(location)]["hourly"]
            by_time = {
                timestamp: liquid_rain(rain, showers)
                for timestamp, rain, showers in zip(hourly["time"], hourly["rain"], hourly["showers"], strict=True)
            }
            result["cells"].append({
                "bounds": [[row * size, col * size], [(row + 1) * size, (col + 1) * size]],
                "rain": [by_time.get(hour.strftime("%Y-%m-%dT%H:%M")) for hour in hours],
            })
    except (URLError, TimeoutError, KeyError, ValueError, TypeError):
        result.update(cells=[], error="Corridor precipitation is unavailable. Compare again to retry.")
    return result
