"""
Agent layer: two modes.

1. LLM mode — sends a short, constrained prompt (current obs + rolling
   summary only, never raw logs) to an open-source/local LLM (or any
   OpenAI-compatible endpoint) and expects strict JSON back:
       {"action": "...", "reason": "..."}

2. Rule-based fallback — used automatically if the LLM call fails, times
   out, returns malformed JSON, or if config.USE_LLM is False. This
   guarantees the demo never collapses mid-run.
"""
import json
import os

from src import config

SYSTEM_PROMPT = """You are an energy optimization agent controlling a simulated building.
Goal: reduce energy use and cost.
Constraint: keep zone temperature between {low} C and {high} C.
Allowed actions: cooling_setpoint_plus_1, cooling_setpoint_minus_1, hold.
Rules:
- If comfort is at risk, prioritize comfort over savings.
- Avoid frequent oscillation; prefer 'hold' when uncertain.
- Return JSON only, no prose, no markdown fences: {{"action": "...", "reason": "..."}}
"""


def _build_user_prompt(obs, rolling_summary: dict) -> str:
    return (
        f"Current state:\n"
        f"- time: {obs.time}\n"
        f"- zone_temp_c: {obs.zone_temp_c}\n"
        f"- outdoor_temp_c: {obs.outdoor_temp_c}\n"
        f"- current_setpoint_c: {obs.cooling_setpoint}\n"
        f"- recent_energy_rate_kwh: {obs.hvac_kwh_increment}\n"
        f"- occupancy_proxy: {obs.occupancy_proxy}\n"
        f"- previous_action: {obs.previous_action}\n"
        f"Rolling summary (last {config.ROLLING_WINDOW} decisions): {rolling_summary}\n"
        f"Return JSON only."
    )


def _rule_based_action(obs) -> tuple:
    """Deterministic safety-first fallback. Always available, no network call."""
    if obs.zone_temp_c > config.COMFORT_HIGH_C:
        return "cooling_setpoint_minus_1", "Rule-based: zone temp above comfort band, cooling more."
    if obs.zone_temp_c < config.COMFORT_HIGH_C - 2.5:
        return "cooling_setpoint_plus_1", "Rule-based: comfortable margin available, easing cooling to save energy."
    return "hold", "Rule-based: near comfort ceiling, holding steady."


def _call_llm(obs, rolling_summary: dict):
    """
    Minimal OpenAI-compatible chat completion call. Works with local servers
    (Ollama, LM Studio, vLLM) exposing an /v1/chat/completions endpoint, or
    any hosted open-source model. Swap this out for your provider of choice.
    """
    import urllib.request

    endpoint = os.environ.get("LLM_ENDPOINT", "http://localhost:11434/v1/chat/completions")
    model = os.environ.get("LLM_MODEL", "llama3.1")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.format(
                low=config.COMFORT_LOW_C, high=config.COMFORT_HIGH_C)},
            {"role": "user", "content": _build_user_prompt(obs, rolling_summary)},
        ],
        "temperature": 0.2,
        "max_tokens": 150,
    }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        body = json.loads(resp.read().decode("utf-8"))

    content = body["choices"][0]["message"]["content"].strip()
    content = content.replace("```json", "").replace("```", "").strip()
    parsed = json.loads(content)

    action = parsed["action"]
    reason = parsed.get("reason", "LLM decision")
    if action not in config.ACTIONS:
        raise ValueError(f"LLM returned invalid action: {action}")
    return action, reason


def decide_action(obs, rolling_summary: dict) -> tuple:
    """
    Main entry point used by callbacks.py. Tries the LLM first (if enabled),
    falls back to rules on ANY failure so the closed loop never crashes.
    """
    if config.USE_LLM:
        try:
            return _call_llm(obs, rolling_summary)
        except Exception as e:
            action, reason = _rule_based_action(obs)
            return action, f"{reason} [LLM fallback triggered: {e}]"
    return _rule_based_action(obs)
