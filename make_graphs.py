from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

OUT_DIR = Path("graphs")
OUT_DIR.mkdir(exist_ok=True)

def save_bar(df, xcol, ycol, title, fname, ylabel=None):
    df = df.copy()
    df[ycol] = pd.to_numeric(df[ycol], errors="coerce")
    df = df.dropna(subset=[ycol])

    plt.figure()
    plt.bar(df[xcol].astype(str), df[ycol])
    plt.title(title)
    plt.ylabel(ylabel or ycol)
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(OUT_DIR / f"{fname}.png", dpi=300)
    plt.savefig(OUT_DIR / f"{fname}.pdf")
    plt.close()

# -------- 1) Workflow RL results --------
wf_path = Path("rl_vs_rules_results.csv")
if wf_path.exists():
    wf = pd.read_csv(wf_path)
    # expected cols: dispatch_rule, cycle_time, energy_kWh, CO2_kg, throughput, wip
    save_bar(wf, "dispatch_rule", "cycle_time", "Workflow: Cycle Time by Rule", "wf_cycle_time", "Cycle Time")
    save_bar(wf, "dispatch_rule", "energy_kWh", "Workflow: Energy (kWh) by Rule", "wf_energy_kwh", "Energy (kWh)")
    save_bar(wf, "dispatch_rule", "CO2_kg", "Workflow: CO2 (kg) by Rule", "wf_co2_kg", "CO2 (kg)")
    save_bar(wf, "dispatch_rule", "throughput", "Workflow: Throughput by Rule", "wf_throughput", "Throughput")
    save_bar(wf, "dispatch_rule", "wip", "Workflow: WIP by Rule", "wf_wip", "WIP")

# -------- 2) Event-based RL results --------
ev_path = Path("event_based_rl_vs_rules.csv")
if ev_path.exists():
    ev = pd.read_csv(ev_path)
    # expected cols: policy, makespan_min, avg_flow_time_min, total_tardiness_min, energy_kWh, CO2_kg
    save_bar(ev, "policy", "makespan_min", "Event-based: Makespan by Policy", "ev_makespan_min", "Makespan (min)")
    save_bar(ev, "policy", "avg_flow_time_min", "Event-based: Avg Flow Time by Policy", "ev_avg_flow_time_min", "Avg Flow Time (min)")
    save_bar(ev, "policy", "total_tardiness_min", "Event-based: Total Tardiness by Policy", "ev_total_tardiness_min", "Total Tardiness (min)")
    save_bar(ev, "policy", "energy_kWh", "Event-based: Energy (kWh) by Policy", "ev_energy_kwh", "Energy (kWh)")
    save_bar(ev, "policy", "CO2_kg", "Event-based: CO2 (kg) by Policy", "ev_co2_kg", "CO2 (kg)")

print("Done. Saved graphs in folder:", OUT_DIR.resolve())
