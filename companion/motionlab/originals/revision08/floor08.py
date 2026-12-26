"""A supported floor sit with staggered, raised knees and crossed ankles."""
from dataclasses import replace
import numpy as np
from scipy.spatial.transform import Rotation as R
from rig import curve
from lower import A1, A2, L1, L2
from gestures import clavicle

DRAPE = (26.9, 54.7, -60.6, 31, 22.9, -26, 33.3, .20)
PLANT = (14, -26, 1, 21, -63, 3, -22, .17)


def arms(s):
    # Move the near arm over the knee, keep the other hand behind the hip.
    opening = (39, 16, -6, 38, -35, 0, -8, .22)
    reach = (46, 3, -10, 24, -36, -6, 0, .20)
    lift = (27, 49, -24, 65, 1, -6, 24, .22)
    right = [(29, (26, 37, -8, 65, -31, -6, 6, .22)), (45, (24, 56, -9, 81, -27, -8, 4, .2)), (58, (25, 53, -17, 80, -18, -12, 13, .19)),
             (74, lift), (90, DRAPE)]
    left = [(33, opening), (45, reach), (61, (28, -17, -7, 20, -50, -9, -10, .2)), (80, PLANT)]
    def arc(old, keys):
        return (old[0], *keys, *((s.end-t, p) for t,p in reversed(keys)), (s.end-19, old[-2][1]), old[-1])
    r, l = arc(s.right, right), arc(s.left, left)
    # Let the head tip towards the supporting hand while waiting.
    head = tuple((t, (x-1, y+2, z-6) if s.end==224 and 91<=t<=130 else (x,y,z))
                 for t,(x,y,z) in s.head)
    return replace(s, right=r, left=l, head=head, r_shoulder=clavicle(r), l_shoulder=clavicle(l))


def legs(s, frames, keys, number):
    end = s.end
    def band(a, b):
        return curve(frames, ((a,0.), (b,1.), (end-b,1.), (end-a,0.)), 0.)
    def unit(vec):
        return vec / np.linalg.norm(vec, axis=1)[:,None]
    center = curve(frames, keys, (0,0,0))
    center[:,1] *= -1
    identity = R.identity(len(frames)).as_quat()
    q = {'全ての親': identity, 'センター': identity.copy()}
    for side, sign in [('右',-1), ('左',1)]:
        tucked = side == '右'
        step = band(24, 52) if not tucked else band(32, 60)
        draw = band(42, 76) if not tucked else band(36, 67)
        settle = band(42, 77)
        turn = band(34, 69) if tucked else band(42, 74)
        ankle = np.zeros_like(center)
        ankle[:,0] = sign * (1.2 - (1.64 if tucked else .79)*draw)
        ankle[:,2] = (1.21 if tucked else 3.86)*step - (.34 if tucked else .28)*draw
        ankle[:,1] = (-.52 if tucked else .07)*turn + (.51 if tucked else .32)*4*turn*(1-turn)
        # Raise the forward knee. Settle the other knee a little farther
        # out to open an uninterrupted path to the tucked foot.
        spread = band(10, 49)
        x_goal = (.50 if number==124 else .59) if tucked else .12
        y_goal = (.95 if number==124 else .81) if tucked else 1.08
        pole = np.column_stack((sign*(.54*spread+(x_goal-.54)*settle),
                                .86*spread+(y_goal-.86)*settle, 1-.08*settle))
        hip = center + [sign*1.2, 11.85, 1.02]
        delta = ankle - hip
        dist = np.linalg.norm(delta, axis=1)
        assert dist.min() > abs(L2-L1)+.1 and dist.max() < L1+L2+.015
        dist = np.clip(dist, abs(L1-L2)+1e-4, L1+L2)
        y = -unit(delta)
        x = unit(np.cross(y, pole))
        base = R.from_matrix(np.stack((x, y, np.cross(x, y)), axis=2))
        a = np.arccos(np.clip((dist**2 + L1**2 - L2**2)/(2*dist*L1), -1, 1))
        b = np.arccos(np.clip((dist**2 + L2**2 - L1**2)/(2*dist*L2), -1, 1))
        thigh = base * R.from_euler('x', A1-a)
        knee = R.from_euler('x', a+b+A2-A1)
        shoe = R.from_euler('YZ', [132, -79], degrees=True) if tucked else R.from_euler('YX', [6, -3], degrees=True)
        foot = R.from_rotvec(turn[:,None]*shoe.as_rotvec())
        for name, rot in [('足', thigh), ('ひざ', knee), ('足首', (thigh*knee).inv()*foot)]:
            q[side+name] = rot.as_quat()
    return q, {'センター': center}
