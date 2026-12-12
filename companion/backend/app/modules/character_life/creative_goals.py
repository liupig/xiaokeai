"""Creative plans whose milestones are tied to committed document actions."""
from datetime import date, timedelta
from hashlib import sha256
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from .autonomy_plan import calendar_at


class Milestone(BaseModel):
    title: str = Field(min_length=1, max_length=100, pattern=r"\S")
    evidence_type: Literal["draft", "revision", "publication", "stage_playback"]


class GoalPlan(BaseModel):
    title: str = Field(min_length=1, max_length=100, pattern=r"\S")
    motivation: str = Field(min_length=1, max_length=240, pattern=r"\S")
    target_days: int = Field(strict=True, ge=1, le=90)
    milestones: list[Milestone] = Field(min_length=1, max_length=8)


def plan_goal(workspace: dict, plan: GoalPlan, reason: str, now: int, revise: bool) -> bool:
    current = workspace.get("goal")
    active = current and current["status"] == "active"
    if bool(active) != revise:
        return False
    proposed = [item.model_dump() for item in plan.milestones]
    target_date = (date.fromisoformat(calendar_at(now)[0]) + timedelta(days=plan.target_days)).isoformat()
    if active:
        done = [item for item in current["milestones"] if "evidence" in item]
        if len(done) + len(proposed) > 8:
            return False
        history = current.get("adjustments", [])
        current["adjustments"] = [{
            "at": now, "reason": reason, "previous_target": current["target_date"],
            "previous_remaining": [item["title"] for item in current["milestones"] if "evidence" not in item],
        }, *history[:7]]
        current.update(milestones=[*done, *proposed], target_date=target_date)
    else:
        if current:
            previous = workspace.get("past_goals", [])
            workspace["past_goals"] = [current, *previous[:3]]
        workspace["goal"] = {
            "id": uuid4().hex, "title": plan.title.strip(), "motivation": plan.motivation.strip(),
            "started_at": now, "target_date": target_date, "status": "active",
            "milestones": proposed, "adjustments": [],
        }
    return True


def record_evidence(workspace: dict, kind: str, document: dict, now: int) -> dict:
    evidence = {
        "kind": kind, "at": now, "document_id": document["id"],
        "title": document["title"], "revision": document["revision"],
        "digest": sha256(document["content"].encode("utf-8")).hexdigest(),
        "excerpt": document["content"][:280],
    }
    advance_milestone(workspace, evidence)
    return evidence


def advance_milestone(workspace: dict, evidence: dict) -> None:
    goal = workspace.get("goal")
    if not goal or goal["status"] != "active":
        return
    milestones = goal["milestones"]
    pending = next((item for item in milestones if "evidence" not in item), None)
    if pending and pending["evidence_type"] == evidence["kind"]:
        pending["evidence"] = evidence
        if all("evidence" in item for item in milestones):
            goal.update(status="completed", completed_at=evidence["at"])
