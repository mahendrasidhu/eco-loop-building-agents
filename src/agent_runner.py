"""
Runs the agent-controlled scenario: same IDF/weather/horizon as baseline,
but the timestep callback applies actions chosen by the LLM (or rule-based
fallback) instead of the default thermostat schedule.
"""
from src.energyplus_env import EnergyPlusEnv


def run_agent():
    env = EnergyPlusEnv(run_type="agent")
    result = env.run_episode()
    print(f"[agent] exit_code={result['exit_code']} "
          f"steps={result['steps']} total_kwh={result['total_kwh']:.3f}")
    print(f"[agent] log written to {result['csv_path']}")
    return result


if __name__ == "__main__":
    run_agent()
