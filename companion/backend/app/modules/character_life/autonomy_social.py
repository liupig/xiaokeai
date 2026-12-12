"""Shared, deterministic two-character sessions with explicit local-owner consent."""
import json
from uuid import uuid4

from sqlmodel import Session, delete, or_, select

from ...models import CharacterAutonomy, CharacterCollaboration

_DAY = 86400
_ROUND_INTERVAL = 60
_ROUND_LIMIT = 3
_TTL = 600


def participant(character_id: int):
    return or_(CharacterCollaboration.first_id == character_id,
               CharacterCollaboration.second_id == character_id)


def payload(row: CharacterCollaboration) -> dict:
    return {
        "id": row.id, "first_id": row.first_id, "second_id": row.second_id,
        "status": row.status, "created_at": row.created_at, "expires_at": row.expires_at,
        "rounds": row.rounds, "round_limit": _ROUND_LIMIT, "events": json.loads(row.events),
    }


def start(session: Session, first: int, second: int, now: int) -> CharacterCollaboration | None:
    if first == second or any(not (row := session.get(CharacterAutonomy, cid)) or not row.enabled
                              for cid in (first, second)):
        return None
    recent = session.exec(select(CharacterCollaboration.id).where(
        or_(participant(first), participant(second)),
        or_(CharacterCollaboration.status == "active", CharacterCollaboration.created_at > now - _DAY),
    ).limit(1)).first()
    if recent:
        return None
    row = CharacterCollaboration(id=uuid4().hex, first_id=first, second_id=second,
                                 created_at=now, next_at=now, expires_at=now + _TTL)
    session.add(row)
    return row


def cancel_for_character(session: Session, character_id: int) -> None:
    for row in session.exec(select(CharacterCollaboration).where(
        participant(character_id), CharacterCollaboration.status == "active",
    )):
        row.status = "cancelled"


def advance(session: Session, now: int) -> None:
    rows = session.exec(select(CharacterCollaboration).where(
        CharacterCollaboration.status == "active",
        or_(CharacterCollaboration.next_at <= now, CharacterCollaboration.expires_at <= now),
    )).all()
    for row in rows:
        if row.expires_at <= now:
            row.status = "expired"
            continue
        if any(not (owner := session.get(CharacterAutonomy, cid)) or not owner.enabled
               for cid in (row.first_id, row.second_id)):
            row.status = "cancelled"
            continue
        round_index = row.rounds
        actor = row.first_id if round_index % 2 == 0 else row.second_id
        events = json.loads(row.events)
        events.append({
            "round": round_index + 1, "actor_id": actor, "at": now,
            "source": "shared_simulation", "activity": ("set_goal", "practice", "reflect")[round_index],
        })
        row.events = json.dumps(events)
        row.rounds += 1
        row.next_at = now + _ROUND_INTERVAL
        if row.rounds >= _ROUND_LIMIT:
            row.status = "completed"
    session.exec(delete(CharacterCollaboration).where(
        CharacterCollaboration.status != "active", CharacterCollaboration.created_at <= now - 30 * _DAY,
    ))
