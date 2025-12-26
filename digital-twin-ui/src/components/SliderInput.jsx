import React from "react";

function SliderInput({ label, min, max, step = 1, value, onChange, unit }) {
  return (
    <div className="slider-row">
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          fontSize: "0.8rem",
          color: "#9ca3af",
        }}
      >
        <span>{label}</span>
        <span>
          {value}
          {unit && ` ${unit}`}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </div>
  );
}

export default SliderInput;
