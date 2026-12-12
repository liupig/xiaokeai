from concurrent.futures import ThreadPoolExecutor
import json

from sqlmodel import Session

from app.models import Character, CharacterAutonomy
from app.modules.character_life import autonomy


def test_background_autonomy_is_opt_in_persistent_and_bounded(api_client, monkeypatch):
    monkeypatch.setattr(autonomy, "engine", api_client.engine)
    with Session(api_client.engine) as session:
        character = Character(name="小可")
        other = Character(name="另一位角色")
        session.add_all([character, other])
        session.commit()
        char_id, other_id = character.id, other.id

    base = f"/api/characters/{char_id}"
    url = f"{base}/autonomy"
    assert api_client.get(url).json()["enabled"] is False
    autonomy.tick(1000)
    assert api_client.put(url, json={"enabled": True}).json()["enabled"] is True

    autonomy.tick(1000)
    state = api_client.get(url).json()
    assert state["goal_progress"] == 1
    assert state["history"][0]["source"] == "simulation"
    assert state["preferences"]["practice"] == 1
    autonomy.tick(1000)
    assert api_client.get(url).json() == state
    assert api_client.get(f"/api/characters/{other_id}/autonomy").json()["enabled"] is False

    assert api_client.put(url, json={"enabled": False}).json()["enabled"] is False
    autonomy.tick(10_000)
    assert api_client.get(url).json()["history"] == state["history"]
    assert api_client.put(url, json={"enabled": True}).json()["enabled"] is True
    autonomy.tick(10_000)
    assert len(api_client.get(url).json()["history"]) == 2

    for now in range(10_300, 40_000, 300):
        autonomy.tick(now)
    state = api_client.get(url).json()
    assert state["goal_progress"] == state["goal_target"]
    assert len(state["history"]) == 20
    assert all(-8 <= weight <= 8 for weight in state["preferences"].values())

    assert api_client.delete(base).is_success
    assert api_client.put(url, json={"enabled": True}).status_code == 404
    with Session(api_client.engine) as session:
        assert session.get(CharacterAutonomy, char_id) is None



def test_stage_claim_is_exclusive_and_records_terminal_result(api_client, monkeypatch):
    monkeypatch.setattr(autonomy, "engine", api_client.engine)
    clock = 1000
    monkeypatch.setattr(autonomy, "now_seconds", lambda: clock)
    with Session(api_client.engine) as session:
        character = Character(name="小可")
        session.add(character)
        session.commit()
        char_id = character.id
    url = f"/api/characters/{char_id}/autonomy"
    stage = f"{url}/stage"
    claim = f"{stage}/claim"

    assert api_client.put(stage, json={"enabled": True}).status_code == 409
    api_client.put(url, json={"enabled": True}).raise_for_status()
    assert api_client.post(claim).json() == {"action": None}
    api_client.put(stage, json={"enabled": True}).raise_for_status()

    def schedule_rest(now):
        with Session(api_client.engine) as session:
            row = session.get(CharacterAutonomy, char_id)
            state = json.loads(row.state)
            row.state = json.dumps({**state, "energy": 5})
            row.due_at = now
            session.commit()
        autonomy.tick(now)

    schedule_rest(clock)
    assert api_client.get(url).json()["stage_ready"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        actions = list(pool.map(lambda _: api_client.post(claim).json()["action"], range(2)))
    [action] = [item for item in actions if item]
    assert action["activity"] == "stretch"
    assert not api_client.get(url).json()["stage_ready"]
    assert api_client.get(url).json()["stage_active"]
    result = f"{stage}/{action['id']}/result"
    assert api_client.put(result, json={"outcome": "completed"}).json() == {"outcome": "completed"}
    assert api_client.put(result, json={"outcome": "failed"}).json() == {"outcome": "completed"}
    [event] = api_client.get(url).json()["stage_history"]
    assert event["source"] == "stage" and event["outcome"] == "completed"

    clock += 300
    schedule_rest(clock)
    assert api_client.post(claim).json() == {"action": None}
    clock += 600
    schedule_rest(clock)
    action = api_client.post(claim).json()["action"]
    assert action
    clock += action["lease_seconds"]
    assert api_client.post(claim).json() == {"action": None}
    result = f"{stage}/{action['id']}/result"
    assert api_client.put(result, json={"outcome": "completed"}).json() == {"outcome": "expired"}

    clock += 1800
    schedule_rest(clock)
    action = api_client.post(claim).json()["action"]
    assert action
    api_client.put(url, json={"enabled": False}).raise_for_status()
    api_client.put(url, json={"enabled": True}).raise_for_status()
    assert api_client.post(claim).json() == {"action": None}
    assert not api_client.get(url).json()["stage_active"]
    result = f"{stage}/{action['id']}/result"
    assert api_client.put(result, json={"outcome": "completed"}).json() == {"outcome": "interrupted"}

    clock += 1800
    schedule_rest(clock)
    assert api_client.get(url).json()["stage_ready"]
    api_client.put(stage, json={"enabled": False}).raise_for_status()
    assert api_client.post(claim).json() == {"action": None}

def test_registered_actions_bind_claim_to_candidate_and_keep_old_offers_readable(api_client, monkeypatch):
    monkeypatch.setattr(autonomy, "engine", api_client.engine)
    monkeypatch.setattr(autonomy, "now_seconds", lambda: 1000)
    with Session(api_client.engine) as session:
        for char_id, energy, curiosity, last in [(1, 70, 80, None), (2, 65, 30, "rest"), (3, 5, 0, None)]:
            session.add(Character(id=char_id, name=f"角色 {char_id}"))
            state = {
                "stage_allowed": True, "energy": energy, "curiosity": curiosity,
                "history": [{"activity": last}] if last else [],
            }
            if char_id == 3:
                state["stage_offer"] = {"id": "legacy", "claimed": False, "expires_at": 1050}
            session.add(CharacterAutonomy(character_id=char_id, enabled=True, state=json.dumps(state)))
        session.commit()

    autonomy.tick(1000)
    for char_id, activity in [(1, "look"), (2, "think"), (3, "stretch")]:
        url = f"/api/characters/{char_id}/autonomy"
        stage = f"{url}/stage"
        candidate = api_client.get(url).json()["stage_candidate"]
        assert candidate["activity"] == activity
        assert candidate["capability"] == "vmd"
        assert candidate["asset_path"].endswith(".vmd")
        assert api_client.post(f"{stage}/claim?activity=other").json() == {"action": None}
        action = api_client.post(f"{stage}/claim", params={"activity": activity}).json()["action"]
        assert action["activity"] == activity
        result = f"{stage}/{action['id']}/result"
        assert api_client.put(result, json={"outcome": "completed"}).json() == {"outcome": "completed"}
        snapshot = api_client.get(url).json()
        assert snapshot["stage_history"][0]["activity"] == activity
        if char_id != 3:
            decision = snapshot["history"][0]
            assert snapshot["stage_history"][0]["decision_id"] == decision["id"]
            assert max(decision["decision"]["scores"], key=decision["decision"]["scores"].get) == decision["activity"]


def test_stage_context_blocks_claims_across_windows_and_ignores_stale_updates(api_client, monkeypatch):
    from uuid import uuid4

    monkeypatch.setattr(autonomy, "engine", api_client.engine)
    clock = 1000
    monkeypatch.setattr(autonomy, "now_seconds", lambda: clock)
    with Session(api_client.engine) as session:
        session.add(Character(id=1, name="小可"))
        session.add(Character(id=2, name="另一位角色"))
        session.add(CharacterAutonomy(character_id=1, enabled=True,
                                      state=json.dumps({"stage_allowed": True, "energy": 5})))
        session.add(CharacterAutonomy(character_id=2, enabled=True,
                                      state=json.dumps({"stage_allowed": True, "energy": 5})))
        session.commit()

    url = "/api/characters/1/autonomy"
    dialogue_window, stage_window = str(uuid4()), str(uuid4())

    def observe(source, sequence, kind):
        return api_client.put(f"{url}/stage/context", json={
            "source": source, "sequence": sequence, "kind": kind,
        }).json()["accepted"]

    assert observe(dialogue_window, 1, "dialogue")
    autonomy.tick(clock)
    current = api_client.get(url).json()
    assert current["history"][0]["decision"]["busy_sources"] == ["dialogue"]
    assert current["stage_candidate"] is None
    assert api_client.get("/api/characters/2/autonomy").json()["stage_ready"]
    assert not observe(dialogue_window, 1, "idle")
    assert observe(stage_window, 1, "stage")
    assert observe(dialogue_window, 2, "idle")
    assert not observe(dialogue_window, 1, "dialogue")
    autonomy.tick(clock)
    assert api_client.get(url).json()["history"] == current["history"]

    clock += 300
    autonomy.tick(clock)
    status = api_client.get(url).json()
    assert status["history"][0]["decision"]["busy_sources"] == []
    activity = status["stage_candidate"]["activity"]
    assert observe(stage_window, 2, "stage")
    claim = f"{url}/stage/claim"
    assert api_client.post(claim, params={"activity": activity}).json()["action"] is None
    assert observe(stage_window, 3, "idle")
    action = api_client.post(claim, params={"activity": activity}).json()["action"]
    assert action
    assert observe(dialogue_window, 3, "dialogue")
    result = f"{url}/stage/{action['id']}/result"
    assert api_client.put(result, json={"outcome": "completed"}).json() == {"outcome": "interrupted"}

def test_daily_plan_rolls_over_and_reflection_changes_next_decision_without_replay():
    from datetime import datetime

    sunday = int(datetime(2026, 12, 6, 23, 55).timestamp())
    monday = int(datetime(2026, 12, 7, 0, 0).timestamp())
    state = autonomy.advance({"energy": 90, "curiosity": 90, "stage_allowed": True}, sunday)
    assert state["plan"]["day"] == "2026-12-06"
    assert state["plan"]["daily_progress"] == state["plan"]["weekly_progress"] == 1
    old_action = state["stage_offer"]["id"]

    new = autonomy.advance(state, monday)
    assert new["daily_reflection"] == {
        "day": "2026-12-06", "practice_count": 1,
        "reason": "carry_practice", "source": "simulation",
    }
    assert new["plan"]["week"] == new["plan"]["day"] == "2026-12-07"
    assert new["plan"]["carry_practice"] is True
    assert new["plan"]["weekly_progress"] == new["plan"]["daily_progress"] <= 1
    assert new["stage_history"][0]["id"] == old_action
    assert new["stage_history"][0]["outcome"] == "expired"
    assert new["stage_history"][0]["retry_after"] == new["stage_retry_at"]
    assert "stage_offer" not in new

    same_day = autonomy.advance(new, monday + 300)
    assert same_day["daily_reflection"] == new["daily_reflection"]


def test_invitation_is_opt_in_daytime_idle_and_one_response_across_windows(api_client, monkeypatch):
    from datetime import datetime
    from uuid import uuid4

    clock = int(datetime(2026, 12, 7, 7, 59).timestamp())
    monkeypatch.setattr(autonomy, "now_seconds", lambda: clock)
    with Session(api_client.engine) as session:
        session.add(Character(id=1, name="小可"))
        session.add(CharacterAutonomy(character_id=1, enabled=True, state=json.dumps({
            "plan": {"day": "2026-12-07", "daily_progress": 3, "daily_target": 3},
        })))
        session.commit()
    url = "/api/characters/1/autonomy"
    check = f"{url}/invitation/check"
    settings = f"{url}/invitation"
    assert api_client.post(check).json() == {"invitation": None}
    api_client.put(settings, json={"enabled": True}).raise_for_status()
    assert api_client.post(check).json() == {"invitation": None}
    clock += 60
    source = str(uuid4())
    context = f"{url}/stage/context"
    api_client.put(context, json={"source": source, "sequence": 1, "kind": "dialogue"}).raise_for_status()
    assert api_client.post(check).json() == {"invitation": None}
    api_client.put(context, json={"source": source, "sequence": 2, "kind": "idle"}).raise_for_status()
    assert api_client.post(check).json() == {"invitation": None}
    with Session(api_client.engine) as session:
        row = session.get(CharacterAutonomy, 1)
        state = json.loads(row.state)
        state["personal_life"] = {"works": [{
            "id": "1:1", "finished_on": "2026-12-07", "artifact": {"texts": {"en": "Actual work"}},
        }]}
        row.state = json.dumps(state)
        session.commit()
    assert api_client.get(url).json()["invitation_due"]
    invitation = api_client.post(check).json()["invitation"]
    assert api_client.post(check).json()["invitation"] == invitation
    response_url = f"{settings}/{invitation['id']}"
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(
            lambda _: api_client.put(response_url, json={"response": "declined"}).json()["accepted"],
            range(2),
        ))
    assert sorted(responses) == [False, True]
    assert api_client.post(check).json() == {"invitation": None}
    assert api_client.get(url).json()["last_invite_result"]["response"] == "declined"

    clock = int(datetime(2026, 12, 8, 21, 59).timestamp())
    with Session(api_client.engine) as session:
        row = session.get(CharacterAutonomy, 1)
        state = json.loads(row.state)
        state["personal_life"]["works"][0].update(id="1:2", finished_on="2026-12-08")
        row.state = json.dumps(state)
        session.commit()
    invitation = api_client.post(check).json()["invitation"]
    clock += 60
    assert api_client.get(url).json()["invitation"] is None
    assert not api_client.put(f"{settings}/{invitation['id']}", json={"response": "accepted"}).json()["accepted"]
    api_client.put(settings, json={"enabled": False}).raise_for_status()
    assert api_client.get(url).json()["invitation"] is None
