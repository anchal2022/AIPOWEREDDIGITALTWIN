import pickle
import pandas as pd
from workflow_simulation import simulate_workflow, _load_stage_power_map

ACTIONS = ["FCFS", "SPT", "EDD"]

def discretize_state(throughput, wip):
    t_bin = 0 if throughput < 200 else (1 if throughput < 500 else 2)
    w_bin = 0 if wip < 50 else (1 if wip < 150 else 2)
    return (t_bin, w_bin)

def rl_pick_rule(Q):
    # get current state (use FCFS once just to read state)
    base = simulate_workflow(dispatch_rule="FCFS")
    s = discretize_state(base["throughput"], base["wip"])
    if s not in Q:
        return "FCFS"  # fallback
    a = int(max(range(3), key=lambda i: Q[s][i]))
    return ACTIONS[a]

def main():
    # load Q
    with open("q_table.pkl", "rb") as f:
        Q = pickle.load(f)

    results = []

    # Baselines
    for rule in ["FCFS", "SPT", "EDD"]:
        r = simulate_workflow(dispatch_rule=rule)
        results.append(r)

    # RL-selected run
    best_rule = rl_pick_rule(Q)
    r_rl = simulate_workflow(dispatch_rule=best_rule)
    r_rl["dispatch_rule"] = f"RL({best_rule})"
    results.append(r_rl)

    df = pd.DataFrame(results)[
        ["dispatch_rule","throughput","wip","cycle_time","energy_kWh","CO2_kg","defect_rate","bottleneck"]
    ]

    df.to_csv("rl_vs_rules_results.csv", index=False)
    print("\nSaved: rl_vs_rules_results.csv")
    print(df)

if __name__ == "__main__":
    main()
