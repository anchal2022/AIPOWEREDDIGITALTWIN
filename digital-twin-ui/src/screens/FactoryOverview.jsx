import React, { useEffect, useState } from "react";
import KPIBox from "../components/KPIBox";

function FactoryOverview({ apiBaseUrl }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchOverview = async () => {
      try {
        setLoading(true);
        const res = await fetch(`${apiBaseUrl}/overview`);
        if (!res.ok) throw new Error("API error");
        const json = await res.json();
        setData(json);
      } catch (err) {
        console.error(err);
        setError("Unable to load overview KPIs");
      } finally {
        setLoading(false);
      }
    };

    fetchOverview();
  }, [apiBaseUrl]);

  if (loading) return <div>Loading factory overview...</div>;
  if (error) return <div>{error}</div>;
  if (!data) return null;

  const {
    throughput,
    wip,
    cycle_time,
    bottleneck,
    defect_rate,
    energy_kWh,
    CO2_kg,
    dispatch_rule,
  } = data;

  return (
    <div>
      <h2 style={{ marginBottom: "0.5rem" }}>Factory Overview</h2>
      <p style={{ fontSize: "0.8rem", color: "#9ca3af", marginBottom: "1rem" }}>
        High level KPIs for the complete bearing manufacturing flow.
      </p>

      <div className="kpi-grid">
        <KPIBox
          title="Total Throughput"
          value={Number(throughput || 0).toFixed(0)}
          unit="units / shift"
          subtitle="Simulated output across all stages"
        />
        <KPIBox
          title="Average WIP"
          value={Number(wip || 0).toFixed(2)}
          unit="units"
          subtitle="Average parts in system"
        />
        <KPIBox
          title="Total Cycle Time"
          value={Number(cycle_time || 0).toFixed(2)}
          unit="time units"
          subtitle="End-to-end value stream cycle time"
        />
        <KPIBox
          title="Bottleneck Stage"
          value={bottleneck || "-"}
          subtitle="Slowest stage in the flow"
        />

        {typeof defect_rate === "number" && (
          <KPIBox
            title="Average Defect Rate"
            value={Number(defect_rate).toFixed(2)}
            unit="%"
            subtitle="Combined across all stages"
          />
        )}

        {typeof energy_kWh === "number" && (
          <KPIBox
            title="Estimated Energy"
            value={Number(energy_kWh).toFixed(2)}
            unit="kWh"
            subtitle="Energy estimate for the workflow"
          />
        )}

        {typeof CO2_kg === "number" && (
          <KPIBox
            title="Estimated CO₂"
            value={Number(CO2_kg).toFixed(2)}
            unit="kg"
            subtitle="CO₂ estimate (grid-factor based)"
          />
        )}

        {dispatch_rule && (
          <KPIBox
            title="Dispatch Rule"
            value={dispatch_rule}
            subtitle="Rule used for current workflow run"
          />
        )}
      </div>
    </div>
  );
}

export default FactoryOverview;
