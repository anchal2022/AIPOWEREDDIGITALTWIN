import pandas as pd

# paths (update if your folder name is different)
machine_path = "Datasets/MachinePerformancedatabase.csv"
energy_path  = "Datasets/Energy_CO2_Map_aligned.csv"

# read
df_m = pd.read_csv(machine_path)
df_e = pd.read_csv(energy_path)

# merge on machine_id (safe left join keeps all machine rows)
merged = df_m.merge(
    df_e[["machine_id", "rated_power_kW", "idle_power_kW",
          "grid_CO2_factor_kg_per_kWh", "energy_price_INR_per_kWh"]],
    on="machine_id",
    how="left"
)

# optional: if your machine file already has power_kw and you want to fill missing
if "power_kw" in merged.columns:
    merged["rated_power_kW"] = merged["rated_power_kW"].fillna(merged["power_kw"])

# save as NEW file (don’t overwrite old one)
out_path = "Datasets/MachinePerformance_with_EnergyCO2.csv"
merged.to_csv(out_path, index=False)

print("Saved:", out_path)
print("Missing energy rows:", merged["rated_power_kW"].isna().sum())
