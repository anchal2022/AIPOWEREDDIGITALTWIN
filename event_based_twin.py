import simpy
import random
import pandas as pd
from pathlib import Path


# -----------------------------
# JOB + STAGE CLASSES
# -----------------------------
class Job:
    def __init__(self, jid, route, stage_pt_map, due_date):
        self.jid = jid
        self.route = route
        self.stage_pt_map = stage_pt_map
        self.stage_idx = 0
        self.due_date = due_date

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
    def __init__(self, env, name, capacity, mean_pt_min, power_kW, co2_factor, dispatcher_rule_fn, global_tracker):
        self.env = env
        self.name = name
        self.capacity = int(capacity)
        self.mean_pt_min = float(mean_pt_min)

        self.power_kW = float(power_kW)
        self.co2_factor = float(co2_factor)

        self.dispatcher_rule_fn = dispatcher_rule_fn
        self.global_tracker = global_tracker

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

            rule = self.dispatcher_rule_fn()
            job = self.select_job(rule)
            if job is None:
                yield self.env.timeout(1)
                continue

            # processing time with small randomness
            base_pt = job.next_pt_min()
            pt = max(0.5, random.uniform(0.9 * base_pt, 1.1 * base_pt))  # minutes

            if job.start_time is None:
                job.start_time = self.env.now

            stage_before = self.name
            stage_idx_before = job.stage_idx
            t_start = float(self.env.now)

            # process
            yield self.env.timeout(pt)

            t_end = float(self.env.now)

            # energy + CO2
            kwh = self.power_kW * (pt / 60.0)
            co2 = kwh * self.co2_factor

            self.global_tracker["energy_kWh"] += kwh
            self.global_tracker["CO2_kg"] += co2

            # ✅ JOB-WISE TRACE LOG (IMPORTANT)
            if "dispatch_log" in self.global_tracker:
                self.global_tracker["dispatch_log"].append({
                    "time_start": t_start,
                    "time_end": t_end,
                    "stage": stage_before,
                    "machine": int(machine_index),
                    "rule": str(rule),
                    "job_id": int(job.jid),
                    "stage_index": int(stage_idx_before),
                    "due_date": float(job.due_date),
                    "pt_min": float(pt),
                    "op_energy_kWh": float(kwh),
                    "op_CO2_kg": float(co2),
                })

            # move next / finish
            job.advance()
            if job.is_done():
                job.finish_time = self.env.now
                self.global_tracker["done_jobs"].append(job)
                self.global_tracker["done_count"] += 1

                if self.global_tracker["done_count"] >= self.global_tracker["target_jobs"]:
                    if not self.global_tracker["all_done_event"].triggered:
                        self.global_tracker["all_done_event"].succeed()
            else:
                next_stage_name = job.current_stage()
                self.global_tracker["stages"][next_stage_name].put(job)


# -----------------------------
# MAIN SIMULATION FUNCTION
# -----------------------------
def run_event_based_twin(dispatch_rule="FCFS", n_jobs=50, save_trace=True):
    dispatch_rule = dispatch_rule.upper().strip()

    wf = pd.read_csv("Datasets/productionworkflowdataset.csv").copy()
    md = pd.read_csv("Datasets/MachinePerformance_with_EnergyCO2.csv").copy()

    wf = wf.sort_values("stage_order")
    route = wf["stage_name"].astype(str).tolist()

    stage_pt_map = dict(zip(wf["stage_name"].astype(str), wf["mean_process_time"]))
    stage_capacity = dict(zip(wf["stage_name"].astype(str), wf["machine_count"]))

    if "rated_power_kW" not in md.columns and "power_kw" in md.columns:
        md["rated_power_kW"] = md["power_kw"]
    stage_power = md.groupby("stage_name")["rated_power_kW"].mean().to_dict()

    if "grid_CO2_factor_kg_per_kWh" in md.columns:
        co2_factor = float(md["grid_CO2_factor_kg_per_kWh"].mean())
    else:
        co2_factor = 0.82

    env = simpy.Environment()

    tracker = {
        "energy_kWh": 0.0,
        "CO2_kg": 0.0,
        "done_jobs": [],
        "done_count": 0,
        "target_jobs": int(n_jobs),
        "all_done_event": env.event(),
        "stages": {},
        "dispatch_log": []  # ✅ here
    }

    def rule_fn():
        return dispatch_rule

    for st in route:
        power_kW = float(stage_power.get(st, 5.0))
        cap = int(stage_capacity.get(st, 1))
        mean_pt = float(stage_pt_map.get(st, 1.0))

        tracker["stages"][st] = Stage(
            env=env,
            name=st,
            capacity=cap,
            mean_pt_min=mean_pt,
            power_kW=power_kW,
            co2_factor=co2_factor,
            dispatcher_rule_fn=rule_fn,
            global_tracker=tracker
        )

    total_mean_pt = sum(float(stage_pt_map[s]) for s in route)

    for j in range(n_jobs):
        due = total_mean_pt * random.uniform(1.2, 1.8)
        job = Job(jid=j + 1, route=route, stage_pt_map=stage_pt_map, due_date=due)
        tracker["stages"][route[0]].put(job)

    env.run(until=tracker["all_done_event"])

    makespan = max(j.finish_time for j in tracker["done_jobs"])
    avg_flow_time = sum((j.finish_time - j.start_time) for j in tracker["done_jobs"]) / n_jobs
    total_tardiness = sum(max(0, j.finish_time - j.due_date) for j in tracker["done_jobs"])

    # ✅ SAVE TRACE CSV
    if save_trace:
        out = Path(f"dispatch_trace_{dispatch_rule}.csv")
        pd.DataFrame(tracker["dispatch_log"]).to_csv(out, index=False)
        print(f"Saved: {out}")

    return {
        "dispatch_rule": dispatch_rule,
        "jobs": n_jobs,
        "makespan_min": float(makespan),
        "avg_flow_time_min": float(avg_flow_time),
        "total_tardiness_min": float(total_tardiness),
        "energy_kWh": float(tracker["energy_kWh"]),
        "CO2_kg": float(tracker["CO2_kg"]),
    }


if __name__ == "__main__":
    rows = []
    for rule in ["FCFS", "SPT", "EDD"]:
        res = run_event_based_twin(dispatch_rule=rule, n_jobs=50, save_trace=True)
        rows.append(res)

    df = pd.DataFrame(rows)
    df.to_csv("event_based_results.csv", index=False)
    print("\nSaved: event_based_results.csv")
    print(df)
