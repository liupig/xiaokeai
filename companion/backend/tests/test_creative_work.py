import asyncio
import json

from sqlmodel import Session, create_engine

from app.models import Character, CharacterAutonomy
from app.modules.character_life import autonomy, creative_work


def test_series_preserves_independent_drafts_and_publication_order():
    workspace = {}

    def write(title, content, **selection):
        return creative_work._write_document(workspace, creative_work.WorkTurn(
            action="write", title=title, purpose="随笔", content=content, reflection="检查细节", **selection,
        ), 100)

    first_kind, first = write("金毛", "初稿")
    second_kind, second = write("柴犬", "留在门口", new_document=True)
    _, third = write("另一篇", "待续", new_document=True)
    assert (first_kind, second_kind) == ("draft", "draft")
    assert write("别的角色的稿件", "不能覆盖", document_id="unknown") is None
    revision_kind, revision = write("金毛", "慢慢走过来", document_id=first["id"])
    assert revision_kind == "revision"
    assert revision["revision"] == 2

    def publish(identifiers):
        return creative_work._publish_documents(workspace, creative_work.WorkTurn(
            action="publish", title="洗狗房手记", document_ids=identifiers, reflection="整理成册",
        ), 200)

    assert publish([first["id"], "unknown"]) is None
    assert publish([first["id"], first["id"]]) is None
    assert publish([second["id"], first["id"]])["content"] == "柴犬\n留在门口\n\n金毛\n慢慢走过来"
    assert creative_work.drafts_of(workspace) == [third]


def test_model_decisions_create_edit_and_publish_isolated_documents(api_client, monkeypatch):
    engine = api_client.engine
    clock = 1_800_000_000
    monkeypatch.setattr(autonomy, "now_seconds", lambda: clock)
    monkeypatch.setattr(autonomy, "engine", engine)
    monkeypatch.setattr(creative_work.settings_store, "get_all", lambda session: {
        "llm": {"api_key": "test", "base_url": "http://test", "model": "test"},
    })
    with Session(engine) as session:
        for number in (1, 2):
            session.add(Character(id=number, name=f"角色 {number}", persona=f"独立设定 {number}"))
            session.add(CharacterAutonomy(character_id=number, enabled=True))
        session.commit()

    root = "/api/characters/1/autonomy"
    api_client.put(root + "/creative", json={"enabled": True}).raise_for_status()
    captured = []
    turns = iter([
        {"action": "write", "title": "窗边", "purpose": "试短句", "content": "第一稿", "reflection": "想写三句"},
        {"action": "write", "title": "窗边", "purpose": "试短句", "content": "第二稿", "reflection": "删掉末尾解释"},
        {"action": "publish", "reflection": "结尾留白更合适"},
        {"action": "publish", "reflection": "不能凭空完成"},
    ])

    async def model(config, messages, **kwargs):
        captured.append(json.loads(messages[-1]["content"]))
        return next(turns)

    monkeypatch.setattr(creative_work.llm, "complete_json", model)
    asyncio.run(creative_work.run_one(engine, lambda: clock))
    asyncio.run(creative_work.run_one(engine, lambda: clock))
    assert len(captured) == 1
    initial = api_client.get(root).json()["creative"]
    assert initial["draft"]["revision"] == 1
    assert "token" not in initial
    restarted = create_engine(str(engine.url))
    try:
        for _ in range(3):
            clock += creative_work._INTERVAL
            asyncio.run(creative_work.run_one(restarted, lambda: clock))
    finally:
        restarted.dispose()
    state = api_client.get(root).json()
    assert state["creative"]["works"][0]["content"] == "第二稿"
    assert state["creative"]["works"][0]["revision"] == 2
    assert state["creative"]["works"][0]["lesson"] == "结尾留白更合适"
    assert state["creative"]["status"] == "retry"
    assert captured[1]["draft"]["content"] == "第一稿"
    assert captured[-1]["previous_works"][0]["lesson"] == "结尾留白更合适"
    assert all(entry["character"]["persona"] == "独立设定 1" for entry in captured)
    assert "creative" not in api_client.get("/api/characters/2/autonomy").json()


def test_revocation_during_model_call_prevents_work_from_being_saved(api_client, monkeypatch):
    engine = api_client.engine
    monkeypatch.setattr(creative_work.settings_store, "get_all", lambda session: {
        "llm": {"api_key": "test", "base_url": "http://test", "model": "test"},
    })
    with Session(engine) as session:
        session.add(Character(id=1, name="小可"))
        session.add(CharacterAutonomy(character_id=1, enabled=True))
        session.commit()
    root = "/api/characters/1/autonomy"
    api_client.put(root + "/creative", json={"enabled": True}).raise_for_status()

    async def model(config, messages, **kwargs):
        api_client.put(root + "/creative", json={"enabled": False}).raise_for_status()
        return {"action": "write", "title": "不应保存", "purpose": "试写", "content": "数据", "reflection": "草稿"}

    monkeypatch.setattr(creative_work.llm, "complete_json", model)
    asyncio.run(creative_work.run_one(engine, lambda: 1000))
    data = api_client.get(root).json()
    assert data["creative_enabled"] is False
    assert data["creative"]["status"] == "paused"
    assert "draft" not in data["creative"]
