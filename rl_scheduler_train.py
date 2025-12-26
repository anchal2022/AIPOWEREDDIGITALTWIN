import numpy as np
import pandas as pd
from workflow_simulation import simulate_workflow
import pickle


ACTIONS = ["FCFS", "SPT", "EDD"]

def discretize_state(throughput, wip):
    # very simple bins (you can refine later)
    t_bin = 0 if throughput < 200 else (1 if throughput < 500 else 2)
    w_bin = 0 if wip < 50 else (1 if wip < 150 else 2)
    return (t_bin, w_bin)

def train_q_learning(episodes=500):
    Q = {}  # dict: state -> [Q for 3 actions]

    alpha = 0.2
    gamma = 0.9
    epsilon = 0.2

    for ep in range(episodes):
        # get baseline state from workflow run (no RL action yet)
        base = simulate_workflow(dispatch_rule="FCFS")  # just to read current stats
        s = discretize_state(base["throughput"], base["wip"])

        if s not in Q:
            Q[s] = np.zeros(len(ACTIONS))

        # epsilon-greedy action
        if np.random.rand() < epsilon:
            a = np.random.randint(len(ACTIONS))
        else:
            a = int(np.argmax(Q[s]))

        result = simulate_workflow(dispatch_rule=ACTIONS[a])

        # reward: minimize cycle time + energy + CO2 (weights tune kar sakti ho)
        reward = -(result["cycle_time"] + 0.05*result["energy_kWh"] + 0.05*result["CO2_kg"])

        # next state (same idea)
        s2 = discretize_state(result["throughput"], result["wip"])
        if s2 not in Q:
            Q[s2] = np.zeros(len(ACTIONS))

        Q[s][a] = (1-alpha)*Q[s][a] + alpha*(reward + gamma*np.max(Q[s2]))

        if (ep+1) % 50 == 0:
            print(f"Episode {ep+1}/{episodes} done")

    return Q

if __name__ == "__main__":
    Q = train_q_learning(episodes=500)
    print("\nLearned policy:")
    for state, qvals in Q.items():
        print(state, "->", ACTIONS[int(np.argmax(qvals))])
# after training (when Q is ready)
with open("q_table.pkl", "wb") as f:
    pickle.dump(Q, f)

print("Saved Q-table: q_table.pkl")