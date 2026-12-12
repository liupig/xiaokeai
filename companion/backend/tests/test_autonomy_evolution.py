import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from uuid import uuid4

from sqlmodel import Session, create_engine

from app.models import Character, CharacterAutonomy, MemoryEpisode
from app.modules.character_life import autonomy


def configure(api_client, monkeypatch, current_time):
    monkeypatch.setattr(autonomy, "engine", api_client.engine)
    monkeypatch.setattr(autonomy, "now_seconds", current_time)
    with Session(api_client.engine) as session:
        for cid in (1, 2, 3):
            session.add(Character(id=cid, name=f"角色{cid}", persona=f"Identity {cid}"))
            session.add(CharacterAutonomy(character_id=cid, enabled=True))
        session.commit()


def base(cid):
    return f"/api/characters/{cid}/autonomy"


def test_biography_links_existing_sources_and_preserves_role_isolation(api_client, monkeypatch):
    configure(api_client, monkeypatch, lambda: 1000)
    with Session(api_client.engine) as session:
        session.add(MemoryEpisode(id=17, character_id=1, summary="Private summary that stays in memory"))
        session.commit()
    path = base(1) + "/biography"
    entry = api_client.post(path, json={"text": "private note"}).json()["biography"][0]
    assert entry["source"] == "user_note"
    assert api_client.post(base(2) + "/biography/episode/17").status_code == 404
    api_client.post(path + "/episode/17").raise_for_status()
    records = api_client.post(path + "/episode/17").json()["biography"]
    assert len(records) == 2 and records[0]["source"] == "conversation"
    assert "Private summary" not in json.dumps(records)
    linked = path + "/episode:17"
    corrected = api_client.put(linked, json={"text": "Clarified by the user"}).json()["biography"][0]
    assert corrected["source"] == "conversation" and corrected["correction"] == "Clarified by the user"
    assert api_client.put(base(2) + "/biography/episode:17", json={"text": "changed"}).status_code == 404
    assert api_client.delete(linked).json()["biography"] == [entry]
    with Session(api_client.engine) as session:
        assert session.get(MemoryEpisode, 17).summary.startswith("Private summary")


def test_world_learning_and_rollback_use_terminal_stage_evidence(api_client, monkeypatch):
    clock = 1000
    configure(api_client, monkeypatch, lambda: clock)
    url = base(1)
    first, second = str(uuid4()), str(uuid4())
    path = "motions/companion-daily/Looking_Around.vmd"

    def observe(source, sequence, paths):
        return api_client.put(url + "/stage/context", json={
            "source": source, "sequence": sequence, "kind": "idle", "motion_paths": paths,
        })

    api_client.put(url + "/stage", json={"enabled": True}).raise_for_status()
    observe(first, 1, [path]).raise_for_status()
    observe(second, 1, ["motions/unknown.vmd"]).raise_for_status()
    assert api_client.get(url).json()["world"]["status"] == "conflict"
    autonomy.tick(clock)
    snapshot = api_client.get(url).json()
    assert snapshot["history"][0]["decision"]["stage_constraint"] == "capability"
    assert snapshot["stage_candidate"] is None
    clock += 25
    assert api_client.get(url).json()["world"]["status"] == "unknown"

    clock += 300
    with Session(api_client.engine) as session:
        row = session.get(CharacterAutonomy, 1)
        state = json.loads(row.state)
        row.state = json.dumps({**state, "energy": 90, "curiosity": 100})
        session.commit()
    observe(first, 2, [path]).raise_for_status()
    autonomy.tick(clock)
    claim = api_client.post(url + "/stage/claim", params={"activity": "look"}).json()["action"]
    assert claim
    result = f"{url}/stage/{claim['id']}/result"
    api_client.put(result, json={"outcome": "failed"}).raise_for_status()
    api_client.put(result, json={"outcome": "completed"}).raise_for_status()
    changed = api_client.get(url).json()
    assert changed["stage_skills"]["look"]["readiness"] == -2
    assert changed["stage_skills"]["look"]["samples"] == 1
    assert changed["biography"][0]["source"] == "stage"
    assert changed["stage_retry_at"] == clock + 3600 + 120
    request = {"kind": "skill", "activity": "look", "evidence_id": claim["id"]}
    rolled = api_client.post(url + "/rollback", json=request).json()
    assert rolled["stage_skills"]["look"]["readiness"] == 0
    assert rolled["stage_retry_at"] == clock + 3600
    assert api_client.post(url + "/rollback", json=request).status_code == 409
    api_client.put(url + "/stage", json={"enabled": False}).raise_for_status()
    api_client.put(url + "/stage", json={"enabled": True}).raise_for_status()
    assert api_client.get(url).json()["world"]["status"] == "unknown"


def test_personality_bias_has_evidence_and_rollback_restores_policy(api_client, monkeypatch):
    start = datetime(2026, 12, 7, 10)
    clock = int(start.timestamp())
    configure(api_client, monkeypatch, lambda: clock)
    for day in range(3):
        for turn in range(3):
            clock = int((start + timedelta(days=day, minutes=turn * 5)).timestamp())
            with Session(api_client.engine) as session:
                row = session.get(CharacterAutonomy, 1)
                row.state = json.dumps({**json.loads(row.state), "energy": 90, "curiosity": 100})
                session.commit()
            autonomy.tick(clock)
    state = api_client.get(base(1)).json()
    trait = state["personality_evolution"]
    assert trait["practice_bias"] == 1 and len(trait["history"][0]["evidence"]) == 3
    body = {"kind": "personality", "evidence_id": trait["history"][0]["id"]}
    response = api_client.post(base(1) + "/rollback", json=body)
    assert response.json()["personality_evolution"]["practice_bias"] == 0
    assert api_client.post(base(1) + "/rollback", json=body).status_code == 409
    assert api_client.get("/api/characters").json()[0]["persona"] == "Identity 1"
    assert "personality_evolution" not in api_client.get(base(3)).json()


def test_collaboration_is_bounded_isolated_and_restartable(api_client, monkeypatch):
    clock = 1000
    configure(api_client, monkeypatch, lambda: clock)
    api_client.post(base(1) + "/biography", json={"text": "PRIVATE SECRET"}).raise_for_status()
    url = base(1) + "/collaborations"
    body = {"partner_id": 2, "authorize_both": True}
    assert api_client.post(url, json={**body, "authorize_both": False}).status_code == 422
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: api_client.post(url, json=body), range(2)))
    assert sorted(response.status_code for response in results) == [200, 409]
    item = next(response.json() for response in results if response.is_success)
    autonomy.tick(clock)
    clock += 60
    restarted = create_engine(str(api_client.engine.url))
    monkeypatch.setattr(autonomy, "engine", restarted)
    for offset in (0, 0, 60, 900):
        autonomy.tick(clock + offset)
    restarted.dispose()
    results = api_client.get(base(2) + "/collaborations").json()
    assert results[0]["status"] == "completed"
    assert [event["actor_id"] for event in results[0]["events"]] == [1, 2, 1]
    assert "PRIVATE SECRET" not in json.dumps(results)
    assert api_client.get(base(3) + "/collaborations").json() == []
    assert api_client.delete(base(3) + "/collaborations/" + item["id"]).status_code == 404
    clock += 86400
    api_client.post(url, json=body).raise_for_status()
    api_client.put(base(2), json={"enabled": False}).raise_for_status()
    assert api_client.get(url).json()[0]["status"] == "cancelled"
    clock += 86400
    api_client.put(base(2), json={"enabled": True}).raise_for_status()
    api_client.post(url, json=body).raise_for_status()
    autonomy.tick(clock + 600)
    expired = api_client.get(url).json()[0]
    assert expired["status"] == "expired" and expired["events"] == []
    api_client.delete("/api/characters/1").raise_for_status()
    assert api_client.get(base(2) + "/collaborations").json() == []


def test_ninety_day_accelerated_life_has_bounded_evidence_and_stable_goal():
    start = datetime(2026, 12, 7)
    state = {}
    for step in range(90 * 288):
        now = int((start + timedelta(minutes=5 * step)).timestamp())
        state = autonomy.advance(state, now)
        if step == 30 * 288 - 1:
            assert state["long_goal"]["completed_on"] == "2027-01-05"
        if step % 288 == 0:
            state = json.loads(json.dumps(state))
    assert len(state["long_goal"]["evidence"]) == 20
    assert len(state["biography"]) <= 60
    assert 0 < state["personality_evolution"]["practice_bias"] <= 4
    assert len(state["history"]) == 20
    assert len(json.dumps(state)) < 64_000
