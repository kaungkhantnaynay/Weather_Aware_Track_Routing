import math


def classify_wind(wind_mph):
    if wind_mph < 25:
        return "Low"
    if wind_mph < 35:
        return "Moderate"
    if wind_mph < 45:
        return "High"
    if wind_mph < 55:
        return "Severe"
    return "No Travel"


def classify_rain(rain_in_per_hour):
    if rain_in_per_hour < 0.10:
        return "Low"
    if rain_in_per_hour < 0.25:
        return "Moderate"
    if rain_in_per_hour < 0.50:
        return "High"
    if rain_in_per_hour <= 1.00:
        return "Severe"
    return "No Travel"


def classify_snow(snow_in_per_hour):
    if snow_in_per_hour < 0.5:
        return "Low"
    if snow_in_per_hour < 1:
        return "Moderate"
    if snow_in_per_hour < 2:
        return "High"
    if snow_in_per_hour <= 3:
        return "Severe"
    return "No Travel"


def classify_weather(wind_mph, rain_in_per_hour, snow_in_per_hour):
    """Classify complete weather values without rounding them."""
    values = (wind_mph, rain_in_per_hour, snow_in_per_hour)

    if any(value is None for value in values):
        return None

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
        for value in values
    ):
        raise ValueError("Weather values must be finite, non-negative numbers.")

    return {
        "wind": classify_wind(wind_mph),
        "rain": classify_rain(rain_in_per_hour),
        "snow": classify_snow(snow_in_per_hour),
    }

RISK_LEVELS = ("Low", "Moderate", "High", "Severe", "No Travel")


def assess_checkpoint(weather, cargo_weight_lb):
    """Return the highest checkpoint risk and the reasons for it."""
    if (
        isinstance(cargo_weight_lb, bool)
        or not isinstance(cargo_weight_lb, (int, float))
        or not math.isfinite(cargo_weight_lb)
        or cargo_weight_lb <= 0
    ):
        raise ValueError("Cargo weight must be a positive, finite number.")

    if weather is None:
        return {
            "risk": None,
            "reasons": ["Required weather forecast is unavailable."],
        }

    wind = weather.get("wind_mph")
    rain = weather.get("liquid_rain_in_per_hour")
    snow = weather.get("snowfall_in_per_hour")

    categories = classify_weather(wind, rain, snow)

    if categories is None:
        return {
            "risk": None,
            "reasons": ["Required weather forecast is incomplete."],
        }

    applicable_risks = list(categories.values())

    reasons = [
        f"Wind: {categories['wind']}",
        f"Rain: {categories['rain']}",
        f"Snow: {categories['snow']}",
    ]

    if 35 <= wind < 45 and cargo_weight_lb > 40000:
        applicable_risks.append("Severe")
        reasons.append("Wind is at least 35 mph and cargo exceeds 40,000 lb.")

    if 45 <= wind < 55 and cargo_weight_lb > 30000:
        applicable_risks.append("No Travel")
        reasons.append("Wind is at least 45 mph and cargo exceeds 30,000 lb.")

    highest_risk = max(applicable_risks, key=RISK_LEVELS.index)

    return {
        "risk": highest_risk,
        "reasons": reasons,
    }

def assess_route(route, cargo_weight_lb):
    """Assess checkpoints and summarize risk across route segments."""
    checkpoints = []

    for checkpoint in route["checkpoints"]:
        assessment = assess_checkpoint(
            checkpoint.get("weather"),
            cargo_weight_lb,
        )
        checkpoints.append({**checkpoint, "assessment": assessment})

    reasons = []

    if any(checkpoint["assessment"]["risk"] is None for checkpoint in checkpoints):
        reasons.append("Required weather is unavailable for a checkpoint.")

    if any(
        checkpoint["assessment"]["risk"] == "No Travel"
        for checkpoint in checkpoints
    ):
        reasons.append("At least one checkpoint is No Travel.")

    eligible = not reasons

    miles_by_risk = {level: 0.0 for level in RISK_LEVELS}
    unscored_miles = 0.0
    weighted_total = 0.0
    total_miles = 0.0
    segments = []

    for segment in route["segments"]:
        start_index = segment["start_checkpoint"]
        risk = checkpoints[start_index]["assessment"]["risk"]
        miles = segment["distance_miles"]

        total_miles += miles

        if risk is None:
            unscored_miles += miles
        else:
            miles_by_risk[risk] += miles

            if risk != "No Travel":
                weighted_total += miles * RISK_LEVELS.index(risk)

        segments.append({**segment, "risk": risk})

    if total_miles <= 0:
        eligible = False
        reasons.append("Route has no measurable distance.")    

    average_risk = None
    if eligible and total_miles > 0:
        average_risk = weighted_total / total_miles

    return {
        **route,
        "checkpoints": checkpoints,
        "segments": segments,
        "risk_summary": {
            "eligible": eligible,
            "exclusion_reasons": reasons,
            "miles_by_risk": miles_by_risk,
            "unscored_miles": unscored_miles,
            "distance_weighted_average": average_risk,
        },
    }

def recommend_route(routes):
    """Rank eligible routes and explain the result."""
    eligible = [
        (index, route)
        for index, route in enumerate(routes)
        if route["risk_summary"]["eligible"]
    ]

    if not eligible:
        return {
            "recommended_index": None,
            "tied_indices": [],
            "explanation": "No route is eligible for recommendation.",
        }

    def ranking_values(route):
        summary = route["risk_summary"]
        return (
            summary["miles_by_risk"]["Severe"],
            summary["miles_by_risk"]["High"],
            summary["distance_weighted_average"],
            route["provider_summary"]["travelTimeInSeconds"],
        )

    eligible.sort(key=lambda item: ranking_values(item[1]))

    winner_index, winner = eligible[0]
    winner_values = ranking_values(winner)

    tied_indices = [
        index
        for index, route in eligible
        if ranking_values(route) == winner_values
    ]

    if len(tied_indices) > 1:
        explanation = "The eligible routes are tied on all ranking criteria."
    elif len(eligible) == 1:
        explanation = "This is the only eligible route."
    else:
        runner_up_values = ranking_values(eligible[1][1])

        criteria = (
            "fewer Severe miles",
            "fewer High miles",
            "a lower distance-weighted average risk",
            "a shorter travel time",
        )

        for index, criterion in enumerate(criteria):
            if winner_values[index] != runner_up_values[index]:
                explanation = f"This route has {criterion}."
                break

    return {
        "recommended_index": winner_index,
        "tied_indices": tied_indices,
        "explanation": explanation,
    }