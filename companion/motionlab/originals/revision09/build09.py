"""Compile only the review takes into a separate, review-only directory."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/'revision08'), str(HERE.parent/'revision07'), str(HERE.parent/'revision06')]
from build06 import directions, rig, solve
import conversation, daily, special, companionship
from gesture09 import finger_heart
from gesture08 import exchange_sides
import floor09

IDS = (81, 83, 84, 124, 149, 150, 151, 152, 196, 199, 210, 212, 213, 216, 218, 264)
REPLIES = (124, 199, 264)
DEST = HERE.parents[1] / 'out/v9/build'


def compose(number, reply):
    d = directions[number]
    s = d.score
    if number in (124, 264):
        s = floor09.arms(s)
    if d.balance and not s.posture:
        s = replace(s, posture='balance')
    small = any(c[1] == "pinch" for c in s.shapes)
    if small:
        f, q = finger_heart(s)
    else:
        f, q = rig.pose_tracks(s)
    if number in (124, 264):
        legs, pos = floor09.legs(s, f, d.balance, number)
    elif d.balance:
        legs, pos = solve(s, f, (number, d.balance))
    elif s.posture:
        legs, pos = rig.lower_body(s, f)
    else:
        legs, pos = {}, {}
    if reply:
        from reply08 import wave
        s, f, q, legs, pos = wave(number, s, f, q, legs, pos)
    if small:
        q, legs, pos = exchange_sides(q, legs, pos)
    peak = (0, '')
    for name, values in {**q, **legs}.items():
        r = R.from_quat(values)
        assert (r[0].inv()*r[-1]).magnitude() < 1e-6, (number, name)
        if number in (124,264) and name in ('右足首','左足首'):
            # A smooth rotation can still pinch the mesh. Check both the
            # ankle's local excursion and twist about the lower leg's Y axis.
            limit = 43 if name=='右足首' else 52
            angle = np.degrees(r.magnitude())
            twist = np.degrees(2*np.arctan2(abs(values[:,1]), abs(values[:,3])))
            assert angle.max()<limit, (number,name,angle.max())
            assert twist.max()<23, (number,name,twist.max())
        step = np.degrees((r[1:]*r[:-1].inv()).magnitude())
        peak = max(peak, (float(step.max()), name, int(f[step.argmax()])))
    if pos:
        assert np.max(np.abs(pos['センター'][[0, -1]])) < 1e-6
    data = rig.encode(s, track_builder=lambda _: (f, q), leg_solver=lambda *_: (legs, pos))
    return s, data, peak


def compile_pack():
    index = []
    for reply, numbers in [(False, IDS), (True, REPLIES)]:
        folder = DEST / ('seated' if reply else 'pack')
        folder.mkdir(parents=True, exist_ok=True)
        for number in numbers:
            s, raw, peak = compose(number, reply)
            assert peak[0] < 30, (number, peak)
            key = ('S' if reply else '') + f'{number:03d}'
            name = f'原创·{number:02d} {s.title}.vmd'
            (folder/name).write_bytes(raw)
            index.append(dict(key=key, title=s.title, file=f'{folder.name}/{name}', frames=s.end,
                              hash=hashlib.sha256(raw).hexdigest(), maxDegrees2f=round(peak[0], 3),
                              bone=peak[1], frame=peak[2]))
            print(key, *peak)
    assert len({row['hash'] for row in index}) == len(IDS) + len(REPLIES)
    (DEST/'index.json').write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    compile_pack()
