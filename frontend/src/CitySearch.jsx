import { useRef, useState } from "react";

export default function CitySearch({
  id,
  label,
  selectedCity,
  setSelectedCity,
}) {
  const [cityQuery, setCityQuery] = useState("");
  const [cities, setCities] = useState([]);
  const [searchMessage, setSearchMessage] = useState("");

  const revision = useRef(0);

  async function handleCitySearch(event) {
    event.preventDefault();
    const request = ++revision.current;
    setSelectedCity(null);
    setCities([]);
    setSearchMessage("Searching...");

    try {
      const response = await fetch(
        `/api/cities/?q=${encodeURIComponent(cityQuery.trim())}`,
      );
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "City search failed.");
      }

      if (!Array.isArray(data?.cities)) {
        throw new Error("City search returned an invalid response. Please try again.");
      }

      if (request !== revision.current) return;
      setCities(data.cities);
      setSearchMessage(data.cities.length ? "" : "No cities found.");
    } catch (error) {
      if (request === revision.current) {
        setSearchMessage(
          error instanceof SyntaxError || error instanceof TypeError
            ? "City search is unavailable. Check that the backend server is running, then try again."
            : error.message,
        );
      }
    }
  }

  return (
    <>
      <form onSubmit={handleCitySearch}>
        <label htmlFor={id}>{label}</label>
        <br />
        <input
          id={id}
          value={cityQuery}
          onChange={(event) => {
            revision.current++;
            setCityQuery(event.target.value);
            setSelectedCity(null);
            setCities([]);
            setSearchMessage("");
          }}
          placeholder={
            id === "origin-city" ? "For example, Dallas" : "For example, Austin"
          }
        />
        <button type="submit">Search</button>
      </form>

      <p role="status">{searchMessage}</p>

      <ul>
        {cities.map((city) => (
          <li key={`${city.name}-${city.latitude}-${city.longitude}`}>
            <button
              type="button"
              onClick={() => {
                setSelectedCity(city);
                setCityQuery(city.name);
                setCities([]);
              }}
            >
              {city.name}
            </button>
          </li>
        ))}
      </ul>

      {selectedCity && (
        <p>
          Selected: {selectedCity.name} ({selectedCity.latitude},{" "}
          {selectedCity.longitude})
        </p>
      )}
    </>
  );
}
