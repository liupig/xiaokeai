"""Bounded invitations that are visible only during daytime and idle periods."""
from datetime import datetime
from uuid import uuid4

from .autonomy_plan import calendar_at
from .autonomy_policy import get_policy

_INVITE_SECONDS = 300
_RETRY_SECONDS = 24 * 60 * 60


def latest_work(state: dict) -> dict:
    if state.get("creative_enabled"):
        works = state.get("creative", {}).get("works", [])
    elif "creative" not in state:
        works = state.get("personal_life", {}).get("works", [])
    else:
        return {}
    return works[0] if works else {}


def invitation_window(state: dict, now: int) -> bool:
    hour = datetime.fromtimestamp(now).hour
    policy = get_policy(state)
    start, end = policy["quiet_start"], policy["quiet_end"]
    quiet = start <= hour < end if start < end else hour >= start or hour < end
    return not quiet


def visible_invite(state: dict, now: int, busy: bool) -> dict | None:
    invite = state.get("invite")
    if (state.get("invite_allowed") and not busy and invitation_window(state, now)
            and invite and invite.get("work_id") and invite["expires_at"] > now):
        return invite
    return None


def maybe_invite(state: dict, now: int, busy: bool) -> None:
    invite = state.get("invite")
    if invite and (invite["expires_at"] <= now or not invite.get("work_id")):
        state.pop("invite")
    if invitation_due(state, now, busy):
        work = latest_work(state)
        state["invite"] = {"id": uuid4().hex, "expires_at": now + _INVITE_SECONDS, "work_id": work["id"]}
        state["invite_day"] = work["finished_on"]


def invitation_due(state: dict, now: int, busy: bool) -> bool:
    day, _ = calendar_at(now)
    latest = latest_work(state)
    return bool(state.get("invite_allowed") and not busy and invitation_window(state, now)
                and now >= state.get("invite_retry_at", 0)
                and day != state.get("invite_day") and latest.get("finished_on") == day
                and (latest.get("content") or latest.get("artifact", {}).get("texts")))


def respond(state: dict, invite_id: str, response: str, now: int, busy: bool) -> bool:
    invite = visible_invite(state, now, busy)
    if not invite or invite["id"] != invite_id:
        return False
    state.pop("invite")
    state["invite_retry_at"] = now + _RETRY_SECONDS
    state["last_invite_result"] = {"id": invite_id, "response": response, "at": now}
    return True
