"""Allowlisted stage behavior definitions shared with the renderer through the API."""
from dataclasses import dataclass


@dataclass(frozen=True)
class StageAction:
    id: str
    asset_path: str
    capability: str = "vmd"
    lease_seconds: int = 60
    cooldown_seconds: int = 15 * 60


ACTION_BY_ACTIVITY = {
    "rest": StageAction("stretch", "motions/companion-daily/Arm_Stretching.vmd"),
    "reflect": StageAction("think", "motions/companion-daily/Thinking.vmd"),
    "practice": StageAction("look", "motions/companion-daily/Looking_Around.vmd"),
}
ACTIONS = {action.id: action for action in ACTION_BY_ACTIVITY.values()}
