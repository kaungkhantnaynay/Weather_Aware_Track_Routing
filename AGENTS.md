# Routecast project rules

These rules apply throughout the repository. Follow the assessment PDF for functional requirements and PROJECT_PLAN.md for delivery order and budget. Record implementation assumptions in README. Treat the dashboard mockup as a visual reference. Fleet management, accounts, alerts and reports are outside the assessment scope.

## Architecture and data

- Django owns provider calls requiring secrets, input validation, sampling, unit conversion, classification and ranking. React displays the API results and manages map interactions. Keep provider-specific response parsing separate from risk calculations.
- Use truck routing and request a primary route plus two alternatives. Show the actual count returned. Cargo weight is an input to weather risk. Only supply a routing provider’s gross vehicle weight when total vehicle weight is known.
- Measure along the route geometry. Include the destination and count the actual length of the last segment. Prefer cumulative provider travel times, otherwise document distance-proportional ETA estimation. Store UTC internally and label displayed times with their time zone.
- Use forecast wind speed in mph and hourly liquid rain and snowfall depth in inches per hour. Verify source units and hourly accumulation intervals, including whether rain and showers are separate fields. Do not substitute precipitation probability, total precipitation or gusts for the specified inputs.
- The map slider selects the overlay’s valid hour from now through +48 h. A checkpoint always shows weather at its ETA. Label both times and sources. Handle missing forecasts explicitly and never score them as zero risk.

## Risk and recommendation contract

Apply thresholds to unrounded values. For the PDF’s overlapping rain and snow boundaries, use the higher category at shared interior boundaries. Honor the explicit strict greater-than cutoffs for No Travel.

| Measure | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind mph | <25 | 25 to <35 | 35 to <45 | 45 to <55 | ≥55 |
| Rain in/h | <0.10 | 0.10 to <0.25 | 0.25 to <0.50 | 0.50 to 1.00 inclusive | >1.00 |
| Snow in/h | <0.5 | 0.5 to <1 | 1 to <2 | 2 to 3 inclusive | >3 |

- Wind from 35 to below 45 mph with cargo above 40,000 lb raises risk to at least Severe. Wind from 45 to below 55 mph with cargo above 30,000 lb means No Travel. At 55 mph or above every load is No Travel. Use the highest risk across all applicable rules.
- Assume each segment inherits its starting checkpoint’s risk. Inspect the destination separately. Exclude routes with any No Travel checkpoint or incomplete required forecasts from recommendation and explain why. When none qualify, show no recommendation.
- Compare eligible routes in this order: fewest Severe miles, fewest High miles, lowest distance-weighted average risk (Low=0 through Severe=3), shortest travel time. Count each segment once. Preserve full precision for ranking. Explain the first criterion that distinguishes the winner, or report a tie.

## Working and release rules

- Put private keys in environment variables. Commit only placeholder values in an example environment file. Restrict any required browser map token to the intended origin. Respect provider attribution and quotas, bound request sizes and timeouts, and cache forecasts for a documented interval.
- Keep errors actionable and sample data clearly labeled. Risk levels need text labels as well as color. Preserve keyboard access to trip inputs, route selection and forecast time.
- Verify threshold boundaries, cargo cutoffs, units, time matching, segment mileage and ranking after relevant changes. Before delivery, exercise the hosted app from a fresh browser and verify all three submission links. Track work against the assessment cap.
