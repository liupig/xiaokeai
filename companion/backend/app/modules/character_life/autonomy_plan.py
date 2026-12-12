"""Local-calendar goals and evidence-backed summaries for autonomous simulation."""
from datetime import datetime, timedelta

from .agenda import windows

DAILY_TARGET = 3
WEEKLY_TARGET = 12


def calendar_at(now: int) -> tuple[str, str]:
    day = datetime.fromtimestamp(now).date()
    return windows(day)["today"], (day - timedelta(days=day.weekday())).isoformat()


def refresh_plan(state: dict, now: int) -> dict:
    day, week = calendar_at(now)
    previous = state.get("plan", {})
    if previous.get("day", "") >= day:
        return dict(previous)
    weekly_progress = previous["weekly_progress"] if previous.get("week") == week else 0
    # A missed target carries forward only the need for more practice, never old actions.
    carry_practice = bool(previous and previous["daily_progress"] < DAILY_TARGET)
    if previous:
        state["daily_reflection"] = {
            "day": previous["day"],
            "practice_count": previous["daily_progress"],
            "reason": "carry_practice" if carry_practice else "target_met",
            "source": "simulation",
        }
    return {
        "day": day, "week": week,
        "daily_progress": 0, "weekly_progress": weekly_progress,
        "daily_target": DAILY_TARGET, "weekly_target": WEEKLY_TARGET,
        "carry_practice": carry_practice,
    }


def choose_activity(energy: int, curiosity: int, preferences: dict, previous: str | None,
                    plan: dict, goal_pending: bool) -> tuple[str, dict, bool]:
    scores = {
        "rest": 100 - energy,
        "practice": curiosity + (10 if goal_pending else 0)
        + (5 if plan["carry_practice"] and plan["daily_progress"] < plan["daily_target"] else 0),
        "reflect": 50,
    }
    scores = {key: score + preferences.get(key, 0) - (18 if key == previous else 0)
              for key, score in scores.items()}
    low_energy = energy < 20
    return ("rest" if low_energy else max(scores, key=scores.__getitem__)), scores, low_energy
