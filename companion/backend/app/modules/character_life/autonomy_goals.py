"""Long-term goals advanced only by recorded autonomous activity."""
from datetime import date, timedelta

from .autonomy_plan import DAILY_TARGET

_QUALIFYING_DAYS = 20
_MINIMUM_DAYS = 30


def begin_or_resume(previous: dict | None, day: str) -> dict:
    if previous is None:
        return {
            "kind": "practice_routine",
            "motivation": "build_consistency",
            "started_on": day,
            "earliest_completion": (
                date.fromisoformat(day) + timedelta(days=_MINIMUM_DAYS - 1)
            ).isoformat(),
            "target_days": _QUALIFYING_DAYS,
            "daily_target": DAILY_TARGET,
            "status": "active",
            "day": day,
            "practice_today": 0,
            "practice_event_ids": [],
            "evidence": [],
            "milestones": [],
            "adjustments": [],
        }
    goal = dict(previous)
    if goal["status"] != "active" or day <= goal["day"]:
        return goal
    gap = (date.fromisoformat(day) - date.fromisoformat(goal["day"])).days - 1
    if gap:
        goal["adjustments"] = [{
            "day": day, "reason": "resume_after_gap", "skipped_days": gap,
        }, *goal["adjustments"][:9]]
    goal.update(day=day, practice_today=0, practice_event_ids=[])
    return goal


def needs_practice(goal: dict, day: str) -> bool:
    return (goal["status"] == "active" and goal["day"] == day
            and goal["practice_today"] < goal["daily_target"]
            and len(goal["evidence"]) < goal["target_days"])


def apply_activity(goal: dict, day: str, event: dict) -> None:
    if goal["status"] != "active" or goal["day"] != day:
        return
    if needs_practice(goal, day) and event["activity"] == "practice" and event["source"] == "simulation":
        ids = goal["practice_event_ids"]
        if event["id"] in ids:
            return
        goal["practice_event_ids"] = [*ids, event["id"]]
        goal["practice_today"] = len(goal["practice_event_ids"])
        if goal["practice_today"] == goal["daily_target"]:
            goal["evidence"] = [*goal["evidence"], {
                "day": day, "event_id": event["id"], "at": event["at"],
                "source": event["source"], "practice_count": goal["practice_today"],
            }]
            count = len(goal["evidence"])
            if count % 5 == 0:
                goal["milestones"] = [*goal["milestones"], {"days": count, "day": day}]
    if len(goal["evidence"]) >= goal["target_days"] and day >= goal["earliest_completion"]:
        goal.update(status="completed", completed_on=day)
