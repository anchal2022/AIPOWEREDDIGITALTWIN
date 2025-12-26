import pandas as pd
from metrics import (
    compute_machine_utilization,
    compute_MDFI,
    compute_EPGU,
    compute_CWPI,
)

# Uses merged file:
# Datasets/MachinePerformance_with_EnergyCO2.csv

def machine_twin():
    print("\n------ MACHINE DIGITAL TWIN ------\n")

    df = pd.read_csv("Datasets/MachinePerformance_with_EnergyCO2.csv").copy()

    # Fallbacks (in case some columns are missing)
    if "rated_power_kW" not in df.columns and "power_kw" in df.columns:
        df["rated_power_kW"] = df["power_kw"]
    if "idle_power_kW" not in df.columns:
        df["idle_power_kW"] = (df["rated_power_kW"] * 0.15).round(3)  # safe default
    if "grid_CO2_factor_kg_per_kWh" not in df.columns:
        df["grid_CO2_factor_kg_per_kWh"] = 0.82  # default India factor (constant)

    # busy hours = shift - idle
    df["busy_hours"] = (df["shift_hours"] - df["idle_time"]).clip(lower=0)

    # Utilization
    df["utilization"] = df.apply(
        lambda r: compute_machine_utilization(r["busy_hours"], r["shift_hours"]),
        axis=1,
    )

    # Better energy model:
    # energy = (rated_power * busy_hours) + (idle_power * idle_hours)
    df["energy_kwh"] = (df["rated_power_kW"] * df["busy_hours"]) + (df["idle_power_kW"] * df["idle_time"])

    # CO2
    df["CO2_kg"] = df["energy_kwh"] * df["grid_CO2_factor_kg_per_kWh"]

    # Good units (approx)
    df["good_units"] = (df["shift_hours"] * 60.0) / df["cycle_time"]
    df["good_units"] = df["good_units"].clip(lower=1.0)

    # Energy per good unit
    df["epgu"] = df.apply(lambda r: compute_EPGU(r["energy_kwh"], r["good_units"]), axis=1)

    # CO2 per good unit (extra metric)
    df["co2_per_good_unit"] = (df["CO2_kg"] / df["good_units"]).round(6)

    ref_epgu = float(df["epgu"].mean())

    machines = []
    for _, row in df.iterrows():
        mdfi = compute_MDFI(
            micro_stop_count=row.get("micro_stop_count", row["downtime_hours"] * 3.0),
            micro_stop_minutes=row.get("micro_stop_minutes", row["downtime_hours"] * 60.0),
            shift_minutes=row["shift_hours"] * 60.0,
        )

        cwpi = compute_CWPI(
            epgu=row["epgu"],
            scrap_rate_pct=row.get("scrap_rate_percent", 0.0),
            rework_rate_pct=row.get("rework_rate_percent", 0.0),
            ref_epgu=ref_epgu,
        )

        machines.append({
            "machine_id": str(row["machine_id"]),
            "machine_type": str(row["machine_type"]),
            "stage_name": str(row["stage_name"]),
            "cycle_time": float(row["cycle_time"]),
            "idle_time": float(row["idle_time"]),
            "shift_hours": float(row["shift_hours"]),
            "utilization": float(row["utilization"]),
            "rated_power_kW": float(row["rated_power_kW"]),
            "idle_power_kW": float(row["idle_power_kW"]),
            "energy_kwh": float(row["energy_kwh"]),
            "CO2_kg": float(row["CO2_kg"]),
            "epgu_kWh_per_good": float(row["epgu"]),
            "co2_per_good_unit": float(row["co2_per_good_unit"]),
            "failure_occurred": str(row["failure_occurred"]),
            "downtime_hours": float(row["downtime_hours"]),
            "mdfi": float(mdfi),
            "cwpi": float(cwpi),
        })

    print("------ MACHINE TWIN COMPLETE ------")
    return {"machines": machines}


if __name__ == "__main__":
    machine_twin()
