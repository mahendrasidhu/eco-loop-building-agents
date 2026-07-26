"""
Gym-like wrapper around EnergyPlus. EnergyPlus isn't literally stepped like a
Gym env (it runs its own loop and calls back into Python), so this class
exposes reset()/run_episode() as the practical equivalent of reset()/step()
for a whole-horizon closed-loop run.
"""
import sys
import os

from pandas import api

from src import config


class EnergyPlusEnv:
    def __init__(self, run_type: str):
        self.run_type = run_type  # "baseline" | "agent"
        self._api = None
        self._state_handle = None

    def _ensure_api_on_path(self):
        if config.ENERGYPLUS_API_PATH not in sys.path:
            sys.path.insert(0, config.ENERGYPLUS_API_PATH)

    def reset(self):
        """Create a fresh EnergyPlus API + state handle for a new run."""
        self._ensure_api_on_path()
        from pyenergyplus.api import EnergyPlusAPI  # noqa: import deferred until path is set

        self._api = EnergyPlusAPI()
        self._state_handle = self._api.state_manager.new_state()
        return self._api, self._state_handle

    def run_episode(self, idf_path: str = None, epw_path: str = None):
        """
        Runs EnergyPlus end-to-end for one episode (baseline or agent),
        wiring the timestep callback that does the actual sensing + control.
        """
        from src.callbacks import SimState, make_timestep_callback

        idf_path = idf_path or config.IDF_PATH
        epw_path = epw_path or config.EPW_PATH

        api, state_handle = self.reset()
        sim_state = SimState(run_type=self.run_type)
        callback = make_timestep_callback(api, sim_state)
        
        api.runtime.callback_end_system_timestep_after_hvac_reporting(state_handle, callback)

        argv = ["-w", epw_path, "-d", config.GENERATED_DIR, idf_path]
        exit_code = api.runtime.run_energyplus(state_handle, argv)

        api.state_manager.delete_state(state_handle)
        return {
            "exit_code": exit_code,
            "csv_path": sim_state.csv_path,
            "total_kwh": sim_state.total_kwh,
            "steps": sim_state.step_count,
        }
