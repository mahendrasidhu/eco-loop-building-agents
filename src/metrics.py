"""
Computes baseline-vs-agent comparison metrics from the two run CSVs.
Writes logs/summary_metrics.json which powers the dashboard, report, and
slide deck so every artifact is derived from the exact same numbers.
"""
import json
import pandas as pd

from src import config


def _load(path: str) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8")

def compute_metrics() -> dict:
    baseline = _load(config.BASELINE_CSV)
    agent = _load(config.AGENT_CSV)

    baseline_kwh = baseline["hvac_energy_kwh_increment"].sum()
    agent_kwh = agent["hvac_energy_kwh_increment"].sum()

    savings_pct = 0.0
    if baseline_kwh > 0:
        savings_pct = (baseline_kwh - agent_kwh) / baseline_kwh * 100.0

    baseline_violations = int(baseline["comfort_violation_flag"].sum())
    agent_violations = int(agent["comfort_violation_flag"].sum())

    baseline_violation_pct = baseline_violations / max(len(baseline), 1) * 100.0
    agent_violation_pct = agent_violations / max(len(agent), 1) * 100.0

    baseline_cost = baseline_kwh * config.TARIFF_PER_KWH
    agent_cost = agent_kwh * config.TARIFF_PER_KWH

    peak_baseline = baseline["hvac_energy_kwh_increment"].max()
    peak_agent = agent["hvac_energy_kwh_increment"].max()

    summary = {
        "baseline_total_kwh": round(float(baseline_kwh), 3),
        "agent_total_kwh": round(float(agent_kwh), 3),
        "savings_pct": round(float(savings_pct), 2),
        "baseline_comfort_violations": baseline_violations,
        "agent_comfort_violations": agent_violations,
        "baseline_violation_pct": round(baseline_violation_pct, 2),
        "agent_violation_pct": round(agent_violation_pct, 2),
        "baseline_cost": round(float(baseline_cost), 2),
        "agent_cost": round(float(agent_cost), 2),
        "cost_savings": round(float(baseline_cost - agent_cost), 2),
        "baseline_avg_temp": round(float(baseline["zone_temp_c"].mean()), 2),
        "agent_avg_temp": round(float(agent["zone_temp_c"].mean()), 2),
        "peak_demand_baseline_kwh": round(float(peak_baseline), 4),
        "peak_demand_agent_kwh": round(float(peak_agent), 4),
    }

    with open(config.SUMMARY_JSON, "w") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    print(json.dumps(compute_metrics(), indent=2))
