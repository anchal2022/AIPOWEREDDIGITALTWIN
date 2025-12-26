# metrics.py
"""
Yaha tumhare saare SME indices ke helper functions rahenge.
Sab functions simple 0–100 score (ya normal value) return karte hain.
"""

import math


# ----------------- Small helpers ----------------- #

def _safe_div(a, b, default=0.0):
    try:
        if b == 0:
            return default
        return a / b
    except Exception:
        return default


def _clamp_0_100(x: float) -> float:
    """Score ko 0–100 ke beech me lock karne ke liye."""
    return max(0.0, min(100.0, float(x)))


# ------------- 1. Basic / Foundation ------------- #

def compute_throughput_per_hour(good_units: float, hours: float) -> float:
    return _safe_div(good_units, hours)


def compute_avg_cycle_time(total_time: float, parts: float) -> float:
    return _safe_div(total_time, parts)


def compute_wip(avg_in_system: float) -> float:
    return float(avg_in_system)


def compute_machine_utilization(busy_time: float, total_time: float) -> float:
    # raw ratio
    ratio = _safe_div(busy_time, total_time)   # ho sakta hai negative / >1
    # 0–1 range me clamp
    ratio = max(0.0, min(1.0, ratio))
    return ratio



def compute_defect_rate(defective_units: float, total_units: float) -> float:
    return 100.0 * _safe_div(defective_units, total_units)  # %


# -------- 2. Layout & Flow related indices -------- #

def compute_LES(throughput: float,
                cycle_time: float,
                wip: float,
                travel_factor: float,
                baseline: dict) -> float:
    """
    Layout Efficiency Score (0–100).
    baseline = {
        "throughput": ... (good),
        "cycle_time": ... (good low),
        "wip": ...,
        "travel": ...
    }
    """

    th_ratio = _safe_div(throughput, baseline.get("throughput", 1.0))      # higher better
    ct_ratio = _safe_div(baseline.get("cycle_time", 1.0), cycle_time)      # lower better
    wip_ratio = _safe_div(baseline.get("wip", 1.0), wip)                    # lower better
    tr_ratio = _safe_div(baseline.get("travel", 1.0), travel_factor)       # lower better

    # cap ratios to avoid crazy values
    th_ratio = min(th_ratio, 2.0)
    ct_ratio = min(ct_ratio, 2.0)
    wip_ratio = min(wip_ratio, 2.0)
    tr_ratio = min(tr_ratio, 2.0)

    score = 25 * (th_ratio + ct_ratio + wip_ratio + tr_ratio)
    return _clamp_0_100(score)


def compute_BSI(utilization: float,
                avg_queue: float,
                avg_wait_time: float,
                max_queue_ref: float,
                max_wait_ref: float) -> float:
    """
    Bottleneck Severity Index (0–100).
    utilization: 0–1
    queue aur wait ko reference max se normalize karenge.
    """

    util_score = utilization  # 0–1
    q_score = _safe_div(avg_queue, max_queue_ref or 1.0)  # 0–1 approx
    w_score = _safe_div(avg_wait_time, max_wait_ref or 1.0)

    # 0–1 scale, higher = more severe
    combined = 0.4 * util_score + 0.3 * q_score + 0.3 * w_score
    return _clamp_0_100(combined * 100.0)


def compute_FCI(avg_queue: float,
                blocking_events: float,
                starving_events: float,
                max_queue_ref: float,
                max_events_ref: float) -> float:
    """
    Flow Congestion Index (0–100).
    Traffic jam feeling for material flow.
    """
    q_norm = _safe_div(avg_queue, max_queue_ref or 1.0)
    b_norm = _safe_div(blocking_events, max_events_ref or 1.0)
    s_norm = _safe_div(starving_events, max_events_ref or 1.0)

    combined = (0.5 * q_norm + 0.3 * b_norm + 0.2 * s_norm)
    return _clamp_0_100(combined * 100.0)


def compute_RFI(reroute_count: float,
                total_parts: float) -> float:
    """
    Re-routing Frequency Index (% parts rerouted).
    """
    return _clamp_0_100(100.0 * _safe_div(reroute_count, total_parts))


# ----- 3. SME Flexibility / Skill / Robustness ----- #

def compute_SFI(changeover_time: float,
                throughput_drop_pct: float,
                orders_with_mix_change_pct: float,
                max_changeover_ref: float) -> float:
    """
    SME Flexibility Index (0–100). Higher = more flexible.
    """
    # lower changeover + lower throughput drop, higher mix_change -> good
    ch_norm = 1.0 - _safe_div(changeover_time, max_changeover_ref or 1.0)
    drop_norm = 1.0 - throughput_drop_pct / 100.0
    mix_norm = orders_with_mix_change_pct / 100.0

    combined = 0.4 * ch_norm + 0.3 * drop_norm + 0.3 * mix_norm
    return _clamp_0_100(combined * 100.0)


def compute_OSII(baseline_cycle: float,
                 operator_cycle: float,
                 baseline_defect_pct: float,
                 operator_defect_pct: float) -> float:
    """
    Operator Skill Impact Index (0–100).
    Higher = operator better than baseline.
    """
    cycle_gain = _safe_div(baseline_cycle, operator_cycle)   # >1 means faster
    defect_gain = _safe_div(baseline_defect_pct or 1.0,
                            operator_defect_pct or 1.0)

    cycle_gain = min(cycle_gain, 2.0)
    defect_gain = min(defect_gain, 2.0)

    combined = 0.5 * cycle_gain + 0.5 * defect_gain
    return _clamp_0_100((combined / 2.0) * 100.0)


def compute_LDRS(score_full_data: float,
                 score_small_data: float) -> float:
    """
    Low Data Robustness Score (0–100).
    score_* = model R² ya accuracy (0–1).
    """
    # ideally small-data performance close to full-data
    ratio = _safe_div(score_small_data, score_full_data or 1.0)
    ratio = min(ratio, 1.0)
    return _clamp_0_100(ratio * 100.0)


# -------- 4. Reliability & Maintenance indices -------- #

def compute_MDFI(micro_stop_count: float,
                 micro_stop_minutes: float,
                 shift_minutes: float) -> float:
    """
    Micro-Downtime Fragmentation Index (0–100).
    Higher = downtime zyada chhote-chhote tukdo me broken hai.
    """
    stop_freq = _safe_div(micro_stop_count, shift_minutes or 1.0)   # per minute
    avg_stop = _safe_div(micro_stop_minutes, micro_stop_count or 1.0)

    # high freq + low avg_duration -> fragmented
    freq_norm = min(stop_freq * 60.0, 1.0)  # scale to ~0–1
    dur_norm = 1.0 - min(avg_stop / 10.0, 1.0)  # short stops better for fragmentation

    combined = 0.6 * freq_norm + 0.4 * dur_norm
    return _clamp_0_100(combined * 100.0)


def compute_PMBS(baseline_th: float,
                 optimized_th: float,
                 baseline_downtime: float,
                 optimized_downtime: float,
                 baseline_defect_pct: float,
                 optimized_defect_pct: float) -> float:
    """
    Predictive Maintenance Benefit Score (0–100).
    Combines improvement in throughput, downtime, defect.
    """
    th_gain = _safe_div(optimized_th, baseline_th or 1.0)      # >1 better
    dt_reduction = _safe_div(baseline_downtime - optimized_downtime,
                             baseline_downtime or 1.0)
    defect_reduction = _safe_div(baseline_defect_pct - optimized_defect_pct,
                                 baseline_defect_pct or 1.0)

    th_gain = min(th_gain, 1.5)  # cap
    dt_reduction = max(0.0, min(dt_reduction, 1.0))
    defect_reduction = max(0.0, min(defect_reduction, 1.0))

    combined = 0.4 * ((th_gain - 1.0) / 0.5) + 0.3 * dt_reduction + 0.3 * defect_reduction
    return _clamp_0_100(combined * 100.0)


# ------------- 5. Sustainability indices ------------- #

def compute_EPGU(energy_kwh: float,
                 good_units: float) -> float:
    """
    Energy per Good Unit (kWh per OK piece).
    Lower is better.
    """
    return _safe_div(energy_kwh, good_units or 1.0)


def compute_CWPI(epgu: float,
                 scrap_rate_pct: float,
                 rework_rate_pct: float,
                 ref_epgu: float) -> float:
    """
    Carbon–Waste Performance Index (0–100).
    Higher = more green.
    """
    ep_norm = 1.0 - _safe_div(epgu, ref_epgu or 1.0)          # lower epgu better
    scrap_norm = 1.0 - scrap_rate_pct / 100.0
    rework_norm = 1.0 - rework_rate_pct / 100.0

    combined = (ep_norm + scrap_norm + rework_norm) / 3.0
    return _clamp_0_100(combined * 100.0)
