import json
from datetime import datetime, timedelta

from sqlmodel import Session, create_engine

from app.models import Character, CharacterAutonomy
from app.modules.character_life import autonomy
from app.modules.character_life.personal_projects import advance_personal_projects


def test_projects_are_character_owned_and_resume_without_replaying_missed_days(api_client, monkeypatch):
    monkeypatch.setattr(autonomy, "engine", api_client.engine)
    start = datetime(2026, 12, 8, 10)
    clock = int(start.timestamp())
    monkeypatch.setattr(autonomy, "now_seconds", lambda: clock)
    with Session(api_client.engine) as session:
        for character in (Character(id=1, name="小可", persona="喜欢音乐、吉他，也在试着作曲。"),
                          Character(id=2, name="青晓", personality="热爱写作，常构思小说和诗歌。")):
            state = {}
            advance_personal_projects(state, character, "2026-12-08")
            session.add(character)
            session.add(CharacterAutonomy(character_id=character.id, enabled=True, state=json.dumps(state)))
        session.commit()

    def tick(offset):
        nonlocal clock
        clock = int((start + timedelta(days=offset)).timestamp())
        autonomy.tick(clock)

    def life(cid):
        return api_client.get(f"/api/characters/{cid}/autonomy").json()["personal_life"]

    tick(0)
    tick(0)
    assert [item["kind"] for item in life(1)["project"]["chapters"]] == ["began"]
    assert life(1)["project"]["topic"] == "sound"
    assert life(2)["project"]["topic"] == "writing"
    api_client.put("/api/characters/2/autonomy", json={"enabled": False}).raise_for_status()
    resumed = create_engine(str(api_client.engine.url))
    monkeypatch.setattr(autonomy, "engine", resumed)
    try:
        for day in (1, 2, 3, 5):
            tick(day)
        assert life(2)["project"]["started_on"] == "2026-12-08"
        assert len(life(2)["project"]["chapters"]) == 1
        work = life(1)["works"][0]
        assert work["finished_on"] == "2026-12-11"
        assert work["chapters"][2]["chosen_method"] == work["artifact"]["method"]
        drafts = [chapter["draft"] for chapter in work["chapters"][1:3]]
        assert drafts[0]["notes"] != drafts[1]["notes"]
        assert all(sum(beats for _, beats in draft["notes"]) == 16 for draft in drafts)
        assert work["artifact"] in drafts
        assert work["artifact"]["texts"]["zh-CN"].startswith("四小节试谱")
        assert life(1)["project"]["builds_on_previous"] is True
        assert life(1)["project"]["first_method"] == work["artifact"]["method"]

        api_client.put("/api/characters/2/autonomy", json={"enabled": True}).raise_for_status()
        tick(5)
        chapters = life(2)["project"]["chapters"]
        assert [entry["day"] for entry in chapters] == ["2026-12-08", "2026-12-13"]
        api_client.post("/api/chat", json={"character_id": 2, "text": "你自己的项目后来怎么样了？"}).raise_for_status()
        messages = api_client.captured["messages"]
        context = [item["content"] for item in messages if "【角色自己的模拟创作项目】" in item["content"]]
        assert len(context) == 1 and '"id": "2:1"' in context[0]
        assert '"id": "1:1"' not in context[0]
        api_client.post("/api/chat", json={"character_id": 2, "text": "帮我看看这道代数题。"}).raise_for_status()
        assert all("【角色自己的模拟创作项目】" not in item["content"] for item in api_client.captured["messages"])
    finally:
        resumed.dispose()


def test_a_stalled_first_draft_changes_the_work_when_the_second_experiment_wins():
    character = Character(id=1, name="小可", persona="喜欢跳舞")
    state = {"energy": 0, "curiosity": 0, "preferences": {}, "personal_life": {"lessons": {
        "movement": "momentum",
    }}}
    for day in range(8, 12):
        advance_personal_projects(state, character, f"2026-12-{day:02}")
    work = state["personal_life"]["works"][0]
    assert [chapter["kind"] for chapter in work["chapters"]] == ["began", "stalled", "revision", "finished"]
    assert work["artifact"]["method"] == "space"
    assert state["personal_life"]["lessons"]["movement"] == "space"
