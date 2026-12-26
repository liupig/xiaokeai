"""Cut local VMD references without importing them into the runtime library."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = HERE.parent / 'out/v11'
LIBRARY = ROOT / 'artifacts/舞蹈动作取样-11'
KEY = struct.Struct('<15sI3f4f64s')
LINEAR = bytes([20]*8+[107]*8)
LINEAR = b''.join(LINEAR[i:] + bytes(i) for i in range(4))
BODY = re.compile(
    r'全ての親|センター2?|グルーブ2?|腰|腰キャンセル[左右]|上半身[12２]?|下半身|首|頭|'
    r'[左右](?:肩[PC]?|腕|腕捩[123]?|ひじ|手捩[123]?|手首|親指[０１２]|[人中薬小]指[１２３]|'
    r'足D?|ひざD?|足首D?|つま先|足先EX|(?:足|つま先)(?:ＩＫ|IK)親?)'
)


def curves(raw, weight):
    # MMD stores the four Bezier channels in the *destination* key.
    x1, y1, x2, y2 = np.frombuffer(raw, np.uint8, count=16).reshape(4, 4) / 127.
    lo, hi = np.zeros_like(weight), np.ones_like(weight)
    for _ in range(23):
        t = (lo + hi) * .5
        x = 3*t*(1-t)**2*x1 + 3*t*t*(1-t)*x2 + t**3
        lo, hi = np.where(x < weight, t, lo), np.where(x < weight, hi, t)
    return 3*t*(1-t)**2*y1 + 3*t*t*(1-t)*y2 + t**3


def cut_track(keys, start, end):
    # Keep all uncut segments sparse and unmodified. Only bake the two
    # boundary spans if a crop actually divides their Bezier curves.
    time = sorted(keys)
    result = {f: keys[f] for f in time if start <= f <= end}
    for bound in (start, end):
        if bound < time[0] or bound > time[-1]:
            nearest = time[0] if bound < time[0] else time[-1]
            result[bound] = (*keys[nearest][:7], LINEAR)
    for a, b in zip(time, time[1:]):
        if b <= start or a >= end or (a >= start and b <= end):
            continue
        k0, k1 = keys[a], keys[b]
        frames = np.arange(max(a + 1, start), min(b, end) + 1)
        w = curves(k1[7], (frames[:, None] - a) / (b - a))
        pos = np.array(k0[:3]) + w[:, :3] * (np.array(k1[:3]) - k0[:3])
        qa, qb = Rotation.from_quat([k0[3:7], k1[3:7]])
        rot = (qa * Rotation.from_rotvec(w[:, 3:] * (qa.inv() * qb).as_rotvec())).as_quat()
        for f, p, q in zip(frames, pos, rot):
            result[int(f)] = (*p, *q, LINEAR)
    if start not in result or end not in result:
        raise ValueError('Missing boundary pose')
    return result


def extract(data, start, frames, center):
    if not data.startswith(b'Vocaloid Motion Data 0002') or start < 0 or frames < 2:
        raise ValueError('Invalid source or range')
    count = struct.unpack_from('<I', data, 50)[0]
    bones = defaultdict(dict)
    names = {}
    for raw, at, *pose in KEY.iter_unpack(memoryview(data)[54:54+count*KEY.size]):
        if raw not in names:
            names[raw] = raw.split(b'\0')[0].decode('cp932', errors='replace')
        name = names[raw]
        if BODY.fullmatch(name):
            bones[name][at] = tuple(pose)
    if start + frames > max(max(b) for b in bones.values()):
        raise ValueError('Range extends past last body key')
    if '全ての親' not in bones:
        bones['全ての親'][0] = (0, 0, 0, 0, 0, 0, 1, LINEAR)
    records = []
    for name, track in sorted(bones.items()):
        cut = cut_track(track, start, start + frames)
        for f, key in sorted(cut.items()):
            x, y, z, *rest = key
            if name == '全ての親':
                # A single translation of the whole rig keeps IK targets in
                # the same frame as the hips. Project scale is 0.08 m/unit.
                x -= center[0] / .08
                z += center[1] / .08
            if not np.isfinite([x, y, z, *rest[:4]]).all() or abs(np.linalg.norm(rest[:4])-1) > .02:
                raise ValueError((name, f, 'invalid pose'))
            records.append(KEY.pack(name.encode('cp932'), f-start, x, y, z, *rest))
    header = struct.pack('<30s20sI', b'Vocaloid Motion Data 0002', b'Dance reference', len(records))
    # Morph, camera, light, shadow and IK switch counts, all zero.
    return header + b''.join(records) + bytes(20), len(bones)


def build(picks, output):
    source = {r['index']: r for r in json.loads((HERE.parent/'originals/legacy.json').read_bytes())
              if r['mode'] == '排除舞蹈' and not r['duplicateOf']}
    output.mkdir(parents=True, exist_ok=True)
    for row in picks:
        src = source[row['index']]
        data = (ROOT/'assets'/src['path']).read_bytes()
        if row.get('sourceHash') and sha256(data).hexdigest() != row['sourceHash']:
            raise ValueError('Source changed: ' + src['path'])
        clip, bones = extract(data, row['start'], row['frames'], row['center'])
        (output / (row['key'] + '.vmd')).write_bytes(clip)
        row.update(source=src['label'], path=src['path'], sourceHash=sha256(data).hexdigest(),
                   hash=sha256(clip).hexdigest(), bones=bones)
    return picks


if __name__ == '__main__':
    choices = json.loads((HERE/'picks.json').read_bytes())
    rows = build(choices, WORK/'clips')
    (WORK/'cuts.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf8')
    print('Extracted', len(rows), 'local references')
