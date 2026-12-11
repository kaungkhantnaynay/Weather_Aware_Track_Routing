export default function RouteCards({
  routes,
  recommendation,
  selected,
  onSelect,
}) {
  return (
    <div className="cards">
      {routes.map((route, i) => {
        const summary = route.risk_summary;
        const miles = summary.miles_by_risk;
        return (
          <button
            key={i}
            className="card"
            aria-pressed={selected === i}
            onClick={() => onSelect(i)}
          >
            <strong>Route {i + 1}</strong>
            <span>
              {recommendation.tied_indices.includes(i)
                ? recommendation.tied_indices.length > 1
                  ? "Joint recommendation"
                  : "Recommended"
                : summary.eligible
                  ? "Eligible alternative"
                  : "Ineligible"}
            </span>
            <span>
              {(route.provider_summary.lengthInMeters / 1609.344).toFixed(1)} mi
              · {Math.round(route.provider_summary.travelTimeInSeconds / 60)}{" "}
              min
            </span>
            <small>
              Severe {miles.Severe.toFixed(1)} mi · High {miles.High.toFixed(1)}{" "}
              mi
            </small>
            {summary.exclusion_reasons.map((reason) => (
              <small key={reason}>{reason}</small>
            ))}
          </button>
        );
      })}
    </div>
  );
}
