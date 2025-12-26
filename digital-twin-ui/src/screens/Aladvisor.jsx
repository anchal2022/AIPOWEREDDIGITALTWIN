// ✅ UPDATED: Aladvisor.jsx (adds Dispatch Trace UI + fetch from /dispatch-trace)

import React, { useEffect, useState, useMemo } from "react";
import SliderInput from "../components/SliderInput";
import KPIBox from "../components/KPIBox";

const LAYOUT_OPTIONS = ["Cellular", "Circular", "Linear", "Parallel", "U-Shaped"];
const TRACE_RULES = ["EDD", "SPT", "FCFS"];

function Aladvisor({ apiBaseUrl }) {
  const [layoutType, setLayoutType] = useState("Cellular");
  const [machineCount, setMachineCount] = useState(10);
  const [speedFactor, setSpeedFactor] = useState(1);
  const [bufferSize, setBufferSize] = useState(50);

  const [result, setResult] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [loadingWhatIf, setLoadingWhatIf] = useState(false);
  const [loadingForecast, setLoadingForecast] = useState(true);
  const [error, setError] = useState("");

  // OLD RL results (workflow-level)
  const [rlRows, setRlRows] = useState([]);
  const [loadingRL, setLoadingRL] = useState(true);
  const [rlError, setRlError] = useState("");

  // Event-based RL results
  const [eventRlRows, setEventRlRows] = useState([]);
  const [loadingEventRL, setLoadingEventRL] = useState(true);
  const [eventRlError, setEventRlError] = useState("");

  // ✅ NEW: Dispatch trace (job-wise scheduling)
  const [traceRule, setTraceRule] = useState("EDD");
  const [traceLimit, setTraceLimit] = useState(200);
  const [traceRows, setTraceRows] = useState([]);
  const [loadingTrace, setLoadingTrace] = useState(true);
  const [traceError, setTraceError] = useState("");

  const runWhatIf = async () => {
    try {
      setLoadingWhatIf(true);
      setError("");
      const params = new URLSearchParams({
        layout_type: layoutType,
        machine_count: String(machineCount),
        speed_factor: String(speedFactor),
        buffer_size: String(bufferSize),
      });
      const res = await fetch(`${apiBaseUrl}/whatif?` + params.toString());
      if (!res.ok) throw new Error("API error");
      const json = await res.json();
      setResult(json);
    } catch (err) {
      console.error(err);
      setError("Unable to run what-if scenario");
    } finally {
      setLoadingWhatIf(false);
    }
  };

  useEffect(() => {
    const fetchForecast = async () => {
      try {
        setLoadingForecast(true);
        const res = await fetch(`${apiBaseUrl}/forecast`);
        if (!res.ok) throw new Error("API error");
        const json = await res.json();
        setForecast(json);
      } catch (err) {
        console.error(err);
      } finally {
        setLoadingForecast(false);
      }
    };
    fetchForecast();
  }, [apiBaseUrl]);

  // OLD: fetch RL results
  useEffect(() => {
    const fetchRL = async () => {
      try {
        setLoadingRL(true);
        setRlError("");
        const res = await fetch(`${apiBaseUrl}/rl-results`);
        if (!res.ok) throw new Error("API error");
        const json = await res.json();
        if (json?.error) {
          setRlError(json.error);
          setRlRows([]);
        } else {
          setRlRows(Array.isArray(json) ? json : []);
        }
      } catch (err) {
        console.error(err);
        setRlError("Unable to load RL results");
      } finally {
        setLoadingRL(false);
      }
    };
    fetchRL();
  }, [apiBaseUrl]);

  // Event-based RL results
  useEffect(() => {
    const fetchEventRL = async () => {
      try {
        setLoadingEventRL(true);
        setEventRlError("");
        const res = await fetch(`${apiBaseUrl}/event-rl-results`);
        if (!res.ok) throw new Error("API error");
        const json = await res.json();
        if (json?.error) {
          setEventRlError(json.error);
          setEventRlRows([]);
        } else {
          setEventRlRows(Array.isArray(json) ? json : []);
        }
      } catch (err) {
        console.error(err);
        setEventRlError("Unable to load Event-based RL results");
      } finally {
        setLoadingEventRL(false);
      }
    };
    fetchEventRL();
  }, [apiBaseUrl]);

  // ✅ NEW: fetch dispatch trace (job-wise)
  useEffect(() => {
    const fetchTrace = async () => {
      try {
        setLoadingTrace(true);
        setTraceError("");
        const params = new URLSearchParams({
          rule: traceRule,
          limit: String(traceLimit),
        });
        const res = await fetch(`${apiBaseUrl}/dispatch-trace?` + params.toString());
        if (!res.ok) throw new Error("API error");
        const json = await res.json();
        if (json?.error) {
          setTraceError(json.error);
          setTraceRows([]);
        } else {
          setTraceRows(Array.isArray(json) ? json : []);
        }
      } catch (err) {
        console.error(err);
        setTraceError("Unable to load dispatch trace");
      } finally {
        setLoadingTrace(false);
      }
    };
    fetchTrace();
  }, [apiBaseUrl, traceRule, traceLimit]);

  const bestByCycleOld = useMemo(() => {
    if (!rlRows.length) return null;
    return rlRows.reduce((best, r) => {
      if (!best) return r;
      return Number(r.cycle_time) < Number(best.cycle_time) ? r : best;
    }, null);
  }, [rlRows]);

  const bestByMakespanEvent = useMemo(() => {
    if (!eventRlRows.length) return null;
    return eventRlRows.reduce((best, r) => {
      if (!best) return r;
      return Number(r.makespan_min) < Number(best.makespan_min) ? r : best;
    }, null);
  }, [eventRlRows]);

  return (
    <div>
      <h2 style={{ marginBottom: "0.5rem" }}>AI What-If Advisor</h2>
      <p style={{ fontSize: "0.8rem", color: "#9ca3af", marginBottom: "1rem" }}>
        Try different layout + capacity settings and see predicted KPIs.
      </p>

      <div className="row">
        <div className="col">
          <div className="card">
            <div style={{ fontSize: "0.9rem", marginBottom: "0.7rem" }}>
              Scenario Inputs
            </div>

            <div className="form-group">
              <label>Layout Type</label>
              <select value={layoutType} onChange={(e) => setLayoutType(e.target.value)}>
                {LAYOUT_OPTIONS.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>

            <SliderInput
              label="Machine Count"
              min={4}
              max={20}
              value={machineCount}
              onChange={setMachineCount}
            />
            <SliderInput
              label="Speed Factor"
              min={0.7}
              max={1.3}
              step={0.01}
              value={speedFactor}
              onChange={setSpeedFactor}
            />
            <SliderInput
              label="Buffer Size"
              min={10}
              max={100}
              value={bufferSize}
              onChange={setBufferSize}
              unit="parts"
            />

            <button className="primary-btn" onClick={runWhatIf} disabled={loadingWhatIf}>
              {loadingWhatIf ? "Running..." : "Run What-If"}
            </button>

            {error && (
              <div style={{ marginTop: 8, fontSize: 12, color: "#f97373" }}>{error}</div>
            )}
          </div>
        </div>

        <div className="col">
          {result && (
            <div className="kpi-grid">
              <KPIBox
                title="Predicted Throughput"
                value={Number(result.predicted_throughput || 0).toFixed(0)}
                unit="units / shift"
              />
              <KPIBox
                title="Predicted WIP"
                value={Number(result.predicted_wip || 0).toFixed(2)}
                unit="units"
              />
              <KPIBox
                title="Predicted Cycle Time"
                value={Number(result.predicted_cycle_time || 0).toFixed(2)}
                unit="time units"
              />
            </div>
          )}
        </div>
      </div>

      <div className="forecast-box card">
        <div style={{ fontSize: "0.9rem", fontWeight: 500, marginBottom: "0.4rem" }}>
          7-Day Forecast (from model)
        </div>
        {loadingForecast && <div>Loading forecast...</div>}
        {!loadingForecast && <pre className="json-dump">{JSON.stringify(forecast, null, 2)}</pre>}
      </div>

      {/* OLD: RL Scheduling Results (workflow) */}
      <div className="card" style={{ marginTop: "1rem" }}>
        <div style={{ fontSize: "0.95rem", fontWeight: 600, marginBottom: 8 }}>
          RL Scheduling Results (Workflow RL vs FCFS/SPT/EDD)
        </div>

        {loadingRL && <div>Loading RL results...</div>}
        {rlError && <div style={{ fontSize: 12, color: "#f97373", marginBottom: 8 }}>{rlError}</div>}

        {!loadingRL && !rlError && rlRows.length > 0 && (
          <>
            {bestByCycleOld && (
              <div style={{ marginBottom: 10, fontSize: 12, color: "#9ca3af" }}>
                Best (lowest cycle time): <b>{bestByCycleOld.dispatch_rule}</b> —{" "}
                {Number(bestByCycleOld.cycle_time).toFixed(2)}
              </div>
            )}

            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ textAlign: "left" }}>
                    <th style={{ padding: "8px 6px" }}>Rule</th>
                    <th style={{ padding: "8px 6px" }}>Cycle Time</th>
                    <th style={{ padding: "8px 6px" }}>Energy (kWh)</th>
                    <th style={{ padding: "8px 6px" }}>CO₂ (kg)</th>
                    <th style={{ padding: "8px 6px" }}>Throughput</th>
                    <th style={{ padding: "8px 6px" }}>WIP</th>
                  </tr>
                </thead>
                <tbody>
                  {rlRows.map((r, i) => (
                    <tr key={i} style={{ borderTop: "1px solid #1f2937" }}>
                      <td style={{ padding: "8px 6px" }}>{r.dispatch_rule}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.cycle_time).toFixed(2)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.energy_kWh).toFixed(2)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.CO2_kg).toFixed(2)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.throughput).toFixed(0)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.wip).toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* Event-Based RL Results */}
      <div className="card" style={{ marginTop: "1rem" }}>
        <div style={{ fontSize: "0.95rem", fontWeight: 600, marginBottom: 8 }}>
          Event-Based Digital Twin Results (RL(dynamic) vs FCFS/SPT/EDD)
        </div>

        {loadingEventRL && <div>Loading Event-based RL results...</div>}
        {eventRlError && <div style={{ fontSize: 12, color: "#f97373", marginBottom: 8 }}>{eventRlError}</div>}

        {!loadingEventRL && !eventRlError && eventRlRows.length > 0 && (
          <>
            {bestByMakespanEvent && (
              <div style={{ marginBottom: 10, fontSize: 12, color: "#9ca3af" }}>
                Best (lowest makespan): <b>{bestByMakespanEvent.policy}</b> —{" "}
                {Number(bestByMakespanEvent.makespan_min).toFixed(2)}
              </div>
            )}

            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ textAlign: "left" }}>
                    <th style={{ padding: "8px 6px" }}>Policy</th>
                    <th style={{ padding: "8px 6px" }}>Makespan</th>
                    <th style={{ padding: "8px 6px" }}>Avg Flow</th>
                    <th style={{ padding: "8px 6px" }}>Tardiness</th>
                    <th style={{ padding: "8px 6px" }}>Energy</th>
                    <th style={{ padding: "8px 6px" }}>CO₂</th>
                  </tr>
                </thead>
                <tbody>
                  {eventRlRows.map((r, i) => (
                    <tr key={i} style={{ borderTop: "1px solid #1f2937" }}>
                      <td style={{ padding: "8px 6px" }}>{r.policy}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.makespan_min).toFixed(2)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.avg_flow_time_min).toFixed(2)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.total_tardiness_min).toFixed(2)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.energy_kWh).toFixed(2)}</td>
                      <td style={{ padding: "8px 6px" }}>{Number(r.CO2_kg).toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* ✅ NEW: Dispatch Trace Table */}
      <div className="card" style={{ marginTop: "1rem" }}>
        <div style={{ fontSize: "0.95rem", fontWeight: 600, marginBottom: 8 }}>
          Job-wise Scheduling Trace (Dispatch Decisions)
        </div>

        <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 10, flexWrap: "wrap" }}>
          <div className="form-group" style={{ margin: 0 }}>
            <label>Rule</label>
            <select value={traceRule} onChange={(e) => setTraceRule(e.target.value)}>
              {TRACE_RULES.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>

          <div className="form-group" style={{ margin: 0 }}>
            <label>Rows</label>
            <input
              type="number"
              min={50}
              max={2000}
              value={traceLimit}
              onChange={(e) => setTraceLimit(Number(e.target.value))}
              style={{ width: 120 }}
            />
          </div>

          <div style={{ fontSize: 12, color: "#9ca3af" }}>
            Source: <code>/dispatch-trace?rule={traceRule}&limit={traceLimit}</code>
          </div>
        </div>

        {loadingTrace && <div>Loading dispatch trace...</div>}
        {traceError && <div style={{ fontSize: 12, color: "#f97373", marginBottom: 8 }}>{traceError}</div>}

        {!loadingTrace && !traceError && traceRows.length > 0 && (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ textAlign: "left" }}>
                  <th style={{ padding: "8px 6px" }}>t(start)</th>
                  <th style={{ padding: "8px 6px" }}>t(end)</th>
                  <th style={{ padding: "8px 6px" }}>Stage</th>
                  <th style={{ padding: "8px 6px" }}>Machine</th>
                  <th style={{ padding: "8px 6px" }}>Job</th>
                  <th style={{ padding: "8px 6px" }}>PT(min)</th>
                  <th style={{ padding: "8px 6px" }}>Due</th>
                </tr>
              </thead>
              <tbody>
                {traceRows.map((r, i) => (
                  <tr key={i} style={{ borderTop: "1px solid #1f2937" }}>
                    <td style={{ padding: "8px 6px" }}>{Number(r.time_start).toFixed(2)}</td>
                    <td style={{ padding: "8px 6px" }}>{Number(r.time_end).toFixed(2)}</td>
                    <td style={{ padding: "8px 6px" }}>{r.stage}</td>
                    <td style={{ padding: "8px 6px" }}>{r.machine}</td>
                    <td style={{ padding: "8px 6px" }}>{r.job_id}</td>
                    <td style={{ padding: "8px 6px" }}>{Number(r.pt_min).toFixed(2)}</td>
                    <td style={{ padding: "8px 6px" }}>{Number(r.due_date).toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {!loadingTrace && !traceError && traceRows.length === 0 && (
          <div style={{ fontSize: 12, color: "#9ca3af" }}>
            No trace rows found. (Run event_based_twin.py to generate dispatch_trace_*.csv)
          </div>
        )}
      </div>
    </div>
  );
}

export default Aladvisor;
