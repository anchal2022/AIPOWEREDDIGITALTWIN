import React from "react";

function KPIBox({ title, value, unit, subtitle }) {
  return (
    <div className="card">
      <div style={{ fontSize: "0.75rem", color: "#9ca3af" }}>{title}</div>
      <div style={{ marginTop: "0.2rem", fontSize: "1.2rem", fontWeight: 600 }}>
        {value}
        {unit && (
          <span style={{ fontSize: "0.8rem", color: "#9ca3af", marginLeft: 4 }}>
            {unit}
          </span>
        )}
      </div>
      {subtitle && (
        <div
          style={{
            marginTop: "0.4rem",
            fontSize: "0.7rem",
            color: "#6b7280",
          }}
        >
          {subtitle}
        </div>
      )}
    </div>
  );
}

export default KPIBox;
