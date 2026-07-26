"""
Central configuration for the EnergyPlus closed-loop agent PoC.
Edit the paths below to match your local EnergyPlus install.
"""
import os

# ---------------------------------------------------------------------------
# EnergyPlus install & model paths
# ---------------------------------------------------------------------------
# Windows example: r"C:\EnergyPlusV26-1-0"
# Mac example:     "/Applications/EnergyPlus-26-1-0"
# Linux example:   "/usr/local/EnergyPlus-26-1-0"
# (Any recent version works — the pyenergyplus runtime/data-exchange API
# used in callbacks.py has been stable across 24.x/25.x/26.x. Just make
# sure this path matches whatever version you actually installed.)
ENERGYPLUS_INSTALL_PATH = os.environ.get("ENERGYPLUS_INSTALL_PATH", "/usr/local/EnergyPlus-26-1-0")

# Where the EnergyPlus Python API package (pyenergyplus) lives.
# Usually it's inside the install dir itself.
ENERGYPLUS_API_PATH = os.path.join(ENERGYPLUS_INSTALL_PATH)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IDF_PATH = os.path.join(BASE_DIR, "models", "baseline.idf")
EPW_PATH = os.path.join(BASE_DIR, "weather", "site.epw")

GENERATED_DIR = os.path.join(BASE_DIR, "models", "generated")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "charts")

BASELINE_CSV = os.path.join(LOGS_DIR, "baseline_run.csv")
AGENT_CSV = os.path.join(LOGS_DIR, "agent_run.csv")
DECISIONS_JSONL = os.path.join(LOGS_DIR, "decisions.jsonl")
SUMMARY_JSON = os.path.join(LOGS_DIR, "summary_metrics.json")

# ---------------------------------------------------------------------------
# Control problem parameters
# ---------------------------------------------------------------------------
COMFORT_LOW_C = 22.0
COMFORT_HIGH_C = 26.0
ACTION_DELTA_C = 1.0          # step size for setpoint changes
MIN_SETPOINT_C = 23.0
MAX_SETPOINT_C = 25.5

# How many simulation callback ticks between agent decisions.
# Keeps LLM calls infrequent -> manages latency & cost.
DECISION_EVERY_N_STEPS = 3

# Rolling window (in decision steps) used to build the summarized
# context that gets sent to the LLM, instead of raw logs.
ROLLING_WINDOW = 5

# run mode: "baseline" or "agent"
RUN_MODE = os.environ.get("RUN_MODE", "agent")

# LLM controlled via agent.py — set to False to force rule-based fallback only
USE_LLM = os.environ.get("USE_LLM", "true").lower() == "true"

# Simple flat electricity tariff for the cost proxy (currency unit / kWh)
TARIFF_PER_KWH = 0.15

ACTIONS = [
    "cooling_setpoint_plus_1",
    "cooling_setpoint_minus_1",
    "hold",
]

for d in (GENERATED_DIR, LOGS_DIR, ASSETS_DIR):
    os.makedirs(d, exist_ok=True)
