import asyncio
import json
from datetime import datetime

from sqlmodel import Session

from app.models import Character, CharacterAutonomy
from app.modules.character_life import autonomy, creative_work


def test_saved_quiet_hours_gate_invites_and_are_isolated(api_client, monkeypatch):
    clock = int(datetime(2026, 12, 8, 12).timestamp())
    monkeypatch.setattr(autonomy, "now_seconds", lambda: clock)
    with Session(api_client.engine) as session:
        for cid in (1, 2):
            session.add(Character(id=cid, name=f"角色 {cid}"))
            session.add(CharacterAutonomy(character_id=cid, enabled=True, state=json.dumps({
                "invite_allowed": True,
                "personal_life": {"works": [{"id": "work", "finished_on": "2026-12-08",
                                              "artifact": {"texts": {"en": "A work"}}}]},
            })))
        session.commit()
    first = "/api/characters/1/autonomy"
    second = "/api/characters/2/autonomy"
    policy = {"quiet_start": 11, "quiet_end": 13, "daily_model_limit": 2}
    response = api_client.put(first + "/policy", json=policy)
    assert response.json()["policy"] == policy
    assert api_client.put(first + "/policy", json={**policy, "quiet_end": 11}).status_code == 422
    assert api_client.put(first + "/policy", json={**policy, "daily_model_limit": 5}).status_code == 422
    assert api_client.post(first + "/invitation/check").json()["invitation"] is None
    assert api_client.post(second + "/invitation/check").json()["invitation"] is not None
    clock += 3600
    assert api_client.post(first + "/invitation/check").json()["invitation"] is not None


def test_worker_respects_zero_budget_and_per_role_limits(api_client, monkeypatch):
    clock = int(datetime(2026, 12, 8, 8).timestamp())
    with Session(api_client.engine) as session:
        for cid in (1, 2):
            session.add(Character(id=cid, name=f"角色 {cid}"))
            session.add(CharacterAutonomy(character_id=cid, enabled=True, state='{"creative_enabled":true}'))
        session.commit()
    for cid, limit in ((1, 0), (2, 1)):
        api_client.put(f"/api/characters/{cid}/autonomy/policy", json={
            "quiet_start": 22, "quiet_end": 8, "daily_model_limit": limit,
        }).raise_for_status()
    monkeypatch.setattr(creative_work.settings_store, "get_all", lambda _: {
        "llm": {"api_key": "test", "base_url": "http://test", "model": "test"},
    })
    calls = []

    async def model(_, messages, **kwargs):
        calls.append(json.loads(messages[1]["content"])["character"]["name"])
        return {"action": "wait", "reflection": "今天先停一停。"}

    monkeypatch.setattr(creative_work.llm, "complete_json", model)
    asyncio.run(creative_work.run_one(api_client.engine, lambda: clock))
    asyncio.run(creative_work.run_one(api_client.engine, lambda: clock + 6 * 3600))
    assert calls == ["角色 2"]
    asyncio.run(creative_work.run_one(api_client.engine, lambda: clock + 24 * 3600))
    assert calls == ["角色 2", "角色 2"]
