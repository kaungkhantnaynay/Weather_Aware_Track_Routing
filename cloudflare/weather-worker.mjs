const FORECAST_PARAMETERS = {
  hourly: "wind_speed_10m,rain,showers,snowfall",
  wind_speed_unit: "mph",
  precipitation_unit: "inch",
  timezone: "GMT",
  forecast_days: "4",
};

function coordinates(value, limit) {
  if (!value) return null;
  const values = value.split(",");
  if (values.length > 50 || values.some(part => part.trim() === "")) return null;
  const numbers = values.map(Number);
  if (numbers.some(number => !Number.isFinite(number) || Math.abs(number) > limit)) return null;
  return numbers;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== "/forecast") {
      return Response.json({ error: "Use /forecast." }, { status: 404 });
    }
    if (request.method !== "GET") {
      return new Response(null, { status: 405, headers: { Allow: "GET" } });
    }
    if (!env.WEATHER_PROXY_TOKEN) {
      return Response.json({ error: "Weather relay is not configured." }, { status: 503 });
    }
    if (request.headers.get("Authorization") !== `Bearer ${env.WEATHER_PROXY_TOKEN}`) {
      return Response.json({ error: "Unauthorized." }, { status: 401 });
    }

    const latitudes = coordinates(url.searchParams.get("latitude"), 90);
    const longitudes = coordinates(url.searchParams.get("longitude"), 180);
    if (!latitudes || !longitudes || latitudes.length !== longitudes.length) {
      return Response.json({ error: "Provide 1 to 50 matching coordinate pairs." }, { status: 400 });
    }

    const upstream = new URL("https://api.open-meteo.com/v1/forecast");
    upstream.search = new URLSearchParams({
      ...FORECAST_PARAMETERS,
      latitude: latitudes.join(","),
      longitude: longitudes.join(","),
    }).toString();

    try {
      const response = await fetch(upstream, {
        signal: AbortSignal.timeout(12000),
        redirect: "manual",
      });
      if (response.status >= 300 && response.status < 400) {
        return Response.json(
          { error: "Weather provider returned an unexpected redirect." },
          { status: 502 },
        );
      }
      const headers = new Headers({
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
      });
      const retryAfter = response.headers.get("Retry-After");
      if (retryAfter) headers.set("Retry-After", retryAfter);
      return new Response(response.body, { status: response.status, headers });
    } catch {
      return Response.json({ error: "Weather provider could not be reached." }, { status: 502 });
    }
  },
};
