# System Architecture — Eco-Loop Building Agent

## Problem Statement
Traditional Building Management Systems (BMS) run on static, schedule-driven
thermostat rules that don't adapt to real-time conditions. This wastes
energy during low-demand periods and can under-react during peak load.

## Objective
Demonstrate a closed-loop, AI-controlled HVAC setpoint agent that reduces
energy consumption relative to a static baseline, while keeping indoor
zone temperature inside a defined comfort band (22–26°C).

## System Architecture
```
┌───────────────────┐     sensor reads      ┌──────────────────┐
│   EnergyPlus       │ ───────────────────▶ │  Callback Layer   │
│  (digital twin)     │                      │  (callbacks.py)   │
│                     │ ◀─────────────────── │                   │
└───────────────────┘   actuator writes     └─────────┬─────────┘
                                                        │ observation
                                                        ▼
                                              ┌──────────────────┐
                                              │  Agent Layer      │
                                              │  (agent.py)       │
                                              │  LLM + rule       │
                                              │  fallback         │
                                              └─────────┬─────────┘
                                                        │ action
                                                        ▼
                                              ┌──────────────────┐
                                              │  Persistence      │
                                              │  CSV + JSONL logs │
                                              └─────────┬─────────┘
                                                        ▼
                                              ┌──────────────────┐
                                              │  Streamlit        │
                                              │  Dashboard         │
                                              └──────────────────┘
```

## EnergyPlus Integration Approach
The EnergyPlus Python API exposes runtime callbacks
(`callback_end_zone_timestep_after_zone_reporting`) and a data exchange
layer (`get_variable_value`, `get_meter_value`, `set_actuator_value`) that
let Python read sensors and write actuators **while the simulation is
running**, rather than editing IDF files offline between runs. This is
the correct foundation for a genuine closed-loop control PoC.

## Tool-Calling Architecture
The LLM never has direct write access to EnergyPlus. It can only select
from a whitelist of three actions (`cooling_setpoint_plus_1`,
`cooling_setpoint_minus_1`, `hold`) exposed as tools in `tools.py`. The
callback layer is the only code path that ever calls
`set_actuator_value`, after applying a hard safety clamp
(`actions.py::apply_action`) and an anti-oscillation guard
(`ActionGuard`). This means a misbehaving or hallucinating LLM response
can, at worst, request an out-of-whitelist action — which is rejected —
never an arbitrary write to the simulation.

## Prompt Engineering Strategy
The system prompt fixes the goal, the comfort constraint, and the
allowed action set, and forces strict JSON output
(`{"action": "...", "reason": "..."}`). The user prompt carries only the
current observation plus a rolling summary — never raw simulation logs.

## Prompt Latency Management
- Decisions are only requested every `DECISION_EVERY_N_STEPS` simulation
  ticks (default 6), not on every callback.
- Between decision windows, the previous action is held.
- Only a compact rolling summary (avg temp/energy over last N steps,
  recent violation count, last 3 actions) is sent — not full history.

## Long Log Summarization Strategy
Full per-timestep data is always persisted to `logs/baseline_run.csv` and
`logs/agent_run.csv` for auditability and charting. The LLM itself only
ever sees the `RollingSummary` object, which keeps token usage and
latency bounded regardless of simulation horizon length.

## Baseline vs Agent Evaluation Methodology
Both runs use the identical IDF model, weather file, and simulation
horizon. The only variable that changes is the control policy: baseline
uses the model's default thermostat schedule; the agent run overrides
the cooling setpoint actuator every decision window. This isolates the
agent's contribution to energy savings.

Savings are computed as:

```
Savings % = (Baseline kWh − Agent kWh) / Baseline kWh × 100
```

## Known Limitations
- Single-zone, single-actuator scope (cooling setpoint only) for a 5-hour
  build; no multi-zone BMS or shading control in this PoC.
- Rule-based fallback is a simple thermostat-band heuristic, not a
  learned policy.
- Comfort model uses a fixed temperature band rather than PMV/PPD.
- No real building/hardware integration — EnergyPlus is a simulated
  digital twin only.
- Tuning the safety margin involved a real trade-off: an earlier version
  saved more energy (2.59%) but caused more comfort violations (59); the
  final version prioritizes comfort (0.19% violation rate) over maximum
  savings (1.93%), reflecting a deliberate choice rather than an
  oversight.

## Future Work
- Add PMV/PPD-based comfort modeling.
- Multi-zone coordination with shared energy budget.
- Reinforcement learning policy trained on repeated episodes.
- Real hardware-in-the-loop test via BACnet/Modbus gateway.
- Peak-demand-aware tariff optimization.
