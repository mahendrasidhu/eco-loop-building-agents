# Demo Recording Script (max 3 minutes)

## Shot list
1. **(0:00–0:25) Repo + architecture diagram**
   Show the folder structure and `reports/system_architecture.md` diagram.
   Narration: "We use EnergyPlus as a digital twin sandbox."

2. **(0:25–0:55) EnergyPlus running**
   Run `python -m src.agent_runner` in a terminal, show console output
   ticking through simulation steps.
   Narration: "The Python runtime callback reads live simulation state —
   zone temperature, outdoor temperature, and HVAC energy — every
   timestep."

3. **(0:55–1:35) Agent decisions**
   Show `logs/decisions.jsonl` streaming or `tail -f`, highlighting a
   couple of decisions with reasons.
   Narration: "Our agent reasons over a summarized observation window,
   not raw logs, and picks from a whitelisted action set."

4. **(1:35–2:00) Control actions affecting setpoints**
   Point to the setpoint column changing in the CSV / dashboard trace.
   Narration: "The selected action is injected back into EnergyPlus
   through the actuator handle, in real time."

5. **(2:00–2:40) Dashboard: baseline vs agent**
   Open `streamlit run src/dashboard_app.py`, walk through KPI cards and
   charts.
   Narration: "We compare the baseline against the autonomous run and
   quantify savings."

6. **(2:40–3:00) Closing**
   Land on the savings % and comfort-violation KPI cards.
   Narration: "X% energy savings, with comfort maintained — a live,
   closed-loop Physical AI system."

## Recording tips
- Use `USE_LLM=false` as a rehearsed fallback take in case the live LLM
  endpoint is flaky during recording.
- Pre-run `python -m src.orchestrator` once before recording so the
  dashboard has real data to show without a live wait.
