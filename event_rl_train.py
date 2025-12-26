import simpy
import random
import pickle
import pandas as pd


ACTIONS = ["FCFS", "SPT", "EDD"]  # RL chooses one of these at each decision


# -----------------------------
# Helpers
# -----------------------------
def _parse_failure_flag(x):
    s = str(x).strip().lower()
    return s in ["1", "true", "yes", "y", "fail", "failed"]


def q_bin(q_len):
    # small state space
    if q_len <= 2:
        return 0
    if q_len <= 5:
        return 1
    return 2


def slack_bin(slack, total_mean_pt):
    # slack = min_due - now (minutes)
    if slack < 0:
        return 0  # already late
    if slack < 0.5 * total_mean_pt:
        return 1
    if slack < 1.0 * total_mean_pt:
        return 2
    return 3


# -----------------------------
# Job + Stage Simulation
# -----------------------------
class Job:
    def __init__(self, jid, route, stage_pt_map, due_date):
        self.jid = jid
        self.route = route
        self.stage_pt_map = stage_pt_map
        self.stage_idx = 0
        self.due_date = float(due_date)

        self.start_time = None
        self.finish_time = None

    def current_stage(self):
        return self.route[self.stage_idx]

    def next_pt_min(self):
        return float(self.stage_pt_map[self.current_stage()])

    def is_done(self):
        return self.stage_idx >= len(self.route)

    def advance(self):
        self.stage_idx += 1


class Stage:
    def __init__(
        self,
        env,
        name,
        stage_idx,
        capacity,
        stage_pt_map,
        power_kW,
        co2_factor,
        fail_prob,
        avg_downtime_min,
        policy_fn,
        tracker,
    ):
        self.env = env
        self.name = name
        self.stage_idx = int(stage_idx)
        self.capacity = int(capacity)
        self.stage_pt_map = stage_pt_map

        self.power_kW = float(power_kW)
        self.co2_factor = float(co2_factor)

        # breakdown params (optional)
        self.fail_prob = float(fail_prob)
        self.avg_downtime_min = float(avg_downtime_min)

        self.policy_fn = policy_fn  # RL/baseline decision maker
        self.tracker = tracker

        self.queue = []
        self.queue_event = env.event()

        for m in range(self.capacity):
            env.process(self.machine_worker(machine_index=m))

    def put(self, job: Job):
        self.queue.append(job)
        if not self.queue_event.triggered:
            self.queue_event.succeed()

    def select_job(self, rule: str):
        if not self.queue:
            return None

        rule = (rule or "FCFS").upper().strip()

        if rule == "SPT":
            idx = min(range(len(self.queue)), key=lambda i: self.queue[i].next_pt_min())
            return self.queue.pop(idx)

        if rule == "EDD":
            idx = min(range(len(self.queue)), key=lambda i: self.queue[i].due_date)
            return self.queue.pop(idx)

        return self.queue.pop(0)  # FCFS

    def machine_worker(self, machine_index: int):
        while True:
            while not self.queue:
                self.queue_event = self.env.event()
                yield self.queue_event

            # ---- Decision point (RL chooses rule) ----
            now = self.env.now
            qlen = len(self.queue)
            min_due = min(j.due_date for j in self.queue)
            pt_min = min(j.next_pt_min() for j in self.queue)
            slack = min_due - now

            state = self.policy_fn.build_state(
                stage_idx=self.stage_idx,
                qlen=qlen,
                slack=slack,
                pt_min=pt_min,
                total_mean_pt=self.tracker["total_mean_pt"],
            )

            action_idx = self.policy_fn.act(state)
            rule = ACTIONS[action_idx]

            # store (state, action) for RL update later
            self.tracker["traj"].append((state, action_idx))

            job = self.select_job(rule)
            if job is None:
                yield self.env.timeout(1)
                continue

            if job.start_time is None:
                job.start_time = now

            # processing time with small randomness
            base_pt = float(job.next_pt_min())
            pt = max(0.5, random.uniform(0.9 * base_pt, 1.1 * base_pt))  # minutes

            yield self.env.timeout(pt)

            # breakdown/downtime event
            if self.fail_prob > 0 and random.random() < self.fail_prob:
                dt = max(1.0, random.uniform(0.5, 1.5) * self.avg_downtime_min)
                yield self.env.timeout(dt)

            # energy + CO2
            kwh = self.power_kW * (pt / 60.0)
            self.tracker["energy_kWh"] += kwh
            self.tracker["CO2_kg"] += kwh * self.co2_factor

            # move to next stage / finish
            job.advance()
            if job.is_done():
                job.finish_time = self.env.now
                self.tracker["done_jobs"].append(job)
                self.tracker["done_count"] += 1
                if self.tracker["done_count"] >= self.tracker["target_jobs"]:
                    if not self.tracker["all_done_event"].triggered:
                        self.tracker["all_done_event"].succeed()
            else:
                next_stage = job.current_stage()
                self.tracker["stages"][next_stage].put(job)


# -----------------------------
# Policy objects
# -----------------------------
class FixedRulePolicy:
    """Always returns the same rule index (0 FCFS, 1 SPT, 2 EDD)."""
    def __init__(self, rule_name: str):
        rule_name = rule_name.upper().strip()
        self.a = ACTIONS.index(rule_name)

    def build_state(self, **kwargs):
        # state not used in fixed policy, but we must return something hashable
        return ("fixed",)

    def act(self, state):
        return self.a


class QLearningPolicy:
    def __init__(self, epsilon=0.2):
        self.Q = {}  # state -> [q0,q1,q2]
        self.epsilon = float(epsilon)

    def build_state(self, stage_idx, qlen, slack, pt_min, total_mean_pt):
        # small discrete state
        return (
            int(stage_idx),
            q_bin(int(qlen)),
            slack_bin(float(slack), float(total_mean_pt)),
        )

    def act(self, state):
        if state not in self.Q:
            self.Q[state] = [0.0, 0.0, 0.0]

        # epsilon-greedy
        if random.random() < self.epsilon:
            return random.randint(0, 2)

        qvals = self.Q[state]
        return int(max(range(3), key=lambda i: qvals[i]))

    def update_episode(self, traj, reward, alpha=0.15):
        # Monte-Carlo style: same final reward assigned to visited (state, action)
        for (s, a) in traj:
            if s not in self.Q:
                self.Q[s] = [0.0, 0.0, 0.0]
            self.Q[s][a] = (1 - alpha) * self.Q[s][a] + alpha * reward


# -----------------------------
# Core simulation runner
# -----------------------------
def run_episode(policy_obj, n_jobs=50, due_lo=1.2, due_hi=1.8, seed=123):
    random.seed(seed)

    wf = pd.read_csv("Datasets/productionworkflowdataset.csv").copy()
    md = pd.read_csv("Datasets/MachinePerformance_with_EnergyCO2.csv").copy()

    wf = wf.sort_values("stage_order")
    route = wf["stage_name"].astype(str).tolist()

    stage_pt_map = dict(zip(wf["stage_name"].astype(str), wf["mean_process_time"]))
    stage_capacity = dict(zip(wf["stage_name"].astype(str), wf["machine_count"]))

    # power map
    if "rated_power_kW" not in md.columns and "power_kw" in md.columns:
        md["rated_power_kW"] = md["power_kw"]
    stage_power = md.groupby("stage_name")["rated_power_kW"].mean().to_dict()

    # CO2 factor
    co2_factor = float(md["grid_CO2_factor_kg_per_kWh"].mean()) if "grid_CO2_factor_kg_per_kWh" in md.columns else 0.82

    # failure probability + downtime (stage-wise)
    if "failure_occurred" in md.columns:
        md["_failflag"] = md["failure_occurred"].apply(_parse_failure_flag)
        stage_fail_prob = md.groupby("stage_name")["_failflag"].mean().to_dict()
    else:
        stage_fail_prob = {}

    if "downtime_hours" in md.columns:
        stage_down_min = (md.groupby("stage_name")["downtime_hours"].mean() * 60.0).to_dict()
    else:
        stage_down_min = {}

    env = simpy.Environment()

    total_mean_pt = sum(float(stage_pt_map[s]) for s in route)

    tracker = {
        "energy_kWh": 0.0,
        "CO2_kg": 0.0,
        "done_jobs": [],
        "done_count": 0,
        "target_jobs": int(n_jobs),
        "all_done_event": env.event(),
        "stages": {},
        "traj": [],  # (state, action) list for RL
        "total_mean_pt": float(total_mean_pt),
    }

    # build stages
    for idx, st in enumerate(route):
        power_kW = float(stage_power.get(st, 5.0))
        cap = int(stage_capacity.get(st, 1))
        fail_p = float(stage_fail_prob.get(st, 0.0))
        down_m = float(stage_down_min.get(st, 0.0))

        tracker["stages"][st] = Stage(
            env=env,
            name=st,
            stage_idx=idx,
            capacity=cap,
            stage_pt_map=stage_pt_map,
            power_kW=power_kW,
            co2_factor=co2_factor,
            fail_prob=fail_p,
            avg_downtime_min=down_m,
            policy_fn=policy_obj,
            tracker=tracker,
        )

    # generate jobs
    for j in range(n_jobs):
        due = total_mean_pt * random.uniform(due_lo, due_hi)
        job = Job(jid=j + 1, route=route, stage_pt_map=stage_pt_map, due_date=due)
        tracker["stages"][route[0]].put(job)

    env.run(until=tracker["all_done_event"])

    makespan = max(j.finish_time for j in tracker["done_jobs"])
    avg_flow = sum((j.finish_time - j.start_time) for j in tracker["done_jobs"]) / n_jobs
    tardiness = sum(max(0, j.finish_time - j.due_date) for j in tracker["done_jobs"])

    return {
        "makespan_min": float(makespan),
        "avg_flow_time_min": float(avg_flow),
        "total_tardiness_min": float(tardiness),
        "energy_kWh": float(tracker["energy_kWh"]),
        "CO2_kg": float(tracker["CO2_kg"]),
        "traj": tracker["traj"],
        "total_mean_pt": float(total_mean_pt),
    }


# -----------------------------
# Train + Evaluate
# -----------------------------
def train_rl(episodes=200, n_jobs=50):
    rl = QLearningPolicy(epsilon=0.25)

    # weights for multi-objective (tune if needed)
    w_makespan = 1.0
    w_tard = 0.0005      # tardiness is huge in your runs, so small weight
    w_energy = 0.02
    w_co2 = 0.02

    for ep in range(1, episodes + 1):
        # randomize scenario per episode (so RL learns "dynamic")
        due_lo = random.choice([1.1, 1.2, 1.3])
        due_hi = random.choice([1.6, 1.8, 2.0])
        seed = 1000 + ep

        res = run_episode(rl, n_jobs=n_jobs, due_lo=due_lo, due_hi=due_hi, seed=seed)

        # cost -> reward
        cost = (
            w_makespan * res["makespan_min"]
            + w_tard * res["total_tardiness_min"]
            + w_energy * res["energy_kWh"]
            + w_co2 * res["CO2_kg"]
        )
        reward = -cost

        rl.update_episode(res["traj"], reward, alpha=0.15)

        # decay exploration slowly
        rl.epsilon = max(0.05, rl.epsilon * 0.995)

        if ep % 25 == 0:
            print(f"Episode {ep}/{episodes} done | epsilon={rl.epsilon:.3f}")

    return rl


def evaluate(policy_name, policy_obj, runs=5, n_jobs=50):
    rows = []
    for r in range(runs):
        res = run_episode(policy_obj, n_jobs=n_jobs, due_lo=1.2, due_hi=1.8, seed=5000 + r)
        row = {
            "policy": policy_name,
            "run": r + 1,
            "makespan_min": res["makespan_min"],
            "avg_flow_time_min": res["avg_flow_time_min"],
            "total_tardiness_min": res["total_tardiness_min"],
            "energy_kWh": res["energy_kWh"],
            "CO2_kg": res["CO2_kg"],
        }
        rows.append(row)
    df = pd.DataFrame(rows)
    avg = df.drop(columns=["run"]).groupby("policy").mean(numeric_only=True).reset_index()
    return df, avg


def main():
    print("\n--- Training RL on Event-Based Digital Twin ---")
    rl = train_rl(episodes=1000, n_jobs=50)

    # save trained Q table
    with open("event_rl_qtable.pkl", "wb") as f:
        pickle.dump(rl.Q, f)
    print("Saved Q-table: event_rl_qtable.pkl")

    # evaluate baselines
    print("\n--- Evaluating Baselines + RL (avg of 5 runs) ---")
    base_fcfs = FixedRulePolicy("FCFS")
    base_spt = FixedRulePolicy("SPT")
    base_edd = FixedRulePolicy("EDD")

    rl_eval = QLearningPolicy(epsilon=0.0)  # greedy
    rl_eval.Q = rl.Q

    df_fcfs, avg_fcfs = evaluate("FCFS", base_fcfs)
    df_spt, avg_spt = evaluate("SPT", base_spt)
    df_edd, avg_edd = evaluate("EDD", base_edd)
    df_rl, avg_rl = evaluate("RL(dynamic)", rl_eval)

    avg_all = pd.concat([avg_fcfs, avg_spt, avg_edd, avg_rl], ignore_index=True)
    avg_all.to_csv("event_based_rl_vs_rules.csv", index=False)

    print("\nSaved: event_based_rl_vs_rules.csv")
    print(avg_all)

    # also save detailed runs if you want
    detailed = pd.concat([df_fcfs, df_spt, df_edd, df_rl], ignore_index=True)
    detailed.to_csv("event_based_rl_vs_rules_detailed.csv", index=False)
    print("Saved: event_based_rl_vs_rules_detailed.csv")


if __name__ == "__main__":
    main()
