"""Regenerate the V05 reference. The live, reviewed files stay in assets/motions."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from rig import FPS, encode
from gestures import POSES
from repertoire import SCORES
from usage import HEARTS, QUIET, ALONE, usage

TARGET = Path(__file__).resolve().parents[2] / "assets" / "motions" / "xiaokeai-original"
PROPS = {91: "水杯", 92: "手机", 93: "手机", 94: "耳机", 96: "腕表", 123: "水杯", 176: "礼盒",
         206: "纸星星", 207: "蝴蝶", 208: "纸飞机"}


def hand_contact(score):
    """Distance from sternum plane to middle knuckle in units of palm length."""
    def shared(name):
        return [f for f, pose in score.right if pose == POSES[name] and (f, pose) in score.left]

    for name, ratio in (("clap", .24), ("meet", .23), ("heart", .46), ("crown", 1.02)):
        frames = shared(name)
        if frames:
            contact = dict(start=frames[0], stop=frames[-1], ratio=ratio)
            if name == "crown":
                contact["overhead"] = True
            if name == "heart" and (reach := shared("send")) and reach[0] > frames[-1]:
                contact["reach"] = dict(start=reach[0], stop=reach[-1], ratio=.395)
            return contact
    return None


def compile_reference(out: Path | None = None):
    """Build reference metadata in memory unless an explicit export is requested."""
    if out is not None:
        if out.resolve().is_relative_to(TARGET.parent.resolve()):
            raise ValueError('V05 is a reference. Use an output outside the active library.')
        out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, score in enumerate(SCORES, 1):
        name = f"原创·{i:02d} {score.title}.vmd"
        blob = encode(score)
        if out is not None:
            (out / name).write_bytes(blob)
        props = ["座椅"] if score.intent == "sit" and score.posture != "floor" else []
        if i in PROPS:
            props.append(PROPS[i])
        rows.append(dict(id=i, file=name, title=score.title, category=score.category, **usage(i, score),
                         group=score.group, posture=score.posture, eyeKeys=6 * len(score.eyes),
                         contact=hand_contact(score),
                         props=props, speakSafe=not (props or score.posture or
                             score.intent in ("bow", "kiss", "stretch") or i in (59, 60, 61, 115, 238)),
                         intent=score.intent, minDist=score.shot, cue=score.cue,
                         loop=score.category == "idle", lastFrame=score.end,
                         previewFrame=score.peak, sha256=hashlib.sha256(blob).hexdigest()))
    manifest = dict(pack="xiaokeai-original", version=5, fps=FPS,
                    collections={"比心合集": HEARTS, "对话间隙": sorted(QUIET), "独处休息": sorted(ALONE),
                                 "趣味精选": [18, 23, 56, 71, 80, 91, 94, 125, 168, 172, 174, 176, 180,
                                            182, 183, 184, 187, 188, 194, 195, 198, 200, 201, 202, 204, 206, 207, 208],
                                 "原库趣味重编": list(range(181, 201)), "新点子": list(range(201, 209))},
                    source="motionlab/originals/repertoire.py",
                    method="AI 辅助编排关节关键帧，程序求解骨骼旋转。无外部动作、动捕或视频输入。",
                    motions=rows)
    if out is not None:
        (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8")
    return manifest


def build(out: Path):
    return compile_reference(out)["motions"]


def export_pack(out: Path, archive: Path, rows):
    """Only include generated clips, even if another asset was dropped into out."""
    archive.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as package:
        for name in ["manifest.json", *(row["file"] for row in rows)]:
            package.write(out / name, f"{TARGET.name}/{name}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / 'out/v5/reference')
    cli.add_argument("--archive", type=Path, help="optional ZIP for the motions directory")
    args = cli.parse_args()
    clips = build(args.out)
    print(f"{len(clips)} motions -> {args.out}")
    if args.archive:
        export_pack(args.out, args.archive, clips)
        print(f"ZIP -> {args.archive}")
