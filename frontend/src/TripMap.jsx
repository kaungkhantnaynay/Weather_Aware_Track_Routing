import RouteCards from "./RouteCards";
import { useEffect, useMemo, useState } from "react";
import {
  CircleMarker,
  MapContainer,
  Pane,
  Polyline,
  Rectangle,
  TileLayer,
  Tooltip,
  useMap,
} from "react-leaflet";
import "leaflet/dist/leaflet.css";

const colors = {
  Low: "#07755b",
  Moderate: "#a76609",
  High: "#c14e13",
  Severe: "#903578",
  "No Travel": "#a51e31",
};
const rainScale = [
  [1, "#502a76", ">1"],
  [0.5, "#7449a5", "0.50–1"],
  [0.25, "#3e68ad", "0.25–<0.50"],
  [0.1, "#4195b9", "0.10–<0.25"],
  [0, "#9cd8de", "<0.10"],
];

function rainColor(value) {
  if (value == null) return "#777";
  if (value > 1) return rainScale[0][1];
  return rainScale.slice(1).find(([min]) => value >= min)?.[1] ?? "#777";
}

function utc(value) {
  return value
    ? new Date(value).toISOString().slice(0, 16).replace("T", " ") + " UTC"
    : "Unavailable";
}

function FitTrip({ lines }) {
  const map = useMap();
  useEffect(() => {
    if (lines.length)
      map.fitBounds(lines.flat(), { padding: [24, 24], maxZoom: 13 });
  }, [map, lines]);
  return null;
}

export default function TripMap({ trip }) {
  const [selected, setSelected] = useState(
    trip?.recommendation.recommended_index ?? 0,
  );
  const [point, setPoint] = useState(0);
  const [hour, setHour] = useState(0);
  const lines = useMemo(
    () =>
      trip?.routes.map((r) =>
        r.geometry.map((p) => [p.latitude, p.longitude]),
      ) ?? [],
    [trip],
  );
  const route = trip?.routes[selected];
  const checkpoint = route?.checkpoints[point];
  const overlay = trip?.overlay;
  const sample = Boolean(trip?.sample);
  function selectRoute(i) {
    setSelected(i);
    setPoint(0);
  }

  return (
    <section className="results">
      <h2>
        {trip ? trip.originName + " → " + trip.destinationName : "Trip map"}
      </h2>
      {sample && (
        <p className="notice">
          Illustrative sample · Simulated routes and weather
        </p>
      )}
      {trip && (
        <>
          <p>
            Depart {utc(trip.departure)} ·{" "}
            {trip.cargo_weight_lb.toLocaleString()} lb · Checkpoints every{" "}
            {trip.spacing_miles} mi
          </p>
          <p role="status">
            {trip.route_count} {trip.route_count === 1 ? "route" : "routes"}{" "}
            returned. {trip.recommendation.explanation}
          </p>
          <RouteCards
            routes={trip.routes}
            recommendation={trip.recommendation}
            selected={selected}
            onSelect={selectRoute}
          />
        </>
      )}
      <MapContainer center={[38, -96]} zoom={4} className="map">
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />
        <FitTrip lines={lines} />
        <Pane name="rain" style={{ zIndex: 390, pointerEvents: "none" }}>
          {overlay?.cells.map((cell) => (
            <Rectangle
              key={cell.bounds.flat().join(",")}
              bounds={cell.bounds}
              interactive={false}
              pathOptions={{
                stroke: false,
                fillColor: rainColor(cell.rain[hour]),
                fillOpacity: 0.45,
              }}
            />
          ))}
        </Pane>
        {lines.map(
          (positions, i) =>
            i !== selected && (
              <Polyline
                key={i}
                positions={positions}
                pathOptions={{ color: "#495875", weight: 5, dashArray: "7 5" }}
                eventHandlers={{ click: () => selectRoute(i) }}
              />
            ),
        )}
        {route && (
          <Pane name="selected-route" style={{ zIndex: 420 }}>
            <Polyline
              positions={lines[selected]}
              interactive={false}
              pathOptions={{ color: "var(--ink)", weight: 7, opacity: 1 }}
            />
            <Polyline
              positions={lines[selected]}
              interactive={false}
              pathOptions={{ color: "var(--lime)", weight: 3, opacity: 1 }}
            />
            {route.checkpoints.map((p, i) => (
              <CircleMarker
                key={i}
                center={[p.latitude, p.longitude]}
                radius={i === point ? 9 : 5}
                pathOptions={{
                  color: "white",
                  weight: 2,
                  fillColor: colors[p.assessment.risk] ?? "#555",
                  fillOpacity: 1,
                }}
                eventHandlers={{ click: () => setPoint(i) }}
              >
                <Tooltip>
                  Checkpoint {i + 1} · {p.assessment.risk ?? "Unavailable"}
                  <br />
                  Arrival {utc(p.eta_utc)}
                </Tooltip>
              </CircleMarker>
            ))}
          </Pane>
        )}
      </MapContainer>
      {overlay && route && (
        <div className="panel">
          <label htmlFor="hour">Corridor rain · +{hour} h</label>
          <input
            id="hour"
            type="range"
            min="0"
            max="48"
            value={hour}
            onChange={(e) => setHour(Number(e.target.value))}
          />
          <p>
            {sample ? "Simulated grid" : "Open-Meteo grid"} · Valid{" "}
            {utc(overlay.hours[hour])}
          </p>
          {overlay.error && <p role="status">{overlay.error}</p>}
          <div className="legend">
            Rain (in/h){" "}
            {[...rainScale].reverse().map(([, color, label]) => (
              <span key={label}>
                <i style={{ background: color }} />
                {label}
              </span>
            ))}
            <span>
              <i style={{ background: "#777" }} />
              Unavailable
            </span>
          </div>
        </div>
      )}
      {checkpoint && (
        <section className="panel">
          <h3>Checkpoint forecast</h3>
          <label htmlFor="checkpoint">Route {selected + 1} checkpoint</label>
          <select
            id="checkpoint"
            value={point}
            onChange={(e) => setPoint(Number(e.target.value))}
          >
            {route.checkpoints.map((p, i) => (
              <option key={i} value={i}>
                {i + 1} · Mile {p.distance_miles.toFixed(1)} ·{" "}
                {p.assessment.risk ?? "Unavailable"}
              </option>
            ))}
          </select>
          <p>
            <strong>{checkpoint.assessment.risk ?? "Risk unavailable"}</strong>{" "}
            · {checkpoint.assessment.reasons.join(" · ")}
          </p>
          <dl>
            {[
              ["Arrival", utc(checkpoint.eta_utc)],
              ["Forecast hour", utc(checkpoint.weather?.forecast_time_utc)],
              ["Wind (mph)", checkpoint.weather?.wind_mph],
              [
                "Liquid rain (in/h)",
                checkpoint.weather?.liquid_rain_in_per_hour,
              ],
              ["Snowfall (in/h)", checkpoint.weather?.snowfall_in_per_hour],
              ["Source", sample ? "Simulated" : "Open-Meteo"],
            ].map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value ?? "Unavailable"}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </section>
  );
}
