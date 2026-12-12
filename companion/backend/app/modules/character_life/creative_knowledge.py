"""Private lessons linked to committed works or completed stage receipts."""
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class LearningRequest(BaseModel):
    source_kind: Literal["work", "stage"]
    source_id: str = Field(min_length=1, max_length=64)
    lesson: str = Field(min_length=1, max_length=320)

    @field_validator("lesson", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


def _retained_sources(state: dict) -> dict:
    work = state.get("creative", {})
    candidates = [
        {"kind": "work", "id": item["id"], "at": item["finished_at"], "title": item["title"],
         "excerpt": item["content"][:360]}
        for item in work.get("works", [])
    ]
    candidates.extend(
        {"kind": "stage", "id": item["id"], "at": item["at"], "activity": item["activity"]}
        for item in state.get("stage_history", []) if item["outcome"] == "completed"
    )
    return {(item["kind"], item["id"]): item for item in candidates}


def sources(state: dict) -> dict:
    workspace = state.get("creative", {})
    excluded = {(item["kind"], item["id"]) for item in workspace.get("forgotten_sources", [])}
    excluded.update((item["source"]["kind"], item["source"]["id"]) for item in workspace.get("knowledge", []))
    return {key: item for key, item in _retained_sources(state).items() if key not in excluded}


def learn(state: dict, request: LearningRequest, offered: list[dict], now: int) -> bool:
    key = (request.source_kind, request.source_id)
    if not any((item["kind"], item["id"]) == key for item in offered):
        return False
    source = sources(state).get(key)
    if source is None:
        return False
    workspace = state["creative"]
    previous = workspace.get("knowledge", [])
    if len(previous) >= 24:
        forget(state, previous[-1]["id"])
        previous = workspace["knowledge"]
    workspace["knowledge"] = [
        {"id": uuid4().hex, "at": now, "lesson": request.lesson, "source": source},
        *previous,
    ]
    return True


def forget(state: dict, knowledge_id: str) -> bool:
    workspace = state.get("creative", {})
    entries = workspace.get("knowledge", [])
    item = next((entry for entry in entries if entry["id"] == knowledge_id), None)
    if item is None:
        return False
    source = item["source"]
    retained = _retained_sources(state)
    markers = [*workspace.get("forgotten_sources", []), source]
    workspace["forgotten_sources"] = [
        {"kind": kind, "id": identifier}
        for kind, identifier in dict.fromkeys((entry["kind"], entry["id"]) for entry in markers)
        if (kind, identifier) in retained
    ]
    workspace["knowledge"] = [entry for entry in entries if entry["id"] != knowledge_id]
    return True
