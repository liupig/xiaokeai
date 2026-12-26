"""Pose complete fingers, keeping the grip/fist channel out of fingertip contact."""
import numpy as np
from scipy.spatial.transform import Rotation as R
from rig import curve, pose_tracks, rotate
from dataclasses import replace
from gestures import clavicle

# Thumb opposition, thumb base bend, MCP turn/bend, IP flexion.
# The remaining tuples are MCP/PIP/DIP flexion and metacarpal fan.
SMALL = [(39, 48.9, -58.3, 35.4, 17.6), (90, 13.3, 1, -3),
         (64, 87, 36, -2), (68, 88, 36, -2), (72, 86, 35, -3)]
CHEST = [(-1.1, 32, 4.25, 15.9, 16.6), (9.9, 81.5, 14.2, -1.4),
         (16.5, 62.1, 26, -5.86), (17, 62, 26, -5), (14, 57, 25, -4)]
CROWN = [(-15, 1, -6, 0, 8), (4, 9, 5, 1),
         (7, 9, 6, 0), (13, 12, 7, -1), (16, 14, 8, -2)]
BIND = rotate('z', -54.5)

# Present at the cheek, raise, frame the ear, extend towards the viewer.
# Turn the forearm before the crossing closes. A forward offer must not
# inherit the large side bend used to touch the cheek.
PRESENT = {
    (33, 16): (26.4, 29.5, 42.4, 130.6, -102, 5, -63, .48),
    (40, 26): (29.6, 38.6, 43.5, 123, -102, 9.6, -63, .49),
    (15.7, 32): (4.2, 40.2, 23.1, 138.2, -102, 29, -62, .45),
    (31.7, 50.5): (18.33, 48.14, 33.9, 120.34, -104, 23.21, -65, .46),
}


def fingers(shape):
    a, b, c, d, e = shape[0]
    yield '親指０', R.from_rotvec(np.array([.58, -.815, 0])*a, degrees=True) * rotate('z', b)
    yield '親指１', R.from_rotvec(np.array([.66, .75, 0])*c, degrees=True) * rotate('z', d)
    yield '親指２', rotate('z', e)
    for digit, (m, p, tip, fan) in zip('人中薬小', shape[1:]):
        yield digit+'指１', rotate('z', m)*BIND*rotate('x', -fan)*BIND.inv()
        yield digit+'指２', rotate('z', p)
        yield digit+'指３', rotate('z', tip)


def mix(q, target, amount):
    src = R.from_quat(q)
    result = (src * R.from_rotvec((src.inv()*target).as_rotvec()*amount[:, None])).as_quat()
    result[amount == 0] = q[amount == 0]
    return result


def tracks(s, number):
    cues = list(s.shapes)
    presents = {'R': [], 'L': []}
    if any(c[1] == 'pinch' for c in cues):
        def present(keys, side):
            def adjust(t, p):
                for hand, name, a, b in cues:
                    if hand == side and name == 'pinch' and a-8 <= t <= b+8:
                        if p[:2] in PRESENT:
                            presents[side].append(t)
                            return PRESENT[p[:2]]
                return p
            return tuple((t, adjust(t, p)) for t, p in keys)
        r, l = present(s.right, 'R'), present(s.left, 'L')
        s = replace(s, right=r, left=l, r_shoulder=clavicle(r), l_shoulder=clavicle(l),
                    shapes=tuple(x for x in cues if x[1] != 'pinch'))
    if number in (209, 215):
        def compose(keys):
            ret = []
            for t, pose in keys:
                if number == 209 and t in (65, 93):
                    pose = (132.04, 13.83, 86.48, 65.92, 24.5, 42, 72.2, .16)
                if number == 215 and t in (82, 97):
                    pose = (50.56, 21.21, -22.63, 111.7, -26.91, 23.3, -45.07, .24)
                ret.append((t, pose))
            return tuple(ret)
        r, l = compose(s.right), compose(s.left)
        s = replace(s, right=r, left=l, r_shoulder=clavicle(r), l_shoulder=clavicle(l))
        if number == 215:
            def close(shoulder):
                return tuple((t, (x, y + (.39 if t in (82, 97) else 0), z))
                             for t, (x, y, z) in shoulder)
            s = replace(s, r_shoulder=close(s.r_shoulder), l_shoulder=close(s.l_shoulder))
    f, q = pose_tracks(s)
    if number == 209:
        cues.append(('B', 'crown', 65, 93))
    for which, name, onset, release in cues:
        if name not in ('pinch', 'heart', 'crown'):
            continue
        small = name == 'pinch'
        if small:
            # Avoid carrying the crossed fingers into the downward wrist turn.
            first, last = presents[which][0], presents[which][-1]
            onset, release = max(first-1, onset), min(last-2, release)
            assert release > onset
        shape = {'pinch': SMALL, 'heart': CHEST, 'crown': CROWN}[name]
        width = 14 if small else 10
        def hold(delay=0):
            return curve(f, ((onset-width+delay, 0), (onset, 1),
                             (release, 1), (release+width+delay, 0)), 0)
        w = hold()
        for side, key in [('右', 'R'), ('左', 'L')]:
            if which not in ('B', key):
                continue
            mirror = 1 if key == 'R' else np.array([1, -1, -1, 1])
            def refl(r):
                return R.from_quat(r.as_quat()*mirror)
            for bone, rot in fingers(shape):
                alpha = hold(-2) if small and bone[0] in '中薬小' else w
                q[side+bone] = mix(q[side+bone], refl(rot), alpha)
    return f, q
