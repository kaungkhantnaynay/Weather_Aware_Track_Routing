# Routecast

A prototype for comparing truck routes using weather forecasts at checkpoints.

## Phase 1 integration checks

- TomTom city search returned multiple US municipalities for "Dallas".
- A Dallas, TX to Austin, TX truck-routing request returned three
  distinct geometry sequences, route durations, and cumulative
  travel-time progress points.
- Open-Meteo returned wind speed in mph and hourly rain, showers,
  and snowfall in inches.
- A three-location Open-Meteo test returned forecast timestamps at
  the current UTC hour and +24 and +48 hours.

## Weather assumptions

- Open-Meteo rain and showers are separate liquid precipitation fields.
- Rain, showers, and snowfall are amounts for the preceding hour.
- Forecast timestamps are handled in UTC.
- Missing required forecast values must not be scored as zero.
- Forecasts for identical coordinates are cached for 15 minutes in Django's local cache.

## Still to verify

- Map overlay display and hourly coverage.
- Provider access, attribution, and terms for the hosted demo.
- Hosted application and submission links.