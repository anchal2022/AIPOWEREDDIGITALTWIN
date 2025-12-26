import pandas as pd

def simulate_layout():
    """
    Layout-wise KPIs from OptimizationSimulationdataset.csv
    API: /layouts   (no parameters)
    """

    print("\n------ LAYOUT SIMULATION STARTED ------\n")

    # CSV load
    df = pd.read_csv("Datasets/OptimizationSimulationdataset.csv")

    # Columns in CSV:
    # scenario_id, layout_type, total_machine_count, process_time_factor,
    # buffer_size, shift_hours, throughput_output, WIP, cycle_time,
    # defect_rate_percent, LES, BSI, resilience_score, cost_saving_percent, CAPS

    grouped = df.groupby("layout_type").agg({
        "throughput_output": "mean",
        "WIP": "mean",
        "cycle_time": "mean",
        "defect_rate_percent": "mean",
        "LES": "mean",
        "BSI": "mean",
        "CAPS": "mean",
        "resilience_score": "mean",
        "cost_saving_percent": "mean",
    }).reset_index()

    layouts = []
    for _, row in grouped.iterrows():
        print(f"--- {row['layout_type']} ---")
        print(f"Throughput : {row['throughput_output']:.2f}")
        print(f"WIP        : {row['WIP']:.2f}")
        print(f"Cycle Time : {row['cycle_time']:.2f}")
        print(f"Defect Rate: {row['defect_rate_percent']:.2f}")
        print(f"LES        : {row['LES']:.2f}")
        print(f"BSI        : {row['BSI']:.2f}")
        print(f"CAPS       : {row['CAPS']:.2f}")
        print()

        layouts.append({
            "layout_type": str(row["layout_type"]),
            "throughput": float(row["throughput_output"]),
            "wip": float(row["WIP"]),
            "cycle_time": float(row["cycle_time"]),
            "defect_rate": float(row["defect_rate_percent"]),
            "les": float(row["LES"]),
            "bsi": float(row["BSI"]),
            "caps": float(row["CAPS"]),
            "resilience_score": float(row["resilience_score"]),
            "cost_saving_percent": float(row["cost_saving_percent"]),
        })

    print("\n------ LAYOUT SIMULATION COMPLETE ------\n")

    # FastAPI /layouts ke liye return
    return {"layouts": layouts}


if __name__ == "__main__":
    simulate_layout()
