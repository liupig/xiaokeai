"""Checks for the editable controls and their committed VMD exports."""
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import TARGET, build, export_pack  # noqa: E402
from final_pack import DANCE, V05_DIGEST, build as assemble_reviewed, checked, verify  # noqa: E402
from rig import pose_tracks, thin  # noqa: E402
from repertoire import SCORES  # noqa: E402
from lower import lower_body  # noqa: E402
from usage import ALONE, FAMILIES, HEARTS, QUIET  # noqa: E402


def selection_digest(rows):
    """Pin the selected takes independently of file order, descriptions and asset IDs."""
    keys = (f"{r['id']}:{r['edition']}:{r['sha256']}\n" for r in sorted(rows, key=lambda r: r["id"]))
    return hashlib.sha256("".join(keys).encode("ascii")).hexdigest()


def test_reviewed_pack_matches_active_library(tmp_path):
    manifest = assemble_reviewed(tmp_path)
    verify(tmp_path, manifest)
    verify(TARGET, manifest)
    assert len({m["sha256"] for m in manifest["motions"]}) == 264
    assert {m["id"] for m in manifest["motions"] if m["edition"] == 29} == {124,264}
    assert selection_digest(manifest["motions"]) == "6e02260a219a46bbe4b47fa9bf27088738dbac3f943a58a5c7cf087f6d2abf9f"


def test_installed_dances_match_final_selection():
    rows = checked(DANCE)["motions"]
    assert len(rows) == 34
    assert {m["id"] for m in rows if m["edition"] == 27} == {22}
    assert selection_digest(rows) == "8c936bce110daa5088ed4e28d40c4234878aac467cb0a6a6321575cedebbfb8f"
    assert all(m["author"] and m["reference"] for m in rows if m["group"] == "翻跳改编")


def test_v05_rebuild_matches_reference_digest(tmp_path):
    rows = build(tmp_path)
    raw = (tmp_path / "manifest.json").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(raw).hexdigest() == V05_DIGEST
    assert len({row["sha256"] for row in rows}) == len(rows)
    (tmp_path / "unlisted.vmd").write_bytes(b"skip")
    archive = tmp_path / "pack.zip"
    export_pack(tmp_path, archive, rows)
    with ZipFile(archive) as package:
        assert package.testzip() is None
        assert set(package.namelist()) == {
            f"{TARGET.name}/{name}" for name in ["manifest.json", *(r["file"] for r in rows)]
        }
    for row in rows:
        assert row["loop"] == (row["category"] == "idle")
        assert row["category"] in ("greet", "interact", "idle")
        assert 0 < row["previewFrame"] < row["lastFrame"]
        assert hashlib.sha256((tmp_path / row["file"]).read_bytes()).hexdigest() == row["sha256"]


def test_shared_rest_and_continuous_keys():
    _, rest = pose_tracks(SCORES[0])
    for score in SCORES:
        frames, tracks = pose_tracks(score)
        assert rest.keys() == tracks.keys()
        for bone, q in tracks.items():
            assert np.allclose(q[[0, -1]], rest[bone][0], atol=1.e-7), (score.title, bone)
            assert np.diff(frames[thin(q)]).min() >= 2
            # Limit angular change per two frames and catch accidental flips.
            r = Rotation.from_quat(q)
            assert np.degrees((r[1:] * r[:-1].inv()).magnitude()).max() < 30, (score.title, bone)


def test_greeting_and_fingers():
    wave = next(score for score in SCORES if score.title == "见面挥手")
    frames, tracks = pose_tracks(wave)

    def pose(bone):
        return Rotation.from_quat(tracks[bone])

    # In a 35-degree A-pose the palm normal points inward and down.
    arm = pose("上半身") * pose("上半身2") * pose("右肩") * pose("右腕")
    forearm = arm * pose("右ひじ")
    hand = forearm * pose("右手捩") * pose("右手首")
    held = (frames >= 22) & (frames <= 54)
    palm = hand.apply([.58, -.815, 0])
    axis = hand.apply([-.815, -.58, 0])
    assert palm[held, 2].min() > .65
    assert axis[held, 1].min() > .65
    assert np.ptp(axis[held, 0]) > .55
    assert pose("右人指２").magnitude()[held].max() < .09
    peace = next(score for score in SCORES if score.v_sign)
    frames, tracks = pose_tracks(peace)
    peak = frames == peace.peak
    for name in ["人", "中"]:
        assert pose("右" + name + "指２").magnitude()[peak] < .05
    for name in ["薬", "小"]:
        assert pose("右" + name + "指２").magnitude()[peak] > 1


def test_countdown_keeps_raised_fingers_open_between_beats():
    f, tracks = pose_tracks(SCORES[179])
    curls = {digit: Rotation.from_quat(tracks["右" + digit + "指２"]).magnitude()
             for digit in "人中薬小"}
    assert curls["人"][(f >= 26) & (f <= 86)].max() < .05
    for frame, expected in ((32, "人中薬"), (56, "人中"), (80, "人")):
        assert "".join(d for d in curls if curls[d][frame//2] < .05) == expected
        assert all(curls[d][frame//2] > 1 for d in curls if d not in expected)


def test_all_legacy_daily_scenarios_have_distinct_performances():
    rows = json.loads(Path(__file__).with_name("legacy.json").read_text(encoding="utf8"))
    assert len(rows) == len({r["path"] for r in rows}) == 172
    assert {r["index"] for r in rows} == set(range(1, 173))
    used = set()
    for row in rows:
        target = row["original"]
        if row["duplicateOf"]:
            first = rows[row["duplicateOf"] - 1]
            assert first["index"] < row["index"] and first["original"] == target
        if not target:
            assert row["mode"] in {"排除舞蹈", "仅校准"}
            continue
        assert SCORES[target-1].group == row["group"]
        if not row["duplicateOf"]:
            assert target not in used
            used.add(target)
    assert len(used) == 109
    assert len({s.group for s in SCORES}) >= 19
    assert len(SCORES) >= 208
    assert rows[166]["original"] == 194 and SCORES[193].intent == "clap"
    for index in [115, 116, 152, 153, 170, 171]:
        assert SCORES[rows[index-1]["original"]-1].intent == "sit"
    assert all(r["original"] is None or r["original"] <= 180
               for r in rows if r["mode"] == "仅关联通用意图")


def test_one_turn_settles_before_the_bow():
    s = SCORES[182]
    f = np.arange(0, s.end + 1, 2)
    tracks, _ = lower_body(s, f)
    angles = Rotation.from_quat(tracks["全ての親"]).as_rotvec()[:, 1]
    yaw = np.unwrap(angles)
    assert np.isclose(yaw[-1], 2*np.pi)
    assert np.allclose(yaw[f >= 100], 2*np.pi)
    assert np.diff(yaw).min() >= -1.e-6


def test_curated_sets_only_link_existing_daily_clips():
    data = json.loads((TARGET / "manifest.json").read_text(encoding="utf8"))
    assert data["version"] >= 4
    for selection in data["collections"].values():
        assert len(set(selection)) == len(selection)
        assert all(1 <= i <= len(SCORES) and SCORES[i-1].intent != "dance" for i in selection)
    assert set(data["collections"]["原库趣味重编"]).isdisjoint(data["collections"]["新点子"])
    assert all(SCORES[i-1].group in ("近景互动", "无声小剧场") for i in data["collections"]["新点子"])


def test_usage_and_variants_are_independent_of_loop_and_posture():
    data = json.loads((TARGET / "manifest.json").read_text(encoding="utf8"))
    rows = data["motions"]
    assert not QUIET & ALONE
    assert len(rows) == 264 and [r["id"] for r in rows] == list(range(1, 265))
    assert {r["id"] for r in rows if r["usage"] == "idle"} == QUIET | ALONE
    assert {r["id"] for r in rows if r["usage"] == "chat"} == set(range(1, 265)) - QUIET - ALONE
    assert all(r["usage"] == "idle" for r in rows if r["loop"])
    assert all(not r["props"] and not r["posture"] for r in rows if r["idleMode"] == "quiet")
    assert rows[90]["usage"] == "idle" and not rows[90]["loop"]
    assert rows[197]["usage"] == "chat" and rows[197]["posture"]
    assert len(HEARTS) == 26 and not set(HEARTS) & (QUIET | ALONE)
    members = [i for ids in FAMILIES.values() for i in ids]
    assert len(set(members)) == len(members) and all(1 <= i <= len(rows) for i in members)
    assert all(rows[i-1]["family"] == label for label, ids in FAMILIES.items() for i in ids)


def test_fingertip_heart_closes_index_base_and_frees_tip():
    # Avoid reading as a raised index finger when seen from the front.
    for score in SCORES:
        for side, shape, start, stop in score.shapes:
            if shape != "pinch":
                continue
            f, tracks = pose_tracks(score)
            held = (f >= start) & (f <= stop)
            for hand in {"R": "右", "L": "左", "B": "左右"}[side]:
                base = Rotation.from_quat(tracks[hand + "人指１"][held])
                tip = Rotation.from_quat(tracks[hand + "人指３"][held])
                assert np.degrees(base.magnitude()).min() > 75
                assert np.degrees(tip.magnitude()).max() < 4


def test_full_body_returns_to_origin_and_seats_keep_support_foot_planted():
    for s in SCORES:
        if not s.posture:
            continue
        f = np.arange(0, s.end + 1, 2)
        tracks, pos = lower_body(s, f)
        center = pos["センター"]
        assert np.allclose(center[[0, -1]], 0)
        for name, q in tracks.items():
            r = Rotation.from_quat(q)
            assert np.max(r[[0, -1]].magnitude()) < 1e-6
            assert np.degrees((r[1:] * r[:-1].inv()).magnitude()).max() < 30, (s.title, name)
        if s.intent == "sit" and s.posture != "floor":
            thigh = Rotation.from_quat(tracks["左足"])
            calf = thigh * Rotation.from_quat(tracks["左ひざ"])
            support = center + thigh.apply([0,-5.72,-.21]) + calf.apply([0,-6.13,-.81])
            assert np.max(np.linalg.norm(support-support[0], axis=1)) < .01, s.title
            assert center[s.peak//2,1] < -5.5
