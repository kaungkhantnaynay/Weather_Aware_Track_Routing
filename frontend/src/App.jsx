import { useState, useEffect } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import "leaflet/dist/leaflet.css";

const sampleLocations = [
  {
    name: "Near Dallas",
    position: [32.78, -96.8],
    rainByHour: { 0: 0.02, 24: 0.15, 48: 0.3 },
  },
  {
    name: "Near Waco",
    position: [31.55, -97.15],
    rainByHour: { 0: 0.1, 24: 0.05, 48: 0.2 },
  },
  {
    name: "Near Austin",
    position: [30.27, -97.74],
    rainByHour: { 0: 0.2, 24: 0.25, 48: 0.05 },
  },
];

function rainColor(rain) {
  if (rain >= 0.25) return "#b45309";
  if (rain >= 0.1) return "#2563eb";
  return "#93c5fd";
}

function App() {
  const [hour, setHour] = useState(0);

    const [apiStatus, setApiStatus] = useState("Checking Django...");

  useEffect(() => {
    fetch("/api/health/")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Django returned an error");
        }
        return response.json();
      })
      .then((data) => setApiStatus(data.message))
      .catch(() => setApiStatus("Could not connect to Django"));
  }, []);

  return (
    <main>
      <h1>Routecast map test</h1>
      <p>Sample overlay values — not a weather forecast.</p>
      <p>Backend: {apiStatus}</p>

      <label htmlFor="forecast-hour">Sample forecast hour: +{hour}h</label>
      <br />
      <input
        id="forecast-hour"
        type="range"
        min="0"
        max="48"
        step="24"
        value={hour}
        onChange={(event) => setHour(Number(event.target.value))}
      />

      <p>Rain scale: light blue &lt; 0.10, blue 0.10–0.24, orange ≥ 0.25 in/h</p>

      <MapContainer
        center={[31.55, -97.15]}
        zoom={7}
        style={{ height: "500px", width: "100%" }}
      >
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />

        {sampleLocations.map((location) => {
          const rain = location.rainByHour[hour];

          return (
            <CircleMarker
              key={location.name}
              center={location.position}
              radius={14}
              pathOptions={{
                color: rainColor(rain),
                fillOpacity: 0.7,
              }}
            >
              <Popup>
                {location.name}: sample rain {rain} in/h
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>
    </main>
  );
}

export default App;