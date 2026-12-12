"""Expiring observations of which allowlisted actions a renderer can execute."""
from .stage_actions import ACTIONS

WORLD_LEASE_SECONDS = 25


def observed_actions(paths: list[str]) -> list[str]:
    normalized = {path.replace("\\", "/") for path in paths}
    return sorted(action.id for action in ACTIONS.values() if action.asset_path in normalized)


def project_world(state: dict, now: int) -> dict:
    known = [
        item for item in state.get("stage_context", {}).values()
        if "actions" in item and item["at"] + WORLD_LEASE_SECONDS > now
    ] if state.get("stage_allowed") else []
    if not known:
        return {"status": "unknown", "available_actions": []}
    action_sets = [set(item["actions"]) for item in known]
    return {
        "status": "conflict" if any(actions != action_sets[0] for actions in action_sets) else "observed",
        "source": "renderer",
        "observed_at": max(item["at"] for item in known),
        "expires_at": min(item["at"] for item in known) + WORLD_LEASE_SECONDS,
        "available_actions": sorted(set.intersection(*action_sets)),
    }


def permits(world: dict, action_id: str) -> bool:
    return world["status"] == "unknown" or action_id in world["available_actions"]
