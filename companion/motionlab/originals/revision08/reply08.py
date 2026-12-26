"""Short replies while seated. Keep original durations for side-by-side viewing."""
from dataclasses import replace
import numpy as np

import rig
from author import arm
from seated import CUES, WAVES
from gestures import angles, clavicle
from hands07 import mix
from floor08 import DRAPE, PLANT
from scipy.spatial.transform import Rotation as R


def wave(number, s, f, q, legs, pos):
    floor = number != 199
    _, style, start = CUES[number]
    if floor:
        resume = min(s.end - 88, start + 82)
        duration = 88
        sequence, head = WAVES[style]
        # Flex up INSIDE the near knee, then open out above it. Reversing
        # this sequence on the way down avoids a forearm sweep through the leg.
        lift = (15, 55, -17, 81, -21, -3, 12, .20)
        high = (19, 47, 16, 119, -14, 4, 1, .12)
        right = ((4, DRAPE), (15, lift), (26, high),
                 (36, (38, 24, 55, 137, -16, 1, 2, .07)),
                 (45, (48, 22, 62, 131, -13, 12, -3, .08)),
                 (55, (36, 24, 53, 136, -14, -8, 3, .07)),
                 (65, high), (75, lift), (84, DRAPE))
        left = ((6, PLANT), (80, PLANT))
    else:
        # The previous cue (106) erased the little heart just as it formed.
        # Release it into the wave only after the second presentation.
        start, resume, duration = 134, 164, 60
        right = arm('6rise 19small 30in 40flutter 48rise 56lap')
        left = arm('6lap 56lap')
        head = '7,0,0,1 21,-2,-3,-2 34,4,1,-4 50,0,2,-3'
    extra = duration - (resume - start)
    end = s.end + extra
    out = np.arange(0, end+1, 2)
    t = out - start
    ref = (np.minimum(out, start) + np.maximum(t-extra, 0)) // 2
    assert ref[-1] == len(f)-1 and extra >= 0
    assert np.ptp(pos['センター'][(f>=start) & (f<=resume)], axis=0).max() < .02
    legs = {k: v[ref] for k, v in legs.items()}
    pos = {k: v[ref] for k, v in pos.items()}
    reply = replace(s, end=duration, head=angles(head),
                    torso=angles(f'8,3,0,0 24,4,4,2 39,2,5,3 {duration-6},3,0,0'),
                    right=right, left=left, r_shoulder=clavicle(right), l_shoulder=clavicle(left),
                    v_sign=(), shapes=(), eyes=())
    _, target = rig.pose_tracks(reply)
    def smooth(x):
        x = np.clip(x, 0., 1.)
        return x*x*(3-2*x)
    result = {}
    for bone, rotations in q.items():
        if bone.startswith('左'):
            result[bone] = rotations[ref]
            continue
        delay = 6 if not floor and bone.startswith('右') else 0
        old = rotations[ref]
        if not floor:
            original_time = np.where(t < duration, np.minimum(out, resume), out-extra)
            old = rotations[original_time//2]
        amount = smooth((t-delay)/15) * smooth((duration-t)/16)
        result[bone] = mix(old, R.from_quat(target[bone][np.clip(t, 0, duration)//2]), amount)
    eyes = tuple(t if abs(t) < start else t+extra for t in s.eyes if abs(t)<start or abs(t)>resume)
    linked = replace(s, end=end, eyes=eyes+(start+duration-16,))
    return linked, out, result, legs, pos
