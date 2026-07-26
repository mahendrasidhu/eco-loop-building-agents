"""
Streamlit dashboard: KPI cards, comfort/energy charts, and the decision
trace. Run with:  streamlit run src/dashboard_app.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import pandas as pd
import streamlit as st

from src import config

st.set_page_config(page_title="Eco-Loop Building Agent", layout="wide")

st.title("🏢 Eco-Loop: AI-Controlled Building Energy Agent")
st.caption("EnergyPlus digital twin + LLM tool-calling agent — baseline vs autonomous control")


@st.cache_data
def load_data():
    baseline = pd.read_csv(config.BASELINE_CSV)
    agent = pd.read_csv(config.AGENT_CSV)
    with open(config.SUMMARY_JSON) as f:
        summary = json.load(f)
    decisions = []
    try:
        with open(config.DECISIONS_JSONL) as f:
            for line in f:
                decisions.append(json.loads(line))
    except FileNotFoundError:
        pass
    return baseline, agent, summary, decisions


try:
    baseline_df, agent_df, summary, decisions = load_data()
except FileNotFoundError:
    st.warning("No run data found yet. Run `python -m src.orchestrator` first.")
    st.stop()

# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Baseline kWh", summary["baseline_total_kwh"])
c2.metric("Agent kWh", summary["agent_total_kwh"])
c3.metric("Savings %", f"{summary['savings_pct']}%",
          delta=f"{summary['savings_pct']}%")
c4.metric("Baseline violations", summary["baseline_comfort_violations"])
c5.metric("Agent violations", summary["agent_comfort_violations"])
c6.metric("Cost savings", f"${summary['cost_savings']}")

st.divider()

# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("Zone temperature vs comfort band")
    temp_df = pd.DataFrame({
        "baseline_temp": baseline_df["zone_temp_c"],
        "agent_temp": agent_df["zone_temp_c"],
        "comfort_low": config.COMFORT_LOW_C,
        "comfort_high": config.COMFORT_HIGH_C,
    })
    st.line_chart(temp_df)

with col2:
    st.subheader("Energy use over time")
    energy_df = pd.DataFrame({
        "baseline_kwh": baseline_df["hvac_energy_kwh_increment"].cumsum(),
        "agent_kwh": agent_df["hvac_energy_kwh_increment"].cumsum(),
    })
    st.line_chart(energy_df)

col3, col4 = st.columns(2)

with col3:
    st.subheader("Total energy: baseline vs agent")
    st.bar_chart(pd.DataFrame({
        "kWh": [summary["baseline_total_kwh"], summary["agent_total_kwh"]]
    }, index=["Baseline", "Agent"]))

with col4:
    st.subheader("Comfort violations: baseline vs agent")
    st.bar_chart(pd.DataFrame({
        "violations": [summary["baseline_comfort_violations"], summary["agent_comfort_violations"]]
    }, index=["Baseline", "Agent"]))

st.divider()

# ---------------------------------------------------------------------------
# Decision trace
# ---------------------------------------------------------------------------
st.subheader("🧠 Recent agent decisions")
if decisions:
    trace_df = pd.DataFrame(decisions).tail(25)
    st.dataframe(trace_df[["step", "time", "zone_temp_c", "action", "reason"]], use_container_width=True)
else:
    st.info("No decisions logged yet.")

st.divider()

# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
st.subheader("📥 Export logs")
ec1, ec2 = st.columns(2)
ec1.download_button("Download baseline_run.csv", baseline_df.to_csv(index=False), "baseline_run.csv")
ec2.download_button("Download agent_run.csv", agent_df.to_csv(index=False), "agent_run.csv")
