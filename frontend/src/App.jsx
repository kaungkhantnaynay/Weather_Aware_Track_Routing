import { useState } from "react";
import TripMap from "./TripMap";

import CitySearch from "./CitySearch";

function App() {
  const [origin, setOrigin] = useState(null);
  const [destination, setDestination] = useState(null);
  const [departure, setDeparture] = useState(() =>
    new Date(Date.now() + 3600000).toISOString().slice(0, 16),
  );
  const [cargoWeight, setCargoWeight] = useState("");
  const [spacingMiles, setSpacingMiles] = useState("25");
  const [tripResult, setTripResult] = useState(null);
  const [comparisonId, setComparisonId] = useState(0);
  const [tripError, setTripError] = useState("");
  const [isLoadingTrip, setIsLoadingTrip] = useState(false);

  async function loadSample() {
    setIsLoadingTrip(true);
    setTripError("");
    try {
      const response = await fetch("/sample-trip.json");
      if (!response.ok) throw new Error();
      setTripResult(await response.json());
      setComparisonId((id) => id + 1);
    } catch {
      setTripError("The sample could not be loaded. Try again.");
    } finally {
      setIsLoadingTrip(false);
    }
  }

  async function handleCompareRoutes() {
    setTripError("");
    setTripResult(null);

    if (!origin || !destination) {
      setTripError("Search for and select both cities.");
      return;
    }

    if (
      origin.latitude === destination.latitude &&
      origin.longitude === destination.longitude
    ) {
      setTripError("Origin and destination must be different.");
      return;
    }

    const weight = Number(cargoWeight);

    if (!Number.isFinite(weight) || weight <= 0) {
      setTripError("Enter a cargo weight greater than zero.");
      return;
    }

    if (!departure) {
      setTripError("Enter a departure time in UTC.");
      return;
    }

    // The input is labeled UTC, so explicitly interpret its value as UTC.
    const departureDate = new Date(`${departure}Z`);

    if (Number.isNaN(departureDate.getTime())) {
      setTripError("Enter a valid departure time.");
      return;
    }

    const parameters = new URLSearchParams({
      origin_latitude: String(origin.latitude),
      origin_longitude: String(origin.longitude),
      destination_latitude: String(destination.latitude),
      destination_longitude: String(destination.longitude),
      departure: departureDate.toISOString(),
      cargo_weight_lb: String(weight),
      spacing_miles: spacingMiles,
    });

    setIsLoadingTrip(true);

    try {
      const response = await fetch(`/api/trip/?${parameters}`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Could not compare routes.");
      }

      setTripResult({
        ...data,
        originName: origin.name,
        departure: departureDate.toISOString(),
        spacing_miles: Number(spacingMiles),
        destinationName: destination.name,
      });
      setComparisonId((id) => id + 1);
    } catch (error) {
      setTripError(
        error instanceof SyntaxError
          ? "The trip service is unavailable. Try again."
          : error.message,
      );
    } finally {
      setIsLoadingTrip(false);
    }
  }

  return (
    <main>
      <header>
        <h1>
          <span className="route-mark" aria-hidden="true" />
          Routecast
        </h1>
        <p>Weather-aware truck routing</p>
      </header>
      <div className="workspace">
        <aside>
          <h2>Plan a trip</h2>
          <CitySearch
            id="origin-city"
            label="Origin city"
            selectedCity={origin}
            setSelectedCity={setOrigin}
          />

          <CitySearch
            id="destination-city"
            label="Destination city"
            selectedCity={destination}
            setSelectedCity={setDestination}
          />

          <fieldset>
            <legend>Trip details</legend>

            <p>
              <label htmlFor="departure">Departure time (UTC)</label>
              <br />
              <input
                id="departure"
                type="datetime-local"
                value={departure}
                onChange={(event) => setDeparture(event.target.value)}
                required
              />
            </p>

            <p>
              <label htmlFor="cargo-weight">Cargo weight (lb)</label>
              <br />
              <input
                id="cargo-weight"
                type="number"
                min="0"
                step="any"
                value={cargoWeight}
                onChange={(event) => setCargoWeight(event.target.value)}
                required
              />
            </p>

            <p>
              <label htmlFor="checkpoint-spacing">Checkpoint spacing</label>
              <br />
              <select
                id="checkpoint-spacing"
                value={spacingMiles}
                onChange={(event) => setSpacingMiles(event.target.value)}
              >
                <option value="10">10 miles</option>
                <option value="25">25 miles</option>
                <option value="50">50 miles</option>
              </select>
            </p>
          </fieldset>

          <button
            type="button"
            className="compare"
            onClick={handleCompareRoutes}
            disabled={isLoadingTrip}
          >
            {isLoadingTrip ? "Comparing routes..." : "Compare routes"}
          </button>

          {tripError && <p role="alert">{tripError}</p>}

          <button type="button" onClick={loadSample} disabled={isLoadingTrip}>
            Explore sample trip
          </button>
        </aside>
        <TripMap key={comparisonId} trip={tripResult} />
      </div>
      <footer>
        Truck routing and city search © TomTom · Weather data by{" "}
        <a href="https://open-meteo.com/">Open-Meteo</a> (CC BY 4.0)
      </footer>
    </main>
  );
}

export default App;
