import json
from datetime import datetime, timedelta

from sqlmodel import Session, create_engine

from app.models import Character, CharacterAutonomy
from app.modules.character_life import autonomy
from app.modules.character_life.autonomy_goals import apply_activity, begin_or_resume


def test_goal_counts_unique_simulation_evidence_only():
    goal = begin_or_resume(None, "2026-12-07")
    event = {"id": "one", "activity": "practice", "source": "simulation", "at": 1}
    apply_activity(goal, "2026-12-07", event)
    apply_activity(goal, "2026-12-07", event)
    apply_activity(goal, "2026-12-07", {**event, "id": "stage", "source": "stage"})
    apply_activity(goal, "2026-12-06", {**event, "id": "old"})
    assert goal["practice_today"] == 1
    assert goal["evidence"] == []


def test_goal_survives_pause_restart_and_waits_for_day_30(api_client, monkeypatch):
    with Session(api_client.engine) as session:
        session.add(Character(id=1, name="目标角色"))
        session.add(CharacterAutonomy(character_id=1, enabled=True, state=json.dumps({
            "goal_progress": 12,
        })))
        session.commit()
    monkeypatch.setattr(autonomy, "engine", api_client.engine)
    start = datetime(2026, 12, 7, 9)
    url = "/api/characters/1/autonomy"

    def practice(day, step=0):
        now = int((start + timedelta(days=day, minutes=5 * step)).timestamp())
        with Session(autonomy.engine) as session:
            row = session.get(CharacterAutonomy, 1)
            state = json.loads(row.state)
            row.state = json.dumps({**state, "energy": 95, "curiosity": 100})
            session.commit()
        autonomy.tick(now)
        autonomy.tick(now)

    for day in range(5):
        for step in range(4):
            practice(day, step)
    paused = api_client.put(url, json={"enabled": False}).json()["long_goal"]
    assert len(paused["evidence"]) == 5
    practice(5)
    assert api_client.get(url).json()["long_goal"] == paused

    restarted_engine = create_engine(str(api_client.engine.url))
    monkeypatch.setattr(autonomy, "engine", restarted_engine)
    with restarted_engine.connect() as connection:
        reopened = connection.exec_driver_sql(
            "SELECT state FROM character_autonomy WHERE character_id=1"
        ).scalar_one()
    assert json.loads(reopened)["long_goal"] == paused
    api_client.put(url, json={"enabled": True}).raise_for_status()
    for day in range(7, 22):
        for step in range(3):
            practice(day, step)
    goal = api_client.get(url).json()["long_goal"]
    assert goal["status"] == "active"
    assert goal["adjustments"][0]["skipped_days"] == 2
    assert [entry["days"] for entry in goal["milestones"]] == [5, 10, 15, 20]
    assert len({entry["event_id"] for entry in goal["evidence"]}) == 20
    assert len({entry["day"] for entry in goal["evidence"]}) == 20

    practice(29)
    final = api_client.get(url).json()["long_goal"]
    assert final["status"] == "completed"
    assert final["completed_on"] == final["earliest_completion"] == "2027-01-05"
    assert final["evidence"] == goal["evidence"]
    practice(30)
    assert api_client.get(url).json()["long_goal"] == final
