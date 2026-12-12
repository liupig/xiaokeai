"""角色卡 CRUD + 酒馆卡导入/导出。"""
import json
import re
from pathlib import Path
from typing import List, Literal
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import literal
from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session, delete, or_, select

from ..db import get_session
from ..models import (
    Asset, Character, CharacterAutonomy, CharacterCollaboration, CharacterLife, ChatMessage,
    MemoryEpisode, MemoryExtractCursor, MemoryFact, PinnedMessage,
)
from ..modules.character import exporter as card_exporter
from ..modules.character import importer as card_importer
from ..modules.character.card import parse_greetings
from ..modules.character_life.evolution_router import router as evolution_router
from ..paths import AVATARS_DIR

router = APIRouter(prefix="/api/characters", tags=["characters"])
router.include_router(evolution_router)

# PUT / 更新时允许写回的列（其余列保持原值）
_EDITABLE_FIELDS = (
    "name", "model_asset_id", "persona", "boundary", "greeting",
    "voice", "emotion_map", "idle_motion",
    "personality", "scenario", "mes_example", "greetings", "lorebook",
    "tags", "creator", "card_version",
)


@router.get("")
def list_characters(session: Session = Depends(get_session)) -> List[Character]:
    return session.exec(select(Character).order_by(Character.id)).all()


@router.post("")
def create_character(char: Character, session: Session = Depends(get_session)) -> Character:
    char.id = None
    char.character_life_enabled = False
    session.add(char)
    session.commit()
    session.refresh(char)
    return char


@router.put("/{char_id}")
def update_character(char_id: int, patch: Character,
                     session: Session = Depends(get_session)) -> Character:
    char = session.get(Character, char_id)
    if not char:
        raise HTTPException(404, "角色不存在")
    for field in _EDITABLE_FIELDS:
        setattr(char, field, getattr(patch, field))
    session.add(char)
    session.commit()
    session.refresh(char)
    return char


@router.post("/import")
async def import_character(file: UploadFile, session: Session = Depends(get_session)) -> Character:
    """拖入酒馆 PNG 卡或 JSON 卡，解析入库；PNG 原图留档做角色封面。"""
    data = await file.read()
    try:
        parsed = card_importer.parse_card(data, filename=file.filename or "")
    except card_importer.CardParseError as exc:
        raise HTTPException(400, str(exc)) from exc
    fields = card_importer.card_to_character_fields(parsed)
    is_png = data[:8] == card_importer.PNG_MAGIC
    fields["avatar_path"] = "__pending__" if is_png else ""
    char = Character(**fields)
    session.add(char)
    session.commit()
    session.refresh(char)
    # Card canon stays untouched; shared-time interactions are enabled by default.
    try:
        from ..modules.flags import enabled
        if enabled(session, 'journey'):
            from ..modules.journey.service import configure
            configure(char.id, 'full', explicit=False)
    except Exception as exc:
        print(f'[journey] import mode skipped: {exc}')
    if is_png:
        avatar_name = f"char_{char.id}.png"
        (AVATARS_DIR / avatar_name).write_bytes(data)
        char.avatar_path = avatar_name
        session.add(char)
        session.commit()
        session.refresh(char)
    return char


@router.get("/{char_id}/export")
def export_character(char_id: int, session: Session = Depends(get_session)) -> Response:
    """导出 SillyTavern v2 PNG 角色卡，可直接拖回酒馆。"""
    char = session.get(Character, char_id)
    if not char:
        raise HTTPException(404, "角色不存在")
    try:
        png = card_exporter.export_png_bytes(char)
    except Exception as exc:
        raise HTTPException(500, f"导出失败：{exc}") from exc
    filename = card_exporter.export_filename(char)
    ascii_name = re.sub(r"[^A-Za-z0-9._-]+", "_", char.name or "character") or "character"
    utf8_name = quote(filename)
    return Response(
        content=png,
        media_type="image/png",
        headers={
            "Content-Disposition": (
                f"attachment; filename=\"{ascii_name}.png\"; filename*=UTF-8''{utf8_name}"
            )
        },
    )


@router.post("/{char_id}/greeting")
def character_greeting(char_id: int, session: Session = Depends(get_session)) -> dict:
    """开场白：角色卡里写的第一句，直接由她说出来（不调模型）。

    对齐酒馆的 first_mes：开场白是聊天记录的一部分，落库为 assistant welcome。
    幂等：上一条已经是同一段开场白就不重复插。
    """
    char = session.get(Character, char_id)
    if not char:
        raise HTTPException(404, "角色不存在")
    text = (char.greeting or "").strip()
    if not text:
        variants = parse_greetings(getattr(char, "greetings", "") or "")
        text = variants[0].strip() if variants else ""
    if not text:
        return {"spoken": False, "text": "", "message_id": None}
    latest = session.exec(
        select(ChatMessage)
        .where(ChatMessage.character_id == char_id)
        .order_by(ChatMessage.id.desc()).limit(1)
    ).first()
    if latest and latest.role == "assistant" and (latest.content or "").strip() == text:
        return {"spoken": False, "text": text, "message_id": latest.id}
    row = ChatMessage(
        character_id=char_id, role="assistant", content=text,
        full_content=text, kind="welcome",
    )
    session.add(row)
    session.commit()
    session.refresh(row)
    return {"spoken": True, "text": text, "message_id": row.id}


@router.get("/{char_id}/avatar")
def character_avatar(char_id: int, session: Session = Depends(get_session)) -> FileResponse:
    char = session.get(Character, char_id)
    if not char or not (char.avatar_path or "").strip():
        raise HTTPException(404, "没有封面")
    fp = (AVATARS_DIR / Path(char.avatar_path).name).resolve()
    try:
        fp.relative_to(AVATARS_DIR.resolve())
    except ValueError:
        raise HTTPException(404, "没有封面")
    if not fp.is_file():
        raise HTTPException(404, "没有封面")
    return FileResponse(fp)


@router.get("/{char_id}/life-journal")
def life_journal(char_id: int, session: Session = Depends(get_session)):
    from ..modules.character_life.service import public_journal

    character = session.get(Character, char_id)
    if character is None:
        raise HTTPException(404, "角色不存在")
    enabled = character.character_life_enabled
    row = session.get(CharacterLife, char_id) if enabled else None
    if row is None:
        return {"enabled": enabled, "journal": None}
    spoken = session.exec(select(ChatMessage.content).where(
        ChatMessage.character_id == char_id, ChatMessage.role == "assistant",
        or_(ChatMessage.kind == "qa", ChatMessage.kind.is_(None)),
    ).order_by(ChatMessage.id.desc()).limit(100)).all()
    return {"enabled": enabled, "journal": public_journal(row, list(spoken))}


@router.post("/{char_id}/life-journal")
async def prepare_life_journal(char_id: int, session: Session = Depends(get_session)):
    from ..modules.character_life.service import prepare_journal

    character = session.get(Character, char_id)
    if character is None:
        raise HTTPException(404, "角色不存在")
    if not character.character_life_enabled:
        return {"enabled": False, "journal": None}
    session.rollback()
    ready = await prepare_journal(char_id)
    result = life_journal(char_id, session)
    if not ready and result["enabled"]:
        # 仍有旧手账时照常展示，日期使用户能看出最后一次更新。
        journal = result["journal"]
        if journal and any(value for key, value in journal.items() if key != "as_of"):
            return result
        raise HTTPException(503, "角色人生暂未生成，请检查对话模型配置后重试")
    return result


class LifeJournalToggle(BaseModel):
    enabled: bool


@router.get("/{char_id}/autonomy")
def get_autonomy(char_id: int, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import snapshot

    if session.get(Character, char_id) is None:
        raise HTTPException(404, "角色不存在")
    return snapshot(session.get(CharacterAutonomy, char_id))


@router.put("/{char_id}/autonomy")
def set_autonomy(char_id: int, body: LifeJournalToggle, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, now_seconds, revoke_offer

    begin_write(session)
    statement = insert(CharacterAutonomy).from_select(
        ["character_id", "enabled", "due_at", "state"],
        select(Character.id, literal(body.enabled), literal(0), literal("{}"))
        .where(Character.id == char_id),
    ).on_conflict_do_update(
        index_elements=[CharacterAutonomy.character_id],
        set_={"enabled": body.enabled, "due_at": 0},
        where=CharacterAutonomy.enabled != body.enabled,
    )
    session.execute(statement)
    row = session.get(CharacterAutonomy, char_id)
    if row and not body.enabled:
        from ..modules.character_life.autonomy_social import cancel_for_character

        cancel_for_character(session, char_id)
        state = json.loads(row.state)
        if "creative" in state:
            state["creative"].pop("token", None)
            state["creative"]["status"] = "paused"
        revoke_offer(state, now_seconds())
        state.pop("invite", None)
        row.state = json.dumps(state)
    result = get_autonomy(char_id, session)
    session.commit()
    return result


class AutonomyPolicy(BaseModel):
    daily_model_limit: int = Field(strict=True, ge=0, le=4)
    quiet_start: int = Field(strict=True, ge=0, le=23)
    quiet_end: int = Field(strict=True, ge=0, le=23)


@router.put("/{char_id}/autonomy/policy")
def set_autonomy_policy(char_id: int, body: AutonomyPolicy, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, snapshot

    if body.quiet_start == body.quiet_end:
        raise HTTPException(422, "静默时段的起止时间必须不同")
    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row:
        raise HTTPException(404, "自主生活档案不存在")
    state = json.loads(row.state)
    state["policy"] = body.model_dump()
    row.state = json.dumps(state, ensure_ascii=False)
    result = snapshot(row)
    session.commit()
    return result


@router.put("/{char_id}/autonomy/creative")
def set_creative_work(char_id: int, body: LifeJournalToggle, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, now_seconds, revoke_offer, snapshot

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row or (body.enabled and not row.enabled):
        raise HTTPException(409, "自主生活未开启")
    state = json.loads(row.state)
    if bool(state.get("creative_enabled")) != body.enabled:
        state["creative_enabled"] = body.enabled
        workspace = state.setdefault("creative", {})
        workspace.pop("token", None)
        workspace["status"] = "ready" if body.enabled else "paused"
        if body.enabled and workspace.get("next_at") is None:
            workspace["next_at"] = 0
        if not body.enabled and state.get("stage_offer", {}).get("source") == "creative":
            revoke_offer(state, now_seconds())
        state.pop("invite", None)
        row.state = json.dumps(state, ensure_ascii=False)
    result = snapshot(row)
    session.commit()
    return result


@router.put("/{char_id}/autonomy/stage")
def set_autonomy_stage(char_id: int, body: LifeJournalToggle, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, now_seconds, revoke_offer, snapshot

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row or (body.enabled and not row.enabled):
        raise HTTPException(409, "自主生活未开启")
    state = json.loads(row.state)
    state["stage_allowed"] = body.enabled
    if not body.enabled:
        revoke_offer(state, now_seconds())
        for context in state.get("stage_context", {}).values():
            context.pop("actions", None)
    row.state = json.dumps(state)
    session.commit()
    return snapshot(row)


@router.put("/{char_id}/autonomy/invitation")
def set_autonomy_invitation(char_id: int, body: LifeJournalToggle, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, snapshot

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row or (body.enabled and not row.enabled):
        raise HTTPException(409, "自主生活未开启")
    state = json.loads(row.state)
    state["invite_allowed"] = body.enabled
    if not body.enabled:
        state.pop("invite", None)
    row.state = json.dumps(state)
    result = snapshot(row)
    session.commit()
    return result


@router.post("/{char_id}/autonomy/invitation/check")
def check_autonomy_invitation(char_id: int, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, busy_sources, now_seconds
    from ..modules.character_life.autonomy_invites import maybe_invite, visible_invite

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row or not row.enabled:
        return {"invitation": None}
    now = now_seconds()
    previous = json.loads(row.state)
    state = dict(previous)
    offer = state.get("stage_offer")
    busy = bool(busy_sources(state, now) or (offer and offer["claimed"] and offer["expires_at"] > now))
    maybe_invite(state, now, busy)
    invitation = visible_invite(state, now, busy)
    if state != previous:
        row.state = json.dumps(state)
        session.commit()
    return {"invitation": invitation}


class InvitationResponse(BaseModel):
    response: Literal["accepted", "declined"]


@router.put("/{char_id}/autonomy/invitation/{invite_id}")
def answer_autonomy_invitation(char_id: int, invite_id: str, body: InvitationResponse,
                               session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, busy_sources, now_seconds
    from ..modules.character_life.autonomy_invites import respond

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row or not row.enabled:
        return {"accepted": False}
    now = now_seconds()
    state = json.loads(row.state)
    accepted = respond(state, invite_id, body.response, now, bool(busy_sources(state, now)))
    if accepted:
        row.state = json.dumps(state)
        session.commit()
    return {"accepted": accepted}


@router.post("/{char_id}/autonomy/stage/claim")
def claim_autonomy_stage(char_id: int, activity: str = "stretch", session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, busy_sources, expire_offer, now_seconds
    from ..modules.character_life.stage_actions import ACTIONS
    from ..modules.character_life.autonomy_world import permits, project_world

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row or not row.enabled:
        return {"action": None}
    now = now_seconds()
    state = json.loads(row.state)
    expire_offer(state, now)
    offer = state.get("stage_offer")
    action = None
    if (state.get("stage_allowed") and not busy_sources(state, now) and offer
            and not offer["claimed"] and offer.get("activity", "stretch") == activity
            and permits(project_world(state, now), activity)):
        definition = ACTIONS[activity]
        offer.update(claimed=True, expires_at=now + definition.lease_seconds)
        action = {"id": offer["id"], "activity": activity, "lease_seconds": definition.lease_seconds}
    row.state = json.dumps(state)
    session.commit()
    return {"action": action}


class StageContext(BaseModel):
    source: UUID
    sequence: int = Field(ge=1, le=2**53 - 1)
    kind: Literal["idle", "dialogue", "stage"]
    motion_paths: list[str] | None = Field(default=None, max_length=3)


@router.put("/{char_id}/autonomy/stage/context")
def put_autonomy_stage_context(char_id: int, body: StageContext, session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, now_seconds, update_stage_context

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row or not row.enabled:
        return {"accepted": False}
    state = json.loads(row.state)
    accepted = update_stage_context(state, body.source.hex, body.sequence, body.kind, now_seconds(),
                                    body.motion_paths)
    if accepted:
        row.state = json.dumps(state)
        session.commit()
    return {"accepted": accepted}


class StageResult(BaseModel):
    outcome: Literal["completed", "interrupted", "failed"]


@router.put("/{char_id}/autonomy/stage/{action_id}/result")
def finish_autonomy_stage(char_id: int, action_id: str, body: StageResult,
                          session: Session = Depends(get_session)):
    from ..modules.character_life.autonomy import begin_write, expire_offer, now_seconds, record_stage_result

    begin_write(session)
    row = session.get(CharacterAutonomy, char_id)
    if not row:
        raise HTTPException(404, "舞台任务不存在")
    now = now_seconds()
    state = json.loads(row.state)
    expire_offer(state, now)
    offer = state.get("stage_offer")
    if row.enabled and state.get("stage_allowed") and offer and offer["claimed"] and offer["id"] == action_id:
        record_stage_result(state, body.outcome, now)
    recorded = next((event for event in state.get("stage_history", []) if event["id"] == action_id), None)
    if not recorded:
        raise HTTPException(404, "舞台任务不存在")
    row.state = json.dumps(state)
    session.commit()
    return {"outcome": recorded["outcome"]}


@router.put("/{char_id}/life-journal/enabled")
def update_life_journal(char_id: int, body: LifeJournalToggle, background: BackgroundTasks,
                        session: Session = Depends(get_session)):
    from ..modules.character_life.service import warm_journal

    character = session.get(Character, char_id)
    if character is None:
        raise HTTPException(404, "角色不存在")
    if character.character_life_enabled != body.enabled:
        character.character_life_enabled = body.enabled
        session.commit()
        if body.enabled:
            background.add_task(warm_journal, char_id)
    return {"enabled": body.enabled}


@router.delete("/{char_id}")
def delete_character(char_id: int, session: Session = Depends(get_session)):
    char = session.get(Character, char_id)
    if not char:
        raise HTTPException(404, "角色不存在")
    for model in (ChatMessage, MemoryFact, MemoryEpisode, PinnedMessage):
        rows = session.exec(select(model).where(model.character_id == char_id)).all()
        for row in rows:
            session.delete(row)
    cursor = session.get(MemoryExtractCursor, char_id)
    if cursor is not None:
        session.delete(cursor)
    session.exec(delete(CharacterLife).where(CharacterLife.character_id == char_id))
    session.exec(delete(CharacterAutonomy).where(CharacterAutonomy.character_id == char_id))
    session.exec(delete(CharacterCollaboration).where(or_(
        CharacterCollaboration.first_id == char_id, CharacterCollaboration.second_id == char_id,
    )))
    session.delete(char)
    session.commit()
    try:
        from ..modules.journey.service import reset
        reset(char_id)
    except Exception as exc:
        print(f'[journey] character cleanup skipped: {exc}')
    avatar = AVATARS_DIR / f"char_{char_id}.png"
    if avatar.is_file():
        try:
            avatar.unlink()
        except OSError:
            pass
    return {"ok": True}
