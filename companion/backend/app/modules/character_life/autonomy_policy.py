"""Per-character controls with backwards-compatible defaults."""

DEFAULT_POLICY = {"daily_model_limit": 4, "quiet_start": 22, "quiet_end": 8}


def get_policy(state: dict) -> dict:
    return {**DEFAULT_POLICY, **state.get("policy", {})}
