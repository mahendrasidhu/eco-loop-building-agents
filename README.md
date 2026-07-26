# 🏢 Eco-Loop: AI-Controlled Building Energy Agent

A closed-loop Physical AI proof-of-concept: an EnergyPlus digital twin is
sensed and actuated in real time by a Python runtime callback, driven by
an LLM (or rule-based fallback) tool-calling agent, to cut HVAC energy
use while keeping indoor comfort within a defined band.

## Architecture (see `reports/system_architecture.md` for full detail)
```
EnergyPlus (digital twin) ⇄ callback layer ⇄ agent (LLM / rule-based)
                                   ↓
                         CSV + JSONL logs ⇄ metrics ⇄ Streamlit dashboard
```

## Folder Structure
```
eco-loop-building-agents/
├── models/            baseline.idf + generated run variants
├── weather/            site.epw
├── src/                 all pipeline code (env, agent, callbacks, dashboard)
├── logs/                per-run CSVs, decision trace, summary metrics
├── reports/             system_architecture.md
├── slides/               final_presentation.pptx
├── demo/                 recording script + checklist
└── assets/charts/        exported chart images
```

## Setup
1. Install EnergyPlus (any recent release — 24.x, 25.x, or 26.x all work;
   the runtime/data-exchange API this project uses has been stable across
   versions) from energyplus.net or your package manager.
2. Set the install path so Python can find `pyenergyplus`:
   ```bash
   export ENERGYPLUS_INSTALL_PATH="/usr/local/EnergyPlus-26-1-0"
   ```
   > If you're on a version other than what's shown, just match the folder
   > name EnergyPlus actually created on install.
3. Create a virtualenv and install Python deps:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. Copy a small sample model + matching weather file from your
   EnergyPlus install's `ExampleFiles/` directory into `models/baseline.idf`
   and `weather/site.epw` (see Step 1 in the execution plan below).

## Run the Baseline
```bash
python -m src.baseline_runner
```

## Run the Agent
```bash
export USE_LLM=true
export LLM_ENDPOINT="http://localhost:11434/v1/chat/completions"  # e.g. Ollama
export LLM_MODEL="llama3.1"
python -m src.agent_runner
```
Set `USE_LLM=false` to force the rule-based controller only (useful for a
guaranteed-stable demo fallback).

## Run Everything + Compute Metrics
```bash
python -m src.orchestrator
```

## Launch the Dashboard
```bash
streamlit run src/dashboard_app.py
```

## Sample Results
*(populated automatically in `logs/summary_metrics.json` after a run —
example shape below)*
```json
{
  "baseline_total_kwh": 1074.017,
  "agent_total_kwh": 1053.272,
  "savings_pct": 1.93,
  "baseline_comfort_violations": 0,
  "agent_comfort_violations": 4,
  "cost_savings": 3.11
}
```

## Demo Video
Placeholder: `<add your recorded demo link here>` — see `demo/recording_script.md`.

## Team & Hackathon Info
- Project: Eco-Loop Building Agent
- Track: Physical AI / Smart Building Automation
- Team: `Mahendra Sidhu Chagantipati
