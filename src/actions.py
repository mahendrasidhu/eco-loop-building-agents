"""
Action application with safety clamping and anti-oscillation logic.
"""
from src import config


class ActionGuard:
    """Prevents the agent from flip-flopping the setpoint every decision tick."""

    def __init__(self, max_repeat_reversal: int = 1):
        self.last_direction = None  # "up" | "down" | None
        self.reversal_count = 0
        self.max_repeat_reversal = max_repeat_reversal

    def check(self, action: str) -> bool:
        """Return True if action is allowed to execute, False if it should be
        downgraded to 'hold' to prevent oscillation."""
        direction = None
        if action == "cooling_setpoint_plus_1":
            direction = "up"
        elif action == "cooling_setpoint_minus_1":
            direction = "down"
        else:
            return True  # hold is always fine

        if self.last_direction and direction != self.last_direction:
            self.reversal_count += 1
            if self.reversal_count > self.max_repeat_reversal:
                return False
        else:
            self.reversal_count = 0

        self.last_direction = direction
        return True


def apply_action(current_setpoint: float, action: str) -> float:
    """
    Compute the new cooling setpoint given an action, with hard safety clamps.
    Does NOT write to EnergyPlus itself — callbacks.py does that via the
    actuator handle. This function is pure logic so it's easily unit-testable.
    """
    new_setpoint = current_setpoint

    if action == "cooling_setpoint_plus_1":
        new_setpoint = current_setpoint + config.ACTION_DELTA_C
    elif action == "cooling_setpoint_minus_1":
        new_setpoint = current_setpoint - config.ACTION_DELTA_C
    elif action == "hold":
        new_setpoint = current_setpoint
    else:
        raise ValueError(f"Unknown action: {action}")

    # Hard safety clamp — never let the agent push setpoint outside safe bounds
    new_setpoint = max(config.MIN_SETPOINT_C, min(config.MAX_SETPOINT_C, new_setpoint))
    return new_setpoint
