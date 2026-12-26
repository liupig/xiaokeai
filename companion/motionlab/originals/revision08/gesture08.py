"""Finger hearts in a camera-facing pose. All angles are authored in anatomical space."""
from dataclasses import replace
import numpy as np
from scipy.spatial.transform import Rotation as R
import rig
from gestures import clavicle
from hands07 import fingers, mix, tracks as joined_arms

# Thumb tucked behind the index. The other three knuckles face the viewer.
HEART = ((38.7, 39.6, -51.9, 40.1, 41.5), (81, 13.6, 1, 1.2),
         (84, 92, 28, -1), (85, 94, 34, 0), (85, 95, 48, -2))
# Draw in, open at cheek height, nest by ear, offer to viewer.
BEATS = {
    (33, 16): (29.3, 16.7, 25, 130.2, 59.4, -14.8, -38.3, .50),
    (40, 26): (40.2, 32.8, 38.5, 109.6, 63.9, -13.6, -44.9, .46),
    (15.7, 32): (26.6, 37.9, 27.6, 138.1, 46.8, -35, -56, .46),
    (31.7, 50.5): (30.9, 43.5, 16.8, 85.3, 66.3, 15.5, -32.2, .49),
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


def exchange_sides(q, legs, pos):
    """Mirror the entire FK performance, including the supporting arm and seat.
    In a frontal shot, the actor's right hand appears on the viewer's left.
    """
    def mirror(tracks):
        out = {}
        for name, values in tracks.items():
            side = {'右':'左', '左':'右'}.get(name[0], name[0])
            out[side+name[1:]] = values * [1, -1, -1, 1]
        return out
    return mirror(q), mirror(legs), {k:v*[-1,1,1] for k,v in pos.items()}


def double_heart(s, number):
    f,q = joined_arms(s,number)
    # Keep the index arc and the lower thumb contact. The last three
    # fingertips follow the curve, without projecting through the opening.
    if number == 215:
        w = rig.curve(f, ((69, 0), (82, 1), (97, 1), (110, 0)), 0)
        shape = (HEART[0], HEART[1], (16, 61, 25, -5.5), (18, 60, 25, -5), (16, 53, 24, -4))
        use = '中薬小'
    else:
        w = rig.curve(f, ((49, 0), (65, 1), (93, 1), (109, 0)), 0)
        shape = ((-18, -3, -7, -3, 9), HEART[1], HEART[2], (10, 11, 6, -1), (12, 12, 7, -1))
        use = '親薬小'
    for key, rot in fingers(shape):
        if key[0] not in use:
            continue
        for side, sign in [('右',1),('左',-1)]:
            dest = R.from_quat(rot.as_quat()*[1,sign,sign,1])
            q[side+key] = mix(q[side+key],dest,w)
    return f,q
