"""
Main runner: baseline -> agent -> metrics -> ready-for-dashboard.
This is the single command a judge (or you, at 4:50 into the hackathon)
can run to regenerate every number in the demo.
"""
import time

from src.baseline_runner import run_baseline
from src.agent_runner import run_agent
from src.metrics import compute_metrics


def main():
    print("=" * 60)
    print("STEP 1/3: Running baseline scenario (no AI control)")
    print("=" * 60)
    t0 = time.time()
    run_baseline()
    print(f"Baseline finished in {time.time() - t0:.1f}s\n")

    print("=" * 60)
    print("STEP 2/3: Running agent-controlled scenario")
    print("=" * 60)
    t0 = time.time()
    run_agent()
    print(f"Agent run finished in {time.time() - t0:.1f}s\n")

    print("=" * 60)
    print("STEP 3/3: Computing comparison metrics")
    print("=" * 60)
    summary = compute_metrics()
    for k, v in summary.items():
        print(f"  {k}: {v}")

    print("\nDone. Launch the dashboard with:")
    print("  streamlit run src/dashboard_app.py")


if __name__ == "__main__":
    main()
