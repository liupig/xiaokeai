import asyncio
import json
from datetime import datetime

from sqlmodel import Session

from app.models import Character, CharacterAutonomy
from app.modules.character_life import creative_work


def test_learning_uses_only_owned_evidence_and_respects_correction_and_deletion(api_client, monkeypatch):
    engine = api_client.engine
    with Session(engine) as session:
        for cid in (1, 2):
            session.add(Character(id=cid, name=f"Character {cid}"))
            state = {"creative_enabled": cid == 1, "creative": {"works": [{
                "id": f"work-{cid}", "title": f"Story {cid}", "content": f"Saved ending {cid}",
                "finished_at": 1000, "purpose": "Test prose", "lesson": "A short ending",
            }]}, "stage_history": [{"id": "failed", "activity": "think", "outcome": "failed", "at": 2000}]}
            session.add(CharacterAutonomy(character_id=cid, enabled=True, state=json.dumps(state)))
        session.commit()
    monkeypatch.setattr(creative_work.settings_store, "get_all", lambda _: {
        "llm": {"api_key": "test", "base_url": "http://test", "model": "test"},
    })
    path = "/api/characters/1/autonomy"
    clock = int(datetime(2026, 12, 8, 9).timestamp())
    offered = []
    selected = "work-2"

    async def model(_, messages, **kwargs):
        offered.append(json.loads(messages[-1]["content"]))
        return {"action": "learn", "reflection": "Study the ending.",
                "learning": {"source_kind": "work", "source_id": selected, "lesson": "Use fewer words."}}

    monkeypatch.setattr(creative_work.llm, "complete_json", model)

    def advance():
        asyncio.run(creative_work.run_one(engine, lambda: clock))
        return api_client.get(path).json()["creative"]

    assert advance()["status"] == "retry"
    assert {item["id"] for item in offered[0]["learning_sources"]} == {"work-1"}
    assert not offered[0]["saved_knowledge"]
    assert "Saved ending 2" not in json.dumps(offered[0])
    clock += 3600
    selected = "work-1"
    knowledge = advance()["knowledge"][0]
    assert knowledge["source"]["excerpt"] == "Saved ending 1"
    endpoint = path + "/knowledge/" + knowledge["id"]
    assert api_client.put(endpoint.replace("/1/", "/2/"), json={"text": "Unrelated"}).status_code == 404
    corrected = api_client.put(endpoint, json={"text": "Keep the wording precise."}).json()["creative"]
    assert corrected["knowledge"][0]["source"] == knowledge["source"]
    clock += 6 * 3600
    assert len(advance()["knowledge"]) == 1
    assert offered[-1]["saved_knowledge"][0]["lesson"] == "Keep the wording precise."
    assert offered[-1]["learning_sources"] == []
    assert api_client.delete(endpoint).json()["creative"]["knowledge"] == []
    clock += 24 * 3600
    state = advance()
    assert state["knowledge"] == [] and state["works"][0]["id"] == "work-1"
    assert not offered[-1]["saved_knowledge"] and not offered[-1]["learning_sources"]
