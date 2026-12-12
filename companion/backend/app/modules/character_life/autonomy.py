"""Persistent, model-free simulation. Each tick commits one decision atomically."""
import asyncio
import json
import logging
import time
from uuid import uuid4

from sqlalchemy import text, update
from sqlmodel import Session, select

from ...db import engine
from ...models import Character, CharacterAutonomy
from .autonomy_evolution import record_practice_day, record_stage_experience
from .creative_goals import advance_milestone
from .autonomy_invites import invitation_due, visible_invite
from .autonomy_goals import apply_activity, begin_or_resume, needs_practice
from .autonomy_plan import calendar_at, choose_activity, refresh_plan
from .autonomy_policy import get_policy
from .autonomy_social import advance as advance_collaboration
from .autonomy_world import WORLD_LEASE_SECONDS, observed_actions, permits, project_world
from .personal_projects import advance_personal_projects
from .stage_actions import ACTION_BY_ACTIVITY, ACTIONS

_LOG = logging.getLogger(__name__)
_INTERVAL = 300
_GOAL_TARGET = 12
_OFFER_SECONDS = 90
CONTEXT_LEASE_SECONDS = WORLD_LEASE_SECONDS
_CONTEXT_RETENTION_SECONDS = 120
_STAGE_COOLDOWN = {
    "interrupted": 30 * 60,
    "failed": 60 * 60,
    "expired": 30 * 60,
}


def now_seconds() -> int:
    return int(time.time())


def begin_write(session: Session) -> None:
    """Serialize claims, pause and acknowledgement across renderer windows."""
    session.execute(text("BEGIN IMMEDIATE"))


def record_stage_result(state: dict, result: str, now: int) -> None:
    offer = state.pop("stage_offer")
    history = state.get("stage_history", [])
    action = ACTIONS[offer.get("activity", "stretch")]
    cooldown = action.cooldown_seconds if result == "completed" else _STAGE_COOLDOWN[result]
    event = {
        "id": offer["id"], "at": now, "source": "stage",
        "activity": action.id, "outcome": result, "decision_id": offer.get("decision_id"),
    }
    cooldown += record_stage_experience(state, event, offer["claimed"])
    event["retry_after"] = now + cooldown
    state["stage_history"] = [event, *history[:19]]
    state["stage_retry_at"] = now + cooldown
    if offer.get("source") == "creative":
        workspace = state.get("creative", {})
        if result == "completed" and offer["claimed"]:
            advance_milestone(workspace, {
                "kind": "stage_playback", "at": now, "receipt_id": event["id"], "stage_action": action.id,
            })
        workspace["activity"] = [{
            "at": now, "action": "stage_result", "stage_action": action.id, "outcome": result,
            "receipt_id": event["id"],
        }, *workspace.get("activity", [])[:14]]


def expire_offer(state: dict, now: int) -> None:
    offer = state.get("stage_offer")
    if offer and offer["expires_at"] <= now:
        record_stage_result(state, "expired", now)


def revoke_offer(state: dict, now: int) -> None:
    if "stage_offer" in state:
        record_stage_result(state, "interrupted", now)


def busy_sources(state: dict, now: int) -> set[str]:
    return {item["kind"] for item in state.get("stage_context", {}).values()
            if item["kind"] != "idle" and item["at"] + CONTEXT_LEASE_SECONDS > now}


def update_stage_context(state: dict, source: str, sequence: int, kind: str, now: int,
                         motion_paths: list[str] | None = None) -> bool:
    contexts = {key: item for key, item in state.get("stage_context", {}).items()
                if item["at"] + _CONTEXT_RETENTION_SECONDS > now}
    previous = contexts.get(source)
    if (previous and sequence <= previous["sequence"]) or (not previous and len(contexts) >= 32):
        return False
    contexts[source] = {"sequence": sequence, "kind": kind, "at": now}
    if motion_paths is not None and state.get("stage_allowed"):
        contexts[source]["actions"] = observed_actions(motion_paths)
    state["stage_context"] = contexts
    expire_offer(state, now)
    if kind != "idle" and state.get("stage_offer", {}).get("claimed"):
        revoke_offer(state, now)
    return True


def snapshot(row: CharacterAutonomy | None) -> dict:
    state = json.loads(row.state) if row else {}
    if "creative" in state:
        state["creative"].pop("token", None)
    now = now_seconds()
    busy = busy_sources(state, now)
    world = project_world(state, now)
    state.pop("stage_context", None)
    offer = state.pop("stage_offer", None)
    invite_busy = bool(busy or offer and offer["claimed"] and offer["expires_at"] > now)
    invite = visible_invite(state, now, invite_busy) if row and row.enabled else None
    state.pop("invite", None)
    available = bool(row and row.enabled and state.get("stage_allowed") and offer
                     and offer["expires_at"] > now)
    ready = (available and not offer["claimed"] and not busy
             and permits(world, offer.get("activity", "stretch")))
    action = ACTIONS[offer.get("activity", "stretch")] if ready else None
    return {
        "enabled": bool(row and row.enabled),
        "goal_target": _GOAL_TARGET,
        "stage_ready": ready,
        "stage_candidate": (
            {"activity": action.id, "asset_path": action.asset_path, "capability": action.capability}
            if action else None
        ),
        "stage_active": available and offer["claimed"],
        "world": world,
        "stage_action_paths": [item.asset_path for item in ACTIONS.values()] if row and row.enabled else [],
        "invitation": invite,
        "invitation_due": bool(row and row.enabled and invitation_due(
            state, now, invite_busy,
        )),
        **state,
        "policy": get_policy(state),
    }


def advance(state: dict, now: int) -> dict:
    state = dict(state)
    expire_offer(state, now)
    busy = busy_sources(state, now)
    world = project_world(state, now)
    plan = refresh_plan(state, now)
    day, _ = calendar_at(now)
    long_goal = begin_or_resume(state.get("long_goal"), day)
    energy = state.get("energy", 70)
    curiosity = state.get("curiosity", 55)
    progress = state.get("goal_progress", 0)
    preferences = dict(state.get("preferences", {}))
    bias = state.get("personality_evolution", {}).get("practice_bias", 0)
    decision_preferences = {**preferences, "practice": preferences.get("practice", 0) + bias}
    history = state.get("history", [])
    last = history[0]["activity"] if history else None
    activity, scores, low_energy = choose_activity(
        energy, curiosity, decision_preferences, last, plan,
        progress < _GOAL_TARGET or needs_practice(long_goal, day),
    )
    previous_energy, previous_curiosity = energy, curiosity
    if activity == "rest":
        energy += 24
        curiosity += 7
        outcome = "recovered"
    elif activity == "practice":
        energy -= 14
        curiosity -= 16
        progress = min(_GOAL_TARGET, progress + 1)
        plan["daily_progress"] += 1
        plan["weekly_progress"] += 1
        outcome = "practiced"
    else:
        energy -= 4
        curiosity += 12
        outcome = "reflected"
    energy = max(0, min(100, energy))
    curiosity = max(0, min(100, curiosity))
    # Compare the actual state effect to the activity's simulated purpose.
    benefit = {
        "rest": energy - previous_energy,
        "practice": previous_curiosity - curiosity,
        "reflect": curiosity - previous_curiosity,
    }[activity]
    old_preference = preferences.get(activity, 0)
    preferences[activity] = max(-8, min(8, old_preference + (1 if benefit >= 10 else -1)))
    event = {
        "id": uuid4().hex,
        "at": now,
        "source": "simulation",
        "activity": activity,
        "outcome": outcome,
        "benefit": benefit,
        "preference_delta": preferences[activity] - old_preference,
        "decision": {"trigger": "scheduled", "reason": "low_energy" if low_energy else "utility",
                     "scores": scores, "busy_sources": sorted(busy)},
    }
    apply_activity(long_goal, day, event)
    record_practice_day(state, plan, event)
    next_bias = state.get("personality_evolution", {}).get("practice_bias", 0)
    decision_preferences = {**preferences, "practice": preferences.get("practice", 0) + next_bias}
    plan["next_activity"], _, _ = choose_activity(
        energy, curiosity, decision_preferences, activity, plan,
        progress < _GOAL_TARGET or needs_practice(long_goal, day),
    )
    stage_action = ACTION_BY_ACTIVITY[activity].id
    if not permits(world, stage_action):
        event["decision"]["stage_constraint"] = "capability"
    if (not state.get("creative_enabled") and not busy and permits(world, stage_action)
            and state.get("stage_allowed") and "stage_offer" not in state
            and now >= state.get("stage_retry_at", 0)):
        state["stage_offer"] = {
            "id": uuid4().hex, "expires_at": now + _OFFER_SECONDS, "claimed": False,
            "activity": stage_action,
            "decision_id": event["id"],
        }
    return {
        **state,
        "energy": energy,
        "curiosity": curiosity,
        "goal_progress": progress,
        "plan": plan,
        "long_goal": long_goal,
        "preferences": preferences,
        "history": [event, *history[:19]],
    }


def tick(now: int) -> None:
    with Session(engine) as session:
        rows = session.exec(select(CharacterAutonomy).where(
            CharacterAutonomy.enabled.is_(True), CharacterAutonomy.due_at <= now,
        )).all()
        for row in rows:
            state = advance(json.loads(row.state), now)
            day = state["plan"]["day"]
            life = state.get("personal_life", {})
            if (life and not state.get("creative_enabled") and not state.get("creative")
                    and life.get("last_day", "") < day and life.get("next_project_on", "") <= day):
                character = session.get(Character, row.character_id)
                if character:
                    advance_personal_projects(state, character, day)
            session.execute(update(CharacterAutonomy).where(
                CharacterAutonomy.character_id == row.character_id,
                CharacterAutonomy.enabled.is_(True),
                CharacterAutonomy.due_at == row.due_at,
                CharacterAutonomy.state == row.state,
            ).values(due_at=now + _INTERVAL, state=json.dumps(state)))
        session.commit()
        begin_write(session)
        advance_collaboration(session, now)
        session.commit()


async def run(stop: asyncio.Event) -> None:
    from .creative_work import run_one

    task = None
    try:
        while not stop.is_set():
            try:
                await asyncio.to_thread(tick, now_seconds())
                if task is None or task.done():
                    if task is not None:
                        task.result()
                    task = asyncio.create_task(run_one(engine, now_seconds))
            except Exception:
                _LOG.exception("Character autonomy tick failed")
                if task is not None and task.done():
                    task = None
            try:
                await asyncio.wait_for(stop.wait(), timeout=15)
            except asyncio.TimeoutError:
                continue
    finally:
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
