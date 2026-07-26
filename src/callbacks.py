"""
This file is the true closed-loop core of the PoC.

It registers a callback with the EnergyPlus runtime API. On every call
(after handles are available), it:
  1. Reads sensor variables/meters through the data exchange API.
  2. Builds an Observation.
  3. Every N steps, asks the agent (LLM or rule-based) for an action.
  4. Applies the action's resulting setpoint back through the actuator handle.
  5. Appends the full timestep to CSV, and decisions to JSONL.

NOTE: This module imports `pyenergyplus` which only exists inside an
EnergyPlus install. Add ENERGYPLUS_API_PATH to sys.path before importing
this module (see energyplus_env.py).
"""
import csv
import json
import os
import time as _time

from src import config
from src.observation import build_observation, RollingSummary
from src.actions import apply_action, ActionGuard
from src.agent import decide_action


class SimState:
    """Mutable state carried across callback invocations for one run."""

    def __init__(self, run_type: str):
        self.run_type = run_type  # "baseline" | "agent"
        self.handles_initialized = False

        # variable/meter/actuator handles
        self.h_zone_temp = None
        self.h_outdoor_temp = None
        self.h_hvac_meter = None
        self.h_cooling_setpoint_actuator = None
        self.h_cooling_setpoint_schedule = None  # read current setpoint

        self.step_count = 0
        self.total_kwh = 0.0
        self.current_env_num = None
        self.last_meter_reading = 0.0
        self.previous_action = "hold"
        self.current_setpoint = 24.0  # sensible default until first read

        self.rolling = RollingSummary(window=config.ROLLING_WINDOW)
        self.action_guard = ActionGuard()

        self._init_csv()

    def _init_csv(self):
        path = config.BASELINE_CSV if self.run_type == "baseline" else config.AGENT_CSV
        self.csv_path = path
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "timestep", "run_type", "sim_time", "zone_temp_c", "outdoor_temp_c",
                "setpoint_c", "hvac_energy_kwh_increment", "total_energy_kwh_running",
                "comfort_low", "comfort_high", "comfort_violation_flag",
                "chosen_action", "action_reason", "occupancy_proxy",
            ])

    def log_row(self, obs, action, reason):
        violation = int(obs.zone_temp_c < config.COMFORT_LOW_C or obs.zone_temp_c > config.COMFORT_HIGH_C)
        with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                self.step_count, self.run_type, obs.time, obs.zone_temp_c, obs.outdoor_temp_c,
                obs.cooling_setpoint, obs.hvac_kwh_increment, obs.total_kwh_running,
                config.COMFORT_LOW_C, config.COMFORT_HIGH_C, violation,
                action, reason, obs.occupancy_proxy,
            ])

    def log_decision(self, obs, action, reason, summary):
        with open(config.DECISIONS_JSONL, "a") as f:
            f.write(json.dumps({
                "step": self.step_count,
                "run_type": self.run_type,
                "time": obs.time,
                "observation_summary": summary,
                "zone_temp_c": obs.zone_temp_c,
                "action": action,
                "reason": reason,
            }) + "\n")


def init_handles(state: SimState, api, state_handle):
    """Look up all variable/meter/actuator handles once the API is ready."""
    ex = api.exchange
    state.h_zone_temp = ex.get_variable_handle(state_handle, "Zone Mean Air Temperature", "CORE_ZN")
    state.h_outdoor_temp = ex.get_variable_handle(state_handle, "Site Outdoor Air Drybulb Temperature", "Environment")
    state.h_hvac_meter = ex.get_meter_handle(state_handle, "Electricity:HVAC")
    state.h_cooling_setpoint_actuator = ex.get_actuator_handle(
        state_handle, "Zone Temperature Control", "Cooling Setpoint", "CORE_ZN"
    )
    state.handles_initialized = all([
        state.h_zone_temp not in (None, -1),
        state.h_outdoor_temp not in (None, -1),
        state.h_hvac_meter not in (None, -1),
        state.h_cooling_setpoint_actuator not in (None, -1),
    ])
    return state.handles_initialized


def make_timestep_callback(api, state: SimState):
    """
    Returns a closure suitable for
    api.runtime.callback_end_zone_timestep_after_zone_reporting(state_handle, fn)
    """

    def _callback(state_handle):
        ex = api.exchange

        if ex.warmup_flag(state_handle):
            return  # skip warmup period

        if not state.handles_initialized:
            if not init_handles(state, api, state_handle):
                return  # handles not ready yet
            
        current_month = ex.month(state_handle)
        current_day = ex.day_of_month(state_handle)
        if not (current_month == 7 and 1 <= current_day <= 7):
            return  # Skip anything outside our real July 1-7 run period entirely
            
        env_num = ex.current_environment_num(state_handle)
        if state.current_env_num != env_num:
            # A new environment started (e.g. we moved from a sizing design
            # day into the real weather-file run period, or vice versa).
            # Reset everything so old-environment data can never mix in.
            state.current_env_num = env_num
            state.step_count = 0
            state.total_kwh = 0.0
            state._init_csv()  # wipes and restarts the CSV cleanly

        zone_temp = ex.get_variable_value(state_handle, state.h_zone_temp)
        outdoor_temp = ex.get_variable_value(state_handle, state.h_outdoor_temp)
        meter_value = ex.get_meter_value(state_handle, state.h_hvac_meter)  # Joules, cumulative
        current_setpoint = ex.get_actuator_value(state_handle, state.h_cooling_setpoint_actuator) \
            if state.run_type == "baseline" else state.current_setpoint

        kwh_increment = meter_value / 3_600_000.0  # J -> kWh, this reading IS the increment
        state.total_kwh += kwh_increment
        kwh_running = state.total_kwh
        sim_time = f"{ex.year(state_handle)}-{ex.month(state_handle):02d}-{ex.day_of_month(state_handle):02d} " \
                   f"{ex.hour(state_handle):02d}:{ex.minutes(state_handle):02d}"

        obs = build_observation(
            sim_time=sim_time,
            zone_temp_c=zone_temp,
            outdoor_temp_c=outdoor_temp,
            hvac_kwh_increment=kwh_increment,
            total_kwh_running=kwh_running,
            cooling_setpoint=current_setpoint,
            previous_action=state.previous_action,
        )

        action, reason = "hold", "baseline run - no agent control"

        if state.run_type == "agent":
            if obs.zone_temp_c > config.COMFORT_HIGH_C:
                # Safety override: checked EVERY tick, not just on decision
                # windows. Comfort breaches never wait for the schedule.
                action, reason = "cooling_setpoint_minus_1", "Safety override: comfort ceiling breached"
                new_setpoint = apply_action(current_setpoint, action)
                ex.set_actuator_value(state_handle, state.h_cooling_setpoint_actuator, new_setpoint)
                state.current_setpoint = new_setpoint
                obs.cooling_setpoint = new_setpoint
            elif state.step_count % config.DECISION_EVERY_N_STEPS == 0:
                summary = state.rolling.summary()
                action, reason = decide_action(obs, summary)
                if not state.action_guard.check(action):
                    action, reason = "hold", "downgraded to hold by anti-oscillation guard"

                new_setpoint = apply_action(current_setpoint, action)
                ex.set_actuator_value(state_handle, state.h_cooling_setpoint_actuator, new_setpoint)
                state.current_setpoint = new_setpoint
                obs.cooling_setpoint = new_setpoint
            else:
                action, reason = "hold", "holding between decision windows"
                ex.set_actuator_value(state_handle, state.h_cooling_setpoint_actuator, state.current_setpoint)
                obs.cooling_setpoint = state.current_setpoint

        state.rolling.update(obs, action, config.COMFORT_LOW_C, config.COMFORT_HIGH_C)
        state.previous_action = action
        state.log_row(obs, action, reason)
        if state.run_type == "agent" and state.step_count % config.DECISION_EVERY_N_STEPS == 0:
            state.log_decision(obs, action, reason, state.rolling.summary())

        if state.run_type == "agent" and state.step_count % 10 == 0:
            print(f"[PROGRESS] step={state.step_count} time={obs.time} action={action}")

        state.step_count += 1

    return _callback
