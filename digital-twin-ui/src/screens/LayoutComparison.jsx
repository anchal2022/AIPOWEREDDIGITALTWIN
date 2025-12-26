import React, { useEffect, useState } from "react";
import LayoutGraph from "../components/LayoutGraph";
import KPIBox from "../components/KPIBox";

function LayoutComparison({ apiBaseUrl }) {
  const [layouts, setLayouts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchLayouts = async () => {
      try {
        setLoading(true);
        const res = await fetch(`${apiBaseUrl}/layouts`);
        if (!res.ok) throw new Error("API error");
        const json = await res.json();
        setLayouts(json.layouts || []);
      } catch (err) {
        console.error(err);
        setError("Unable to load layout KPIs");
      } finally {
        setLoading(false);
      }
    };

    fetchLayouts();
  }, [apiBaseUrl]);

  if (loading) return <div>Loading layout comparison...</div>;
  if (error) return <div>{error}</div>;
  if (!layouts.length) return <div>No layout data found.</div>;

  return (
    <div>
      <h2 style={{ marginBottom: "0.5rem" }}>Layout Comparison</h2>
      <p style={{ fontSize: "0.8rem", color: "#9ca3af", marginBottom: "1rem" }}>
        Compare different layouts on throughput, WIP, cycle time and custom
        indices.
      </p>

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th>Layout</th>
              <th>Throughput</th>
              <th>WIP</th>
              <th>Cycle Time</th>
              <th>Defect %</th>
              <th>LES</th>
              <th>BSI</th>
              <th>CAPS</th>
            </tr>
          </thead>
          <tbody>
            {layouts.map((row) => (
              <tr key={row.layout_type}>
                <td>{row.layout_type}</td>
                <td>{row.throughput.toFixed(2)}</td>
                <td>{row.wip.toFixed(2)}</td>
                <td>{row.cycle_time.toFixed(2)}</td>
                <td>{row.defect_rate.toFixed(2)}</td>
                <td>{row.les.toFixed(2)}</td>
                <td>{row.bsi.toFixed(2)}</td>
                <td>{row.caps.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <LayoutGraph
        data={layouts}
        metricKey="throughput"
        title="Throughput by Layout"
        unit="units / shift"
      />

      <LayoutGraph
        data={layouts}
        metricKey="cycle_time"
        title="Cycle Time by Layout (lower is better)"
        unit="time units"
      />
    </div>
  );
}

export default LayoutComparison;
