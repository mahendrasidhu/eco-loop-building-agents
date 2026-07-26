"""
Turns raw EnergyPlus callback state into a clean, agent-friendly observation.
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Observation:
    time: str
    zone_temp_c: float
    outdoor_temp_c: float
    hvac_kwh_increment: float
    total_kwh_running: float
    cooling_setpoint: float
    occupancy_proxy: float
    previous_action: str = "hold"


def build_observation(
    sim_time: str,
    zone_temp_c: float,
    outdoor_temp_c: float,
    hvac_kwh_increment: float,
    total_kwh_running: float,
    cooling_setpoint: float,
    occupancy_proxy: float = 1.0,
    previous_action: str = "hold",
) -> Observation:
    """Build a clean, typed observation dict-like object from raw handle reads."""
    return Observation(
        time=sim_time,
        zone_temp_c=round(float(zone_temp_c), 3),
        outdoor_temp_c=round(float(outdoor_temp_c), 3),
        hvac_kwh_increment=round(float(hvac_kwh_increment), 6),
        total_kwh_running=round(float(total_kwh_running), 6),
        cooling_setpoint=round(float(cooling_setpoint), 2),
        occupancy_proxy=occupancy_proxy,
        previous_action=previous_action,
    )


class RollingSummary:
    """
    Keeps a small rolling window of recent observations + actions so the
    LLM never has to see raw per-timestep logs (latency & token control).
    """

    def __init__(self, window: int = 5):
        self.window = window
        self._temps = []
        self._energies = []
        self._violations = 0
        self._recent_actions = []

    def update(self, obs: Observation, action: str, comfort_low: float, comfort_high: float):
        self._temps.append(obs.zone_temp_c)
        self._energies.append(obs.hvac_kwh_increment)
        self._recent_actions.append(action)

        if obs.zone_temp_c < comfort_low or obs.zone_temp_c > comfort_high:
            self._violations += 1

        self._temps = self._temps[-self.window:]
        self._energies = self._energies[-self.window:]
        self._recent_actions = self._recent_actions[-self.window:]

    def summary(self) -> dict:
        n = max(len(self._temps), 1)
        return {
            "avg_temp_last_n": round(sum(self._temps) / n, 2) if self._temps else None,
            "avg_energy_last_n": round(sum(self._energies) / n, 4) if self._energies else None,
            "recent_violations": self._violations,
            "last_actions": self._recent_actions[-3:],
        }
