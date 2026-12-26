import asyncio
import json
from datetime import datetime
from uuid import uuid4

from sqlmodel import Session, create_engine

from app.models import Character, CharacterAutonomy
from app.modules.character_life import autonomy, creative_work


def test_goal_replans_and_finishes_only_on_committed_evidence(api_client, monkeypatch):
    engine = api_client.engine
    with Session(engine) as session:
        session.add(Character(id=1, name="Writer"))
        session.add(CharacterAutonomy(character_id=1, enabled=True, state='{"creative_enabled":true}'))
        session.commit()
    monkeypatch.setattr(creative_work.settings_store, "get_all", lambda _: {
        "llm": {"api_key": "test", "base_url": "http://test", "model": "test"},
    })
    root = "/api/characters/1/autonomy"
    clock = int(datetime(2026, 12, 8, 9).timestamp())
    plan = {"title": "A short story", "motivation": "Experiment with a quieter ending", "target_days": 10,
            "milestones": [{"title": "First draft", "evidence_type": "draft"},
                           {"title": "Finish", "evidence_type": "publication"}]}
    write = {"action": "write", "title": "Window", "purpose": "A quieter ending",
             "content": "The first version", "reflection": "I want a simpler ending."}
    turns = iter([
        {"action": "plan", "goal": plan, "reflection": "Try prose first."},
        write,
        {"action": "replan", "goal": {**plan, "target_days": 12, "milestones": [
            {"title": "Edit the ending", "evidence_type": "revision"}, plan["milestones"][1],
        ]}, "reflection": "The first version needs a rewrite.", "next_hours": 12},
        write,
        {**write, "content": "The second version"},
        {"action": "publish", "reflection": "The new ending holds up."},
        {"action": "wait", "reflection": "Consider the finished story before starting another."},
    ])
    seen = []

    async def respond(_, messages, **kwargs):
        seen.append(json.loads(messages[-1]["content"]))
        return next(turns)

    monkeypatch.setattr(creative_work.llm, "complete_json", respond)

    def turn(database=engine):
        asyncio.run(creative_work.run_one(database, lambda: clock))
        return api_client.get(root).json()["creative"]

    initial = turn()
    assert all("evidence" not in step for step in initial["goal"]["milestones"])
    clock += 6 * 3600
    draft = turn()
    first = draft["goal"]["milestones"][0]["evidence"]
    assert first["document_id"] == draft["draft"]["id"]
    clock += 6 * 3600
    resumed = create_engine(str(engine.url))
    try:
        revised = turn(resumed)
        assert revised["next_at"] == clock + 12 * 3600
        assert revised["goal"]["milestones"][0]["evidence"] == first
        assert revised["goal"]["adjustments"][0]["previous_remaining"] == ["Finish"]
        clock += 12 * 3600
        duplicate = turn(resumed)
        assert duplicate["status"] == "retry"
        assert "evidence" not in duplicate["goal"]["milestones"][1]
        clock += 3600
        changed = turn(resumed)
        assert changed["goal"]["milestones"][1]["evidence"]["revision"] == 2
        clock += 6 * 3600
        done = turn(resumed)
    finally:
        resumed.dispose()
    assert done["goal"]["status"] == "completed"
    assert done["goal"]["milestones"][2]["evidence"]["document_id"] == done["works"][0]["id"]
    assert [step["evidence"]["kind"] for step in done["goal"]["milestones"]] == ["draft", "revision", "publication"]
    memory = api_client.get(root).json()["biography"][0]
    assert memory["source"] == "creative" and memory["id"] == done["works"][0]["id"]
    assert seen[-1]["goal"]["status"] == "active"
    clock += 24 * 3600
    turn()
    assert seen[-1]["last_completed_goal"] == done["goal"]


def test_model_stage_tool_advances_goal_only_on_successful_playback(api_client, monkeypatch):
    engine = api_client.engine
    clock = int(datetime(2026, 12, 8, 9).timestamp())
    monkeypatch.setattr(autonomy, "now_seconds", lambda: clock)
    monkeypatch.setattr(creative_work.settings_store, "get_all", lambda _: {
        "llm": {"api_key": "test", "base_url": "http://test", "model": "test"},
    })
    with Session(engine) as session:
        session.add(Character(id=1, name="Mover"))
        session.add(CharacterAutonomy(character_id=1, enabled=True, state='{"creative_enabled":true}'))
        session.commit()
    root = "/api/characters/1/autonomy"
    api_client.put(root + "/stage", json={"enabled": True}).raise_for_status()
    window = str(uuid4())
    turns = iter([
        {"action": "plan", "goal": {"title": "Warm up", "motivation": "Try a slow movement",
                                    "target_days": 2, "milestones": [
                                        {"title": "Play the movement", "evidence_type": "stage_playback"},
                                    ]}, "reflection": "Start with one movement."},
        {"action": "perform", "stage_action": "stretch", "reflection": "Start with a stretch."},
        {"action": "perform", "stage_action": "stretch", "reflection": "Try again after the failure."},
    ])

    async def respond(_, messages, **kwargs):
        reply = next(turns)
        if reply["action"] == "perform":
            assert json.loads(messages[-1]["content"])["available_stage_actions"] == ["stretch"]
        return reply

    monkeypatch.setattr(creative_work.llm, "complete_json", respond)
    asyncio.run(creative_work.run_one(engine, lambda: clock))
    for sequence, outcome in enumerate(("failed", "completed"), 1):
        clock += 6 * 3600
        api_client.put(root + "/stage/context", json={
            "source": window, "sequence": sequence, "kind": "idle",
            "motion_paths": ["motions/companion-daily/Arm_Stretching.vmd"],
        }).raise_for_status()
        asyncio.run(creative_work.run_one(engine, lambda: clock))
        assert api_client.get(root).json()["creative"]["goal"]["status"] == "active"
        claim = api_client.post(root + "/stage/claim").json()["action"]
        assert claim["activity"] == "stretch"
        api_client.put(root + f"/stage/{claim['id']}/result", json={"outcome": outcome}).raise_for_status()
    result = api_client.get(root).json()["creative"]
    assert result["goal"]["status"] == "completed"
    assert result["goal"]["milestones"][0]["evidence"]["receipt_id"] == claim["id"]
    assert result["activity"][0]["outcome"] == "completed"
