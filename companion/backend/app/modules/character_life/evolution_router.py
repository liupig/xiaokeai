"""User controls for private life records and explicitly shared simulation."""
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from ...db import get_session
from ...models import CharacterAutonomy, CharacterCollaboration, MemoryEpisode
from . import autonomy
from . import autonomy_evolution as evolution
from . import autonomy_social as social
from .autonomy import begin_write, snapshot
from .creative_knowledge import forget

router = APIRouter()


def load_for_write(session: Session, char_id: int) -> tuple[CharacterAutonomy, dict]:
    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if row is None:
        raise HTTPException(404, "角色档案不存在")
    return row, json.loads(row.state)


def save(session: Session, row: CharacterAutonomy, state: dict) -> dict:
    row.state = json.dumps(state)
    result = snapshot(row)
    session.commit()
    return result


class BiographyText(BaseModel):
    text: str = Field(min_length=1, max_length=500)

    def clean(self) -> str:
        value = self.text.strip()
        if not value:
            raise HTTPException(422, "请输入内容")
        return value


@router.post("/{char_id}/autonomy/biography")
def add_note(char_id: int, body: BiographyText, session: Session = Depends(get_session)):
    note = body.clean()
    row, state = load_for_write(session, char_id)
    evolution.remember_note(state, note, autonomy.now_seconds())
    return save(session, row, state)


@router.post("/{char_id}/autonomy/biography/episode/{episode_id}")
def link_episode(char_id: int, episode_id: int, session: Session = Depends(get_session)):
    row, state = load_for_write(session, char_id)
    episode = session.get(MemoryEpisode, episode_id)
    if not episode or episode.character_id != char_id:
        raise HTTPException(404, "会话记忆不存在")
    evolution.remember(state, {"id": f"episode:{episode_id}", "episode_id": episode_id,
                               "at": autonomy.now_seconds(), "source": "conversation"})
    return save(session, row, state)


@router.put("/{char_id}/autonomy/biography/{entry_id}")
def correct_note(char_id: int, entry_id: str, body: BiographyText, session: Session = Depends(get_session)):
    note = body.clean()
    row, state = load_for_write(session, char_id)
    entry = next((item for item in state.get("biography", []) if item["id"] == entry_id), None)
    if entry is None:
        raise HTTPException(404, "经历不存在")
    entry.update(correction=note, corrected_at=autonomy.now_seconds())
    return save(session, row, state)


@router.delete("/{char_id}/autonomy/biography/{entry_id}")
def delete_note(char_id: int, entry_id: str, session: Session = Depends(get_session)):
    row, state = load_for_write(session, char_id)
    state["biography"] = [item for item in state.get("biography", []) if item["id"] != entry_id]
    return save(session, row, state)


class Rollback(BaseModel):
    kind: Literal["personality", "skill"]
    evidence_id: str = Field(min_length=1, max_length=64)
    activity: Literal["stretch", "think", "look"] | None = None


@router.put("/{char_id}/autonomy/knowledge/{entry_id}")
def correct_knowledge(char_id: int, entry_id: str, body: BiographyText, session: Session = Depends(get_session)):
    lesson = body.clean()
    if len(lesson) > 320:
        raise HTTPException(422, "经验内容最多 320 字")
    row, state = load_for_write(session, char_id)
    entry = next((item for item in state.get("creative", {}).get("knowledge", [])
                  if item["id"] == entry_id), None)
    if entry is None:
        raise HTTPException(404, "经验不存在")
    entry.update(lesson=lesson, corrected_at=autonomy.now_seconds())
    return save(session, row, state)


@router.delete("/{char_id}/autonomy/knowledge/{entry_id}")
def forget_knowledge(char_id: int, entry_id: str, session: Session = Depends(get_session)):
    row, state = load_for_write(session, char_id)
    if not forget(state, entry_id):
        raise HTTPException(404, "经验不存在")
    return save(session, row, state)


@router.post("/{char_id}/autonomy/rollback")
def rollback(char_id: int, body: Rollback, session: Session = Depends(get_session)):
    row, state = load_for_write(session, char_id)
    if body.kind == "personality":
        changed = evolution.rollback_personality(state, body.evidence_id, autonomy.now_seconds())
    else:
        changed = body.activity is not None and evolution.rollback_skill(state, body.activity, body.evidence_id)
    if not changed:
        raise HTTPException(409, "该变化已更新或已回滚")
    return save(session, row, state)


class CollaborationRequest(BaseModel):
    partner_id: int = Field(gt=0)
    authorize_both: Literal[True]


@router.get("/{char_id}/autonomy/collaborations")
def list_collaborations(char_id: int, session: Session = Depends(get_session)):
    rows = session.exec(select(CharacterCollaboration).where(social.participant(char_id))
                        .order_by(CharacterCollaboration.created_at.desc()).limit(10)).all()
    return [social.payload(row) for row in rows]


@router.post("/{char_id}/autonomy/collaborations")
def start_collaboration(char_id: int, body: CollaborationRequest, session: Session = Depends(get_session)):
    begin_write(session)
    row = social.start(session, char_id, body.partner_id, autonomy.now_seconds())
    if row is None:
        raise HTTPException(409, "需要两个已启用自主生活且无近期协作的角色")
    result = social.payload(row)
    session.commit()
    return result


@router.delete("/{char_id}/autonomy/collaborations/{session_id}")
def cancel_collaboration(char_id: int, session_id: str, session: Session = Depends(get_session)):
    begin_write(session)
    row = session.exec(select(CharacterCollaboration).where(
        CharacterCollaboration.id == session_id, social.participant(char_id),
    )).first()
    if row is None:
        raise HTTPException(404, "协作不存在")
    if row.status == "active":
        row.status = "cancelled"
    result = social.payload(row)
    session.commit()
    return result
