"""
Safe, whitelisted "tools" the LLM agent is allowed to call. These wrap the
current Observation + RollingSummary rather than touching EnergyPlus
directly — actual actuation still happens in callbacks.py after the agent
returns its chosen action. This indirection is what keeps the agent safe:
it can only ever pick from config.ACTIONS.
"""
from src import config

TOOL_SCHEMA = [
    {
        "name": "get_current_state",
        "description": "Return the current zone temp, outdoor temp, setpoint, and energy rate.",
    },
    {
        "name": "get_zone_temperature",
        "description": "Return only the current zone air temperature in Celsius.",
    },
    {
        "name": "get_outdoor_temperature",
        "description": "Return only the current outdoor dry-bulb temperature in Celsius.",
    },
    {
        "name": "get_current_energy_use",
        "description": "Return the most recent HVAC energy increment (kWh).",
    },
    {
        "name": "get_current_setpoint",
        "description": "Return the current cooling setpoint in Celsius.",
    },
    {
        "name": "set_cooling_setpoint",
        "description": "Request a setpoint change. value must be one of: "
        + ", ".join(config.ACTIONS),
    },
    {
        "name": "hold_setpoint",
        "description": "Take no action this decision window.",
    },
    {
        "name": "get_recent_summary",
        "description": "Return the rolling summary: avg temp/energy over last N steps, "
        "recent comfort violations, and last 3 actions.",
    },
]


def get_current_state(obs) -> dict:
    return {
        "zone_temp_c": obs.zone_temp_c,
        "outdoor_temp_c": obs.outdoor_temp_c,
        "cooling_setpoint": obs.cooling_setpoint,
        "hvac_energy_kwh_increment": obs.hvac_kwh_increment,
    }


def get_zone_temperature(obs) -> float:
    return obs.zone_temp_c


def get_outdoor_temperature(obs) -> float:
    return obs.outdoor_temp_c


def get_current_energy_use(obs) -> float:
    return obs.hvac_kwh_increment


def get_current_setpoint(obs) -> float:
    return obs.cooling_setpoint


def set_cooling_setpoint(action: str) -> str:
    if action not in config.ACTIONS:
        raise ValueError(f"Action '{action}' is not in the whitelist: {config.ACTIONS}")
    return action


def hold_setpoint() -> str:
    return "hold"


def get_recent_summary(rolling_summary: dict) -> dict:
    return rolling_summary
