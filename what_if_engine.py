# what_if_engine.py

import pandas as pd
import numpy as np
import joblib

# ---------------------------------------------------
# LOAD MODEL 1 (Performance model) + ENCODER
# ---------------------------------------------------
try:
    model1_performance = joblib.load("models/model1_performance_rf.pkl")
    model1_layout_encoder = joblib.load("models/model1_layout_encoder.pkl")
except Exception:
    # Agar model load nahi hua, tab bhi code chale – bas heuristic use karega
    model1_performance = None
    model1_layout_encoder = None

# ---------------------------------------------------
# LOAD BASELINE DATA (same as Model 1 training data)
# ---------------------------------------------------
df = pd.read_csv("Datasets/OptimizationSimulationdataset.csv")

# Expected columns in this CSV:
# scenario_id, layout_type, total_machine_count, process_time_factor,
# buffer_size, shift_hours, throughput_output, WIP, cycle_time,
# defect_rate_percent, LES, BSI, resilience_score, cost_saving_percent, CAPS


# ---------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------
VALID_LAYOUTS = ["Cellular", "Circular", "Linear", "Parallel", "U-Shaped"]


def _normalize_layout(layout_type: str) -> str:
    """
    User ne jo bhi likha ho (cellular, CELLULAR, u shaped, etc.),
    usko clean karke canonical name return karega.
    """
    if not isinstance(layout_type, str):
        return "Cellular"

    name = layout_type.strip().lower()

    if "cell" in name:
        return "Cellular"
    if "circ" in name:
        return "Circular"
    if "lin" in name:
        return "Linear"
    if "paral" in name:
        return "Parallel"
    if "u-shape" in name or "u shape" in name or "u_shaped" in name:
        return "U-Shaped"

    # Agar CSV me mil jaye to use hi rakh lo
    unique_layouts = [str(x) for x in df["layout_type"].unique()]
    for u in unique_layouts:
        if u.lower() == name:
            return u

    # Default
    return "Cellular"


def _safe_div(a, b, default=0.0):
    try:
        if b == 0:
            return default
        return a / b
    except Exception:
        return default


# ---------------------------------------------------
# MAIN WHAT-IF FUNCTION
# ---------------------------------------------------
def what_if(layout_type: str,
            machine_count: int,
            speed_factor: float,
            buffer_size: int):
    """
    What-If Engine
    Input: layout_type, machine_count, speed_factor, buffer_size
    Output: predicted_throughput, predicted_WIP, predicted_cycle_time
    """

    # 1) Layout clean karo
    layout_norm = _normalize_layout(layout_type)

    # 2) Baseline rows (usi layout ke)
    base = df[df["layout_type"] == layout_norm].copy()
    if base.empty:
        # safety: agar kuch reason se empty ho gaya, toh pure df ka avg le lo
        base = df.copy()

    base_throughput = float(base["throughput_output"].mean())
    base_wip = float(base["WIP"].mean())
    base_cycle = float(base["cycle_time"].mean())

    base_machines = float(base["total_machine_count"].mean())
    base_speed = float(base["process_time_factor"].mean())
    base_buffer = float(base["buffer_size"].mean())

    # 3) Simple heuristic adjustment factors
    mc_factor = _safe_div(machine_count, base_machines or 1.0, 1.0)
    sp_factor = _safe_div(speed_factor, base_speed or 1.0, speed_factor or 1.0)
    buf_factor = _safe_div(buffer_size, base_buffer or 1.0, 1.0)

    # Limits so that values realistic rahein
    mc_factor = max(0.5, min(mc_factor, 1.5))
    sp_factor = max(0.5, min(sp_factor, 1.5))
    buf_factor = max(0.7, min(buf_factor, 1.3))

    # 4) Heuristic prediction (yeh hamesha chalega)
    predicted_throughput = base_throughput * mc_factor * sp_factor
    predicted_cycle_time = base_cycle / sp_factor       # speed ↑ → cycle time ↓
    predicted_wip = base_wip * buf_factor

    # 5) Try ML Model 1 (agar load hua ho)
    if model1_performance is not None and model1_layout_encoder is not None:
        try:
            # layout ko encoder ke format me convert karo
            layout_encoded = model1_layout_encoder.transform([layout_norm])[0]

            # NOTE: columns ka exact naam training ke time wale se match hona chahiye.
            X_model = pd.DataFrame([{
                "layout_encoded": float(layout_encoded),
                "total_machine_count": float(machine_count),
                "process_time_factor": float(speed_factor),
                "buffer_size": float(buffer_size),
            }])

            y_pred = model1_performance.predict(X_model)

            # Multi-output RF => shape (1, 3)
            if np.ndim(y_pred) == 2 and y_pred.shape[1] >= 3:
                predicted_throughput = float(y_pred[0, 0])
                predicted_wip = float(y_pred[0, 1])
                predicted_cycle_time = float(y_pred[0, 2])
            elif np.ndim(y_pred) == 1:
                predicted_throughput = float(y_pred[0])

        except Exception as e:
            # Agar model / encoder fail kare, toh heuristic values hi use karo
            print("WARNING: Model1 what-if prediction failed, using heuristic only:", e)

    # 6) Final response (FastAPI ko yahi dict milta hai)
    return {
        "layout_type": layout_norm,
        "machine_count": int(machine_count),
        "speed_factor": float(speed_factor),
        "buffer_size": int(buffer_size),
        "predicted_throughput": float(predicted_throughput),
        "predicted_WIP": float(predicted_wip),
        "predicted_cycle_time": float(predicted_cycle_time),
    }


# Local test
if __name__ == "__main__":
    test = what_if("cellular", 18, 1.0, 50)
    print(test)
