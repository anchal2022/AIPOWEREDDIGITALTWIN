# app.py (UPDATED)  ✅ includes dispatch-trace API also

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import joblib
import pandas as pd
from pathlib import Path

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------ LOAD MODELS ------------------
model1_performance = joblib.load("models/model1_performance_rf.pkl")
model1_layout_encoder = joblib.load("models/model1_layout_encoder.pkl")

model3_defect = joblib.load("models/model3_defect_rf.pkl")
model3_target_encoder = joblib.load("models/model3_target_encoder.pkl")

model4_maintenance = joblib.load("models/model4_maintenance_rf.pkl")
model4_target_encoder = joblib.load("models/model4_target_encoder.pkl")

model5_forecast = joblib.load("models/model5_forecast.pkl")

# ------------------ IMPORT ENGINES ------------------
from workflow_simulation import simulate_workflow
from layout_simulation import simulate_layout
from what_if_engine import what_if
from forecast_engine import forecast_next_7_days


# ------------------ BASIC ------------------
@app.get("/")
def home():
    return {"message": "Digital Twin Backend Running Successfully"}


# ------------------ OVERVIEW ------------------
@app.get("/overview")
def get_overview_data():
    result = simulate_workflow()
    return {
        "throughput": float(result["throughput"]),
        "wip": float(result["wip"]),
        "cycle_time": float(result["cycle_time"]),
        "bottleneck": result["bottleneck"],
        "defect_rate": float(result.get("defect_rate", 0.0)),
        "energy_kWh": float(result.get("energy_kWh", 0.0)),
        "CO2_kg": float(result.get("CO2_kg", 0.0)),
        "dispatch_rule": str(result.get("dispatch_rule", "FCFS")),
    }


# ------------------ LAYOUTS ------------------
@app.get("/layouts")
def get_layout_data():
    return simulate_layout()


# ------------------ WHAT IF ------------------
@app.get("/whatif")
def run_what_if(layout_type: str, machine_count: int, speed_factor: float, buffer_size: int):
    result = what_if(
        layout_type=layout_type,
        machine_count=machine_count,
        speed_factor=speed_factor,
        buffer_size=buffer_size,
    )
    return {
        "predicted_throughput": float(result["predicted_throughput"]),
        "predicted_wip": float(result["predicted_WIP"]),
        "predicted_cycle_time": float(result["predicted_cycle_time"]),
    }


# ------------------ FORECAST ------------------
@app.get("/forecast")
def get_forecast_data():
    return forecast_next_7_days()


# ------------------ RL VS RULES (WORKFLOW) ------------------
@app.get("/rl-results")
def get_rl_results():
    path = Path("rl_vs_rules_results.csv")
    if not path.exists():
        return {"error": "rl_vs_rules_results.csv not found. Run compare_rl_vs_rules.py first."}

    df = pd.read_csv(path)
    for col in ["throughput", "wip", "cycle_time", "energy_kWh", "CO2_kg", "defect_rate"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df.fillna("").to_dict(orient="records")


# ------------------ EVENT-BASED RL VS RULES ------------------
@app.get("/event-rl-results")
def get_event_rl_results():
    path = Path("event_based_rl_vs_rules.csv")
    if not path.exists():
        return {"error": "event_based_rl_vs_rules.csv not found. Run event_rl_train.py first."}

    df = pd.read_csv(path)
    for col in ["makespan_min", "avg_flow_time_min", "total_tardiness_min", "energy_kWh", "CO2_kg"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df.fillna("").to_dict(orient="records")


# ------------------ NEW ✅ DISPATCH TRACE (JOB-WISE ORDER) ------------------
@app.get("/dispatch-trace")
def get_dispatch_trace(rule: str = "EDD", limit: int = 300):
    """
    Shows job-wise scheduling decisions from:
    dispatch_trace_EDD.csv / dispatch_trace_SPT.csv / dispatch_trace_FCFS.csv
    """
    rule = (rule or "EDD").upper().strip()
    path = Path(f"dispatch_trace_{rule}.csv")
    if not path.exists():
        return {"error": f"{path.name} not found. Run event_based_twin.py to generate trace files."}

    df = pd.read_csv(path)

    # keep only latest N rows to avoid heavy payload
    if limit and len(df) > int(limit):
        df = df.head(int(limit))

    # safe numeric conversion
    for col in ["time_start", "time_end", "machine", "job_id", "stage_index", "due_date", "pt_min", "op_energy_kWh", "op_CO2_kg"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    return df.fillna("").to_dict(orient="records")


# ===================== QUALITY MODEL (MODEL 3) =====================
@app.get("/defect")
def predict_defect(speed_rpm: float, temperature_c: float, cutting_depth_mm: float, coolant_flow_lpm: float):
    X = pd.DataFrame([{
        "parameter_speed": speed_rpm,
        "temperature": temperature_c,
        "cutting_depth": cutting_depth_mm,
        "coolant_flow": coolant_flow_lpm,
    }])

    pred_encoded = model3_defect.predict(X)[0]
    pred_label = model3_target_encoder.inverse_transform([pred_encoded])[0]

    return {"defect_present": int(pred_encoded), "defect_label": str(pred_label)}


# ================== MAINTENANCE MODEL (MODEL 4) ====================
@app.get("/maintenance")
def predict_failure(
    speed: float,
    cycle_time: float,
    idle_time: float,
    power_kw: float,
    avg_temperature_c: float,
    vibration_level: float,
    downtime_hours: float,
):
    X = pd.DataFrame([{
        "speed": speed,
        "cycle_time": cycle_time,
        "idle_time": idle_time,
        "power_consumption": power_kw,
        "temperature": avg_temperature_c,
        "vibration": vibration_level,
        "downtime_hours": downtime_hours,
    }])

    pred_encoded = model4_maintenance.predict(X)[0]
    pred_label = model4_target_encoder.inverse_transform([pred_encoded])[0]

    return {"failure_risk": int(pred_encoded), "failure_label": str(pred_label)}
