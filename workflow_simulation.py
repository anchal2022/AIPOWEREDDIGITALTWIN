import pandas as pd
from metrics import compute_defect_rate  # foundation metric helper

# Dispatch rules
VALID_RULES = {"FCFS", "SPT", "EDD"}

def _rule_multipliers(dispatch_rule: str):
    """
    Simple heuristic multipliers (because this file is an aggregate workflow model,
    not a full event-based queue simulator).

    You can tune these later after you add true queue/job-level scheduling.
    """
    rule = dispatch_rule.upper().strip()

    if rule == "SPT":
        return {
            "cycle_time_mult": 0.90,   # faster average flow
            "throughput_mult": 1.05,   # slightly higher output
            "wip_mult": 0.85,          # lower WIP
            "energy_mult": 0.97,       # small energy saving via less waiting/idle
        }
    if rule == "EDD":
        return {
            "cycle_time_mult": 0.95,
            "throughput_mult": 1.02,
            "wip_mult": 0.90,
            "energy_mult": 0.98,
        }

    # FCFS baseline
    return {
        "cycle_time_mult": 1.00,
        "throughput_mult": 1.00,
        "wip_mult": 1.00,
        "energy_mult": 1.00,
    }

def _load_stage_power_map():
    """
    Builds stage -> avg rated power (kW) and avg CO2 factor from the merged machine dataset.
    """
    mdf = pd.read_csv("Datasets/MachinePerformance_with_EnergyCO2.csv").copy()

    # Fallback if columns differ
    if "rated_power_kW" not in mdf.columns and "power_kw" in mdf.columns:
        mdf["rated_power_kW"] = mdf["power_kw"]
    if "grid_CO2_factor_kg_per_kWh" not in mdf.columns:
        mdf["grid_CO2_factor_kg_per_kWh"] = 0.82  # default constant

    stage_power = (
        mdf.groupby("stage_name", dropna=False)["rated_power_kW"]
        .mean()
        .to_dict()
    )

    avg_co2_factor = float(mdf["grid_CO2_factor_kg_per_kWh"].mean())
    return stage_power, avg_co2_factor


def simulate_workflow(dispatch_rule: str = "FCFS", shift_hours: float = 8.0):
    print("\n------ WORKFLOW SIMULATION STARTED ------\n")

    rule = dispatch_rule.upper().strip()
    if rule not in VALID_RULES:
        raise ValueError(f"dispatch_rule must be one of {sorted(list(VALID_RULES))}")

    mult = _rule_multipliers(rule)

    # Load workflow dataset
    wf = pd.read_csv("Datasets/productionworkflowdataset.csv").copy()

    # Expected columns:
    # stage_order, stage_name, machine_count, mean_process_time,
    # scrap_rate_percent, hourly_output_units, batch_size, avg_wip, buffer_after_capacity

    # ----- Base KPIs from workflow -----
    base_cycle_time = float(wf["mean_process_time"].sum())
    base_throughput = float(wf["hourly_output_units"].sum())
    base_wip = float(wf["avg_wip"].mean())
    avg_batch_size = float(wf["batch_size"].mean())
    avg_scrap_pct = float(wf["scrap_rate_percent"].mean())

    # Defect rate as % (foundation metric)
    defect_rate = compute_defect_rate(
        defective_units=avg_scrap_pct,  # already in %
        total_units=100.0
    )

    # ----- Apply dispatch rule effect (aggregate approximation) -----
    total_cycle_time = base_cycle_time * mult["cycle_time_mult"]
    total_output = base_throughput * mult["throughput_mult"]
    avg_wip = base_wip * mult["wip_mult"]

    # ----- Energy + CO2 (stage-level estimate using merged machine dataset) -----
    stage_power_map, avg_grid_factor = _load_stage_power_map()

    energy_kWh = 0.0
    for _, r in wf.iterrows():
        stage = str(r["stage_name"])
        mc = float(r["machine_count"])

        # mean_process_time assumed in minutes (based on your current usage)
        pt_hr = float(r["mean_process_time"]) / 60.0

        # avg rated power for this stage (fallback if not found)
        p_kW = float(stage_power_map.get(stage, 5.0))  # 5 kW safe fallback

        # energy per stage = power * time * number of machines
        energy_kWh += (p_kW * pt_hr * mc)

    # apply rule energy multiplier (small change)
    energy_kWh *= mult["energy_mult"]

    CO2_kg = energy_kWh * avg_grid_factor

    # ----- Bottleneck -----
    bottleneck_row = wf.sort_values("mean_process_time", ascending=False).iloc[0]
    bottleneck_stage = str(bottleneck_row["stage_name"])

    # ----- Prints -----
    print(f"Dispatch Rule Used: {rule}")
    print(f"Total Cycle Time: {total_cycle_time:.2f} (minutes approx)")
    print(f"Total Throughput (per hour): {total_output:.2f}")
    print(f"Average Batch Size: {avg_batch_size:.2f}")
    print(f"Average Work In Progress (WIP): {avg_wip:.2f}")
    print(f"Average Defect Rate (scrap %): {defect_rate:.2f}")
    print(f"Estimated Energy (kWh): {energy_kWh:.3f}")
    print(f"Estimated CO2 (kg): {CO2_kg:.3f}")
    print(f"Bottleneck Stage: {bottleneck_stage}")

    print("\n------ WORKFLOW SIMULATION COMPLETE ------\n")

    # Return dict for API / RL training
    return {
        "dispatch_rule": rule,
        "throughput": float(total_output),
        "wip": float(avg_wip),
        "cycle_time": float(total_cycle_time),
        "bottleneck": str(bottleneck_stage),
        "defect_rate": float(defect_rate),
        "energy_kWh": float(energy_kWh),
        "CO2_kg": float(CO2_kg),
        "shift_hours_assumed": float(shift_hours),
    }


if __name__ == "__main__":
    # quick test
    simulate_workflow(dispatch_rule="FCFS")
    simulate_workflow(dispatch_rule="SPT")
    simulate_workflow(dispatch_rule="EDD")
