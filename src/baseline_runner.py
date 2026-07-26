"""
Runs the unmodified baseline scenario: same IDF, same weather, same
duration, default thermostat schedule, zero AI intervention. This is the
control group every savings % is measured against.
"""
from src.energyplus_env import EnergyPlusEnv


def run_baseline():
    env = EnergyPlusEnv(run_type="baseline")
    result = env.run_episode()
    print(f"[baseline] exit_code={result['exit_code']} "
          f"steps={result['steps']} total_kwh={result['total_kwh']:.3f}")
    print(f"[baseline] log written to {result['csv_path']}")
    return result


if __name__ == "__main__":
    run_baseline()
