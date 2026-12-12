"""Bounded personal evidence and reversible behavior updates."""
from uuid import uuid4

BIOGRAPHY_LIMIT = 60


def remember(state: dict, entry: dict) -> None:
    history = state.get("biography", [])
    if not any(item["id"] == entry["id"] for item in history):
        state["biography"] = [entry, *history[:BIOGRAPHY_LIMIT - 1]]


def remember_note(state: dict, note: str, now: int) -> None:
    remember(state, {"id": uuid4().hex, "at": now, "source": "user_note", "note": note})


def record_practice_day(state: dict, plan: dict, event: dict) -> None:
    if event["activity"] != "practice" or plan["daily_progress"] != plan["daily_target"]:
        return
    day = plan["day"]
    if day <= state.get("last_biography_day", ""):
        return
    state["last_biography_day"] = day
    evidence = {"id": event["id"], "at": event["at"], "day": day, "source": "simulation",
                "activity": "practice", "outcome": "practiced", "count": plan["daily_progress"]}
    remember(state, evidence)
    personality = dict(state.get("personality_evolution", {}))
    samples = [*personality.get("pending", []), evidence]
    value = personality.get("practice_bias", 0)
    if len(samples) == 3 and value < 4:
        history = personality.get("history", [])
        personality["history"] = [{
            "id": uuid4().hex, "at": event["at"], "before": value, "after": value + 1,
            "reason": "repeated_practice", "evidence": samples,
        }, *history[:11]]
        personality.update(practice_bias=value + 1, pending=[])
    else:
        personality["pending"] = samples[-2:]
    state["personality_evolution"] = personality


def rollback_personality(state: dict, change_id: str, now: int) -> bool:
    current = state.get("personality_evolution", {})
    history = current.get("history", [])
    if not history or history[0]["id"] != change_id or history[0]["reason"] == "rollback":
        return False
    previous = history[0]
    target = previous["before"]
    state["personality_evolution"] = {
        "practice_bias": target, "pending": [],
        "history": [{"id": uuid4().hex, "at": now, "before": current["practice_bias"],
                     "after": target, "reason": "rollback", "evidence": [],
                     "reverts": change_id}, *history[:11]],
    }
    return True


def record_stage_experience(state: dict, event: dict, claimed: bool) -> int:
    """Return cooldown adjustment in seconds, based only on terminal playback evidence."""
    if not claimed or event["outcome"] == "expired":
        return 0
    remember(state, {key: event[key] for key in ("id", "at", "source", "activity", "outcome")})
    skills = dict(state.get("stage_skills", {}))
    key = event["activity"]
    previous = skills.get(key, {"readiness": 0, "samples": 0})
    if previous.get("event_id") == event["id"]:
        return 0
    # An interruption is evidence of contention rather than a playback failure.
    change = {"completed": 1, "interrupted": 0, "failed": -2}[event["outcome"]]
    readiness = max(-4, min(4, previous["readiness"] + change))
    skills[key] = {
        "readiness": readiness, "samples": min(10_000, previous["samples"] + 1),
        "event_id": event["id"], "outcome": event["outcome"], "previous": previous["readiness"],
    }
    state["stage_skills"] = skills
    return -readiness * 60


def rollback_skill(state: dict, activity: str, event_id: str) -> bool:
    skills = state.get("stage_skills", {})
    skill = skills.get(activity)
    if not skill or skill.get("event_id") != event_id or skill.get("rolled_back"):
        return False
    history = state.get("stage_history", [])
    if history and history[0]["id"] == event_id:
        state["stage_retry_at"] += (skill["readiness"] - skill["previous"]) * 60
    skills[activity] = {**skill, "readiness": skill["previous"], "rolled_back": True}
    return True
