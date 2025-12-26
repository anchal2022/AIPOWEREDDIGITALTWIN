import React, { useState } from "react";
import KPIBox from "../components/KPIBox";

function QualityMaintenance({ apiBaseUrl }) {
  // Quality
  const [speedRpm, setSpeedRpm] = useState(2000);
  const [tempC, setTempC] = useState(120);
  const [depthMm, setDepthMm] = useState(0.3);
  const [coolantFlow, setCoolantFlow] = useState(5);
  const [qualityResult, setQualityResult] = useState(null);

  // Maintenance
  const [mSpeed, setMSpeed] = useState(1500);
  const [mCycle, setMCycle] = useState(20);
  const [mIdle, setMIdle] = useState(10);
  const [mPower, setMPower] = useState(5);
  const [mTemp, setMTemp] = useState(60);
  const [mVibration, setMVibration] = useState(0.5);
  const [mDowntime, setMDowntime] = useState(1);
  const [maintResult, setMaintResult] = useState(null);

  const [loadingQuality, setLoadingQuality] = useState(false);
  const [loadingMaint, setLoadingMaint] = useState(false);
  const [error, setError] = useState("");

  const runQuality = async () => {
    try {
      setLoadingQuality(true);
      setError("");
      const params = new URLSearchParams({
        speed_rpm: String(speedRpm),
        temperature_c: String(tempC),
        cutting_depth_mm: String(depthMm),
        coolant_flow_lpm: String(coolantFlow),
      });
      const res = await fetch(`${apiBaseUrl}/defect?` + params.toString());
      if (!res.ok) throw new Error("API error");
      const json = await res.json();
      setQualityResult(json);
    } catch (err) {
      console.error(err);
      setError("Unable to get defect prediction");
    } finally {
      setLoadingQuality(false);
    }
  };

  const runMaintenance = async () => {
    try {
      setLoadingMaint(true);
      setError("");
      const params = new URLSearchParams({
        speed: String(mSpeed),
        cycle_time: String(mCycle),
        idle_time: String(mIdle),
        power_kw: String(mPower),
        avg_temperature_c: String(mTemp),
        vibration_level: String(mVibration),
        downtime_hours: String(mDowntime),
      });
      const res = await fetch(`${apiBaseUrl}/maintenance?` + params.toString());
      if (!res.ok) throw new Error("API error");
      const json = await res.json();
      setMaintResult(json);
    } catch (err) {
      console.error(err);
      setError("Unable to get maintenance prediction");
    } finally {
      setLoadingMaint(false);
    }
  };

  const qualityBadge =
    qualityResult && qualityResult.defect_present === 0 ? "good" : "bad";
  const maintBadge =
    maintResult && maintResult.failure_risk === 0 ? "good" : "bad";

  return (
    <div>
      <h2 style={{ marginBottom: "0.5rem" }}>Quality & Maintenance Twin</h2>
      <p style={{ fontSize: "0.8rem", color: "#9ca3af", marginBottom: "1rem" }}>
        Use the trained ML models to predict defects and maintenance risk for
        given process & machine conditions.
      </p>

      {error && (
        <div style={{ marginBottom: "0.6rem", color: "#f97373", fontSize: 12 }}>
          {error}
        </div>
      )}

      <div className="row">
        {/* QUALITY BLOCK */}
        <div className="col">
          <div className="card">
            <div
              style={{
                fontSize: "0.9rem",
                fontWeight: 500,
                marginBottom: "0.5rem",
              }}
            >
              Quality Defect Prediction (Model 3)
            </div>

            <div className="form-group">
              <label>Speed (rpm)</label>
              <input
                type="number"
                value={speedRpm}
                onChange={(e) => setSpeedRpm(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Temperature (°C)</label>
              <input
                type="number"
                value={tempC}
                onChange={(e) => setTempC(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Cutting Depth (mm)</label>
              <input
                type="number"
                step="0.01"
                value={depthMm}
                onChange={(e) => setDepthMm(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Coolant Flow (lpm)</label>
              <input
                type="number"
                step="0.1"
                value={coolantFlow}
                onChange={(e) => setCoolantFlow(Number(e.target.value))}
              />
            </div>

            <button
              className="primary-btn"
              onClick={runQuality}
              disabled={loadingQuality}
            >
              {loadingQuality ? "Predicting..." : "Predict Defect"}
            </button>

            {qualityResult && (
              <div style={{ marginTop: "0.8rem" }}>
                <span
                  className={
                    "badge " +
                    (qualityBadge === "good" ? "good" : "bad")
                  }
                >
                  {qualityResult.defect_label}
                </span>
              </div>
            )}
          </div>
        </div>

        {/* MAINTENANCE BLOCK */}
        <div className="col">
          <div className="card">
            <div
              style={{
                fontSize: "0.9rem",
                fontWeight: 500,
                marginBottom: "0.5rem",
              }}
            >
              Predictive Maintenance (Model 4)
            </div>

            <div className="form-group">
              <label>Speed</label>
              <input
                type="number"
                value={mSpeed}
                onChange={(e) => setMSpeed(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Cycle Time</label>
              <input
                type="number"
                value={mCycle}
                onChange={(e) => setMCycle(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Idle Time</label>
              <input
                type="number"
                value={mIdle}
                onChange={(e) => setMIdle(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Power (kW)</label>
              <input
                type="number"
                value={mPower}
                onChange={(e) => setMPower(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Avg Temperature (°C)</label>
              <input
                type="number"
                value={mTemp}
                onChange={(e) => setMTemp(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Vibration Level</label>
              <input
                type="number"
                step="0.01"
                value={mVibration}
                onChange={(e) => setMVibration(Number(e.target.value))}
              />
            </div>
            <div className="form-group">
              <label>Downtime (hours)</label>
              <input
                type="number"
                step="0.1"
                value={mDowntime}
                onChange={(e) => setMDowntime(Number(e.target.value))}
              />
            </div>

            <button
              className="primary-btn"
              onClick={runMaintenance}
              disabled={loadingMaint}
            >
              {loadingMaint ? "Predicting..." : "Predict Failure Risk"}
            </button>

            {maintResult && (
              <div style={{ marginTop: "0.8rem" }}>
                <span
                  className={
                    "badge " +
                    (maintBadge === "good" ? "good" : "bad")
                  }
                >
                  {maintResult.failure_label}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Optional summary using KPI boxes */}
      <div style={{ marginTop: "1rem" }}>
        <h3 style={{ fontSize: "0.9rem", marginBottom: "0.6rem" }}>
          Quick Snapshot
        </h3>
        <div className="kpi-grid">
          {qualityResult && (
            <KPIBox
              title="Defect Prediction"
              value={qualityResult.defect_label}
              subtitle={`Flag: ${qualityResult.defect_present}`}
            />
          )}
          {maintResult && (
            <KPIBox
              title="Maintenance Risk"
              value={maintResult.failure_label}
              subtitle={`Risk flag: ${maintResult.failure_risk}`}
            />
          )}
        </div>
      </div>
    </div>
  );
}

export default QualityMaintenance;
