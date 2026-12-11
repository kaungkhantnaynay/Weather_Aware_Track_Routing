# Routecast

Compare US truck routes using forecast conditions when the truck reaches each checkpoint. Search for and select both cities, enter a UTC departure time, cargo weight in pounds and checkpoint spacing, then choose **Compare routes**. Select a route card or line to inspect it. The checkpoint menu and the map markers select the same checkpoint.

## Run locally

Use Python 3.14 and Node 25 with npm. From the repository root on macOS or Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py runserver 127.0.0.1:8000
```

For live city search and routing, export `TOMTOM_API_KEY` in the backend terminal **before starting Django**. In zsh, enter it without displaying the value or storing it in shell history:

```zsh
read -s 'TOMTOM_API_KEY?TomTom API key: '
export TOMTOM_API_KEY
```

In a second terminal, from the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open the local address printed by Vite. It proxies `/api` to Django on port 8000. Django reads process environment variables. `DJANGO_SECRET_KEY` overrides its local development secret. The public Open-Meteo endpoint and OSM basemap require no browser key. Current settings are for local development.

**Try a live comparison.** Select Dallas, TX and Austin, TX, depart one hour from now, enter 40,000 lb and choose 25 miles. Provider conditions, travel times and alternatives vary. The sample button loads a fixed, simulated Dallas–Austin example (41,000 lb, 25-mile spacing) with three alternatives and a No Travel exclusion. It works without routing or forecast credentials. Basemap tiles require network access.

## From road geometry to a recommendation

1. Django requests a primary truck route plus up to two alternatives from TomTom. Cargo weight affects weather exposure rules. Gross vehicle weight is unknown. The UI displays the count actually returned.
2. Django measures cumulative great-circle miles along the road geometry and interpolates checkpoints at the chosen spacing. Both endpoints are included and the last segment uses its measured length. Elapsed times are interpolated by distance between provider progress points. If progress is absent, elapsed time scales with distance over the full route.
3. Open-Meteo supplies 10 m wind in mph, rain and showers in inches, and snowfall depth in inches. Liquid rain combines rain and showers. A checkpoint uses the first hourly timestamp at or after its UTC ETA. Wind is instantaneous at that forecast hour. Rain and snow are accumulations over its preceding hour. Incomplete or out-of-range weather remains unavailable. Checkpoints across all alternatives share deduplicated forecast batches. After HTTP 429, the process pauses forecast requests for at least 60 seconds, honoring a longer provider Retry-After value. This also prevents a subsequent overlay request from immediately repeating a rejected call. Shared hosting IP limits may require a longer wait. Requests use a 15-second provider timeout, at most 50 weather locations per batch, 300 checkpoints per route and a 15-minute exact-coordinate cache per Django process. The forecast request covers four calendar days.
4. Django assigns the highest applicable risk at each checkpoint using unrounded values.

| Variable | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind (mph) | <25 | 25 to <35 | 35 to <45 | 45 to <55 | ≥55 |
| Liquid rain (in/h) | <0.10 | 0.10 to <0.25 | 0.25 to <0.50 | 0.50 to 1.00 | >1.00 |
| Snowfall (in/h) | <0.5 | 0.5 to <1 | 1 to <2 | 2 to 3 | >3 |

Wind of 35 to <45 mph with cargo above 40,000 lb raises risk to at least Severe. Wind of 45 to <55 mph with cargo above 30,000 lb means No Travel. Each segment inherits its starting checkpoint's risk. Any No Travel or incomplete checkpoint, including the destination, excludes a route. Eligible routes are ranked by Severe miles, High miles, distance-weighted risk (Low = 0 through Severe = 3), then travel time. Exact ties are displayed. All-blocked trips have no recommendation.

## Map and forecast hours

React and Leaflet render the returned geometry. A lime line edged in midnight navy shows the inspected route, dashed lines show alternatives, and marker tooltips and the inspector give checkpoint risk and ETA. Keyboard users can select routes with buttons, checkpoints with a select and overlay hours with the slider.

The corridor heatmap samples Open-Meteo liquid precipitation at grid-cell centers. It starts with quarter-degree cells containing route vertices and doubles cell size until there are at most 48 occupied cells. Each cell uses one representative forecast. Spatial resolution varies with trip length. Gray means missing data. The slider uses 49 UTC timestamps beginning at the current hour when the comparison was requested. It updates from the loaded response, preserving map position and checkpoint ETA weather. A new comparison refreshes the time window.

Routing or search failures show retry guidance. If checkpoint weather cannot be fetched, the affected route is ineligible. If the grid request fails, the route cards and inspector remain usable. Assessments reflect sampled conditions and the specified rules. Weather between checkpoints can differ.

## Providers

- City search and truck routing © TomTom. Usage allowances depend on the specific API and account. [TomTom pricing](https://docs.tomtom.com/pricing)
- Weather data by Open-Meteo under CC BY 4.0. The free endpoint is for qualifying noncommercial use and imposes per-minute, hourly and daily limits. Confirm the intended hosted use and account allowance before publication. [Forecast fields](https://open-meteo.com/en/docs) · [Terms](https://open-meteo.com/en/terms)
- Basemap © OpenStreetMap contributors. The browser loads visible tiles on demand and displays attribution. [Tile service policy](https://operations.osmfoundation.org/policies/tiles/)

## Verify

From the repository root:

```sh
(cd backend && ../.venv/bin/python manage.py test)
(cd frontend && npm run lint && npm run build)
```

The Django suite uses deterministic inputs and controlled providers for risk boundaries, cargo cutoffs, segment mileage, ranking, ETA matching, hourly overlay coverage and provider failures. For an interactive check, open the sample, select the ineligible route, inspect a checkpoint, then change the overlay hour. Its arrival forecast stays fixed.

## Render free hosting

Create the backend as a Python web service with root directory `backend`, Free instance,
build command `pip install -r requirements.txt`, start command
`gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 180`,
and health check `/api/health/`. Set `PYTHON_VERSION=3.14.6`,
`DJANGO_SECRET_KEY` to a generated secret and `TOMTOM_API_KEY` in Render's secret settings.
Render supplies `RENDER` and `RENDER_EXTERNAL_HOSTNAME`. Hosted settings disable debug,
restrict the hostname and enforce HTTPS. The trip API does not persist trips or require a database.

Create the frontend as a free Static Site with root directory `frontend`,
build command `npm ci && npm run build`, publish directory `dist`, and
`NODE_VERSION=25.6.1`. Add a Rewrite rule from `/api/*` to
`https://YOUR-BACKEND.onrender.com/api/*`, using the actual backend hostname.
The browser keeps using same-origin API paths.

Free backend instances sleep after inactivity. An initial comparison may wait for wake-up.
Confirm both public URLs and a live comparison after deployment before submitting.

## Cloudflare weather relay

The optional Worker in `cloudflare/weather-worker.mjs` forwards authenticated GET
requests at `/forecast` to the fixed Open-Meteo forecast endpoint. It accepts at most
50 matching latitude/longitude pairs and fixes the weather fields, units and time
window to Routecast's requirements. It forwards provider statuses and Retry-After,
with a 12-second upstream timeout. Django retains forecast caching and cooldowns.

Deploy that file as a Cloudflare Worker. Add `WEATHER_PROXY_TOKEN` as a Worker secret.
Set the same secret on the Render backend and set `WEATHER_PROXY_URL` to
`https://YOUR-WORKER.YOUR-SUBDOMAIN.workers.dev/forecast`. Django validates the
HTTPS workers.dev destination before sending the secret in an Authorization header.
Generate the token with `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`.
Keep it out of frontend variables, source code and query strings.

When WEATHER_PROXY_URL is empty, Django calls Open-Meteo directly. A configured
relay requires its token. Open-Meteo's usage limits and licensing still apply.
Verify a live trip after deploying the Worker and updating Render's settings.
