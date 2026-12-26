"""Finger hearts in a camera-facing pose. All angles are authored in anatomical space."""
from dataclasses import replace
import numpy as np
from scipy.spatial.transform import Rotation as R
import rig
from gestures import clavicle
from hands07 import fingers, mix

# Thumb tucked behind the index. The other three knuckles face the viewer.
HEART = ((28.4, 36.2, -59.4, 44, 43.1), (90.4, 5, 0, 1.7),
         (84, 92, 28, -1), (85, 94, 34, 0), (85, 95, 48, -2))
# Draw in, open at cheek height, nest by ear, offer to viewer.
BEATS = {
    (33, 16): (27.9, 19.3, 19.4, 128.2, 59, -14, -44.1, .50),
    (40, 26): (39, 31.6, 30.6, 116.6, 66.1, -16.3, -49.7, .46),
    (15.7, 32): (20.1, 24.4, 16.2, 132.1, 47.8, -21.7, -47, .46),
    (31.7, 50.5): (33.5, 46.9, 15.2, 88.9, 66.7, 4.4, -38.7, .49),
}


def finger_heart(score):
    cues = {side: (a, b) for side, name, a, b in score.shapes if name == 'pinch'}
    spans = {}
    def lead(side, keys):
        if side not in cues:
            return keys
        a, b = cues[side]
        times = []
        result = []
        for t, pose in keys:
            if a-8 <= t <= b+8 and pose[:2] in BEATS:
                pose = BEATS[pose[:2]]
                times.append(t)
            result.append((t, pose))
        assert times and times[-1] > times[0]
        spans[side] = (max(a, times[0]-1), min(b, times[-1]-2))
        return tuple(result)
    right, left = lead('R', score.right), lead('L', score.left)
    source = replace(score, right=right, left=left, r_shoulder=clavicle(right), l_shoulder=clavicle(left),
                     shapes=tuple(cue for cue in score.shapes if cue[1] != 'pinch'))
    f, q = rig.pose_tracks(source)
    for side, (a, b) in spans.items():
        prefix = '右' if side == 'R' else '左'
        for bone, rot in fingers(HEART):
            # Gather the lower fingers first. Separate index and thumb
            # before the elbow drops, maintaining a small relaxed curl.
            advance = 3 if bone[0] in '中薬小' else 0
            w = rig.curve(f, ((a-14-advance, 0), (a-advance, 1), (b+advance, 1),
                              (min(b+13+advance, score.end-1), 0)), 0)
            dest = rot if side == 'R' else R.from_quat(rot.as_quat()*[1,-1,-1,1])
            q[prefix+bone] = mix(q[prefix+bone], dest, w)
    return f, q
