import os
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import r2_score, mean_squared_error, accuracy_score, classification_report
from sklearn.preprocessing import LabelEncoder
import joblib

# -------------------------------------------------------------------
#  Ensure models folder exists
# -------------------------------------------------------------------
os.makedirs("models", exist_ok=True)

# ===================================================================
#  MODEL 1 – Performance Prediction (throughput, WIP, cycle_time)
#  Dataset: OptimizationSimulationdataset.csv
# ===================================================================

def train_performance_model():
    print("\n====== TRAINING MODEL 1: PERFORMANCE PREDICTION ======\n")

    df = pd.read_csv("Datasets/OptimizationSimulationdataset.csv")

    # New CSV columns:
    # scenario_id, layout_type, total_machine_count, process_time_factor,
    # buffer_size, shift_hours, throughput_output, WIP, cycle_time, ...

    # Take required columns from new CSV
    X_raw = df[['layout_type', 'total_machine_count',
                'process_time_factor', 'buffer_size']].copy()

    # Rename so that backend/front-end can still use "machine_count"
    X = X_raw.rename(columns={
        'total_machine_count': 'machine_count'
    })

    # Encode layout_type (categorical)
    layout_encoder = LabelEncoder()
    X['layout_type'] = layout_encoder.fit_transform(X['layout_type'])

    # Targets: throughput_output, WIP, cycle_time
    y = df[['throughput_output', 'WIP', 'cycle_time']].copy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = RandomForestRegressor(
        n_estimators=200,
        random_state=42
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)

    print("R2 Score (multi-output):",
          r2_score(y_test, y_pred, multioutput="uniform_average"))
    print("MSE:", mean_squared_error(y_test, y_pred))

    # Save model + encoder
    joblib.dump(model, "models/model1_performance_rf.pkl")
    joblib.dump(layout_encoder, "models/model1_layout_encoder.pkl")

    print("\nSaved: models/model1_performance_rf.pkl")
    print("Saved: models/model1_layout_encoder.pkl")
    print("\n====== MODEL 1 TRAINING COMPLETE ======\n")


# -------------------------------------------------------------------
#  MODEL 2 – Optimization Recommendation (uses Model 1)
# -------------------------------------------------------------------

def recommend_best_config(candidate_configs):
    """
    candidate_configs = list of dicts, e.g.
    [
      {'layout_type': 'Circular', 'machine_count': 10, 'process_time_factor': 0.9, 'buffer_size': 50},
      {'layout_type': 'Parallel', 'machine_count': 8,  'process_time_factor': 1.1, 'buffer_size': 40},
    ]
    Returns the best config based on: HIGH throughput, LOW WIP, LOW cycle_time
    """

    model = joblib.load("models/model1_performance_rf.pkl")
    layout_encoder = joblib.load("models/model1_layout_encoder.pkl")

    df_candidates = pd.DataFrame(candidate_configs)

    # Encode layout_type using same encoder
    df_encoded = df_candidates.copy()
    df_encoded['layout_type'] = layout_encoder.transform(df_encoded['layout_type'])

    preds = model.predict(df_encoded)  # columns: [throughput, WIP, cycle_time]

    scores = []
    for t, w, c in preds:
        score = (t) - (w * 0.5) - (c * 0.5)
        scores.append(score)

    best_index = int(pd.Series(scores).idxmax())
    best_config = candidate_configs[best_index]
    best_pred = preds[best_index]

    print("\n====== MODEL 2: OPTIMIZATION RECOMMENDATION ======")
    print("Best Config:", best_config)
    print("Predicted Throughput:", best_pred[0])
    print("Predicted WIP:", best_pred[1])
    print("Predicted Cycle Time:", best_pred[2])
    print("==================================================\n")

    return best_config, best_pred


# ===================================================================
#  MODEL 3 – Defect Prediction (Quality)
#  Dataset: QualityDefectdataset.csv
# ===================================================================

def train_defect_prediction_model():
    print("\n====== TRAINING MODEL 3: DEFECT PREDICTION ======\n")

    df = pd.read_csv("Datasets/QualityDefectdataset.csv")

    # New CSV columns:
    # stage_name, speed_rpm, temperature_c, cutting_depth_mm,
    # coolant_flow_lpm, defect_present, defect_type

    X_raw = df[['speed_rpm', 'temperature_c',
                'cutting_depth_mm', 'coolant_flow_lpm']].copy()

    # Rename to old logical names used in backend
    X = X_raw.rename(columns={
        'speed_rpm': 'parameter_speed',
        'temperature_c': 'temperature',
        'cutting_depth_mm': 'cutting_depth',
        'coolant_flow_lpm': 'coolant_flow'
    })

    y = df['defect_present']

    # Encode target (Yes/No or text -> 0/1 etc.)
    target_encoder = LabelEncoder()
    y_encoded = target_encoder.fit_transform(y)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42
    )

    clf = RandomForestClassifier(
        n_estimators=200,
        random_state=42
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print("Accuracy:", acc)
    print("\nClassification Report:\n")
    print(classification_report(y_test, y_pred))

    # Save model + encoder
    joblib.dump(clf, "models/model3_defect_rf.pkl")
    joblib.dump(target_encoder, "models/model3_target_encoder.pkl")

    print("\nSaved: models/model3_defect_rf.pkl")
    print("Saved: models/model3_target_encoder.pkl")
    print("\n====== MODEL 3 TRAINING COMPLETE ======\n")


# ===================================================================
#  MODEL 4 – Predictive Maintenance
#  Dataset: MachinePerformancedatabase.csv
# ===================================================================

def train_predictive_maintenance_model():
    print("\n====== TRAINING MODEL 4: PREDICTIVE MAINTENANCE ======\n")

    df = pd.read_csv("Datasets/MachinePerformancedatabase.csv")

    # New CSV columns:
    # machine_id, machine_type, stage_name, speed, cycle_time, idle_time,
    # power_kw, avg_temperature_c, vibration_level,
    # failure_occurred, downtime_hours, shift_hours

    X_raw = df[['speed', 'cycle_time', 'idle_time',
                'power_kw', 'avg_temperature_c',
                'vibration_level', 'downtime_hours']].copy()

    # Rename to old logical names used in backend
    X = X_raw.rename(columns={
        'power_kw': 'power_consumption',
        'avg_temperature_c': 'temperature',
        'vibration_level': 'vibration'
    })

    y = df['failure_occurred']

    # Encode target (0/1 or text)
    target_encoder = LabelEncoder()
    y_encoded = target_encoder.fit_transform(y)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42
    )

    clf = RandomForestClassifier(
        n_estimators=200,
        random_state=42
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print("Accuracy:", acc)
    print("\nClassification Report:\n")
    print(classification_report(y_test, y_pred))

    # Save model + encoder
    joblib.dump(clf, "models/model4_maintenance_rf.pkl")
    joblib.dump(target_encoder, "models/model4_target_encoder.pkl")

    print("\nSaved: models/model4_maintenance_rf.pkl")
    print("Saved: models/model4_target_encoder.pkl")
    print("\n====== MODEL 4 TRAINING COMPLETE ======\n")


# ===================================================================
#  MAIN – Run all trainings
# ===================================================================

if __name__ == "__main__":
    train_performance_model()
    train_defect_prediction_model()
    train_predictive_maintenance_model()

    # Example use of MODEL 2 (Optimization)
    example_configs = [
        {'layout_type': 'Circular', 'machine_count': 10, 'process_time_factor': 0.9, 'buffer_size': 50},
        {'layout_type': 'Parallel', 'machine_count': 8,  'process_time_factor': 1.1, 'buffer_size': 40},
        {'layout_type': 'U-Shaped', 'machine_count': 12, 'process_time_factor': 1.0, 'buffer_size': 60},
    ]
    recommend_best_config(example_configs)
