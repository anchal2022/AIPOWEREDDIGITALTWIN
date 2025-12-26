import React from "react";

function LayoutGraph({ data, metricKey, title, unit }) {
  if (!data || data.length === 0) {
    return null;
  }

  const maxVal = Math.max(...data.map((d) => Number(d[metricKey]) || 0)) || 1;

  return (
    <div className="card" style={{ marginTop: "1rem" }}>
      <div
        style={{
          fontSize: "0.9rem",
          fontWeight: 500,
          marginBottom: "0.5rem",
        }}
      >
        {title}
      </div>
      {data.map((row) => {
        const value = Number(row[metricKey]) || 0;
        const width = (value / maxVal) * 100;
        return (
          <div
            key={row.layout_type + metricKey}
            style={{ marginBottom: "0.35rem" }}
          >
            <div
              style={{
                fontSize: "0.75rem",
                color: "#9ca3af",
                marginBottom: "0.15rem",
              }}
            >
              {row.layout_type} – {value.toFixed(2)}
              {unit && ` ${unit}`}
            </div>
            <div
              style={{
                height: 6,
                borderRadius: 999,
                background: "#020617",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  height: 6,
                  width: `${width}%`,
                  background:
                    "linear-gradient(90deg, rgba(34,197,94,0.3), #22c55e)",
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default LayoutGraph;
