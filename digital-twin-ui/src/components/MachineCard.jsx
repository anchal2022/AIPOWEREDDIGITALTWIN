import React from "react";

function MachineCard({ title, stage, metrics }) {
  return (
    <div className="card">
      <div
        style={{
          fontSize: "0.9rem",
          fontWeight: 600,
          marginBottom: "0.2rem",
        }}
      >
        {title}
      </div>
      <div style={{ fontSize: "0.75rem", color: "#9ca3af", marginBottom: 6 }}>
        Stage: {stage}
      </div>
      <div style={{ fontSize: "0.75rem" }}>
        {Object.entries(metrics).map(([k, v]) => (
          <div key={k} style={{ marginBottom: 2 }}>
            <span style={{ color: "#6b7280" }}>{k}: </span>
            <span>{v}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default MachineCard;
