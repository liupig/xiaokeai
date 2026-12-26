"""Cross-legged seat in +Z. Let the ankles travel on separate arcs."""
import numpy as np
from scipy.spatial.transform import Rotation as R
from lower import A1, A2, L1, L2
from rig import curve
from dataclasses import replace
from gestures import clavicle

LAP_R = (17, 13, -27, 48, -47, 1, -14, .23)
LAP_L = (18, 16, -27, 54, -50, 1, -9, .23)


def balance_arms(s):
    """Clear both raised knees, brace at the sides and arc back to the lap."""
    open_out = (42, 14, -6, 37, -35, 0, -8, .22)
    reach = (48, 0, -10, 26, -36, -6, 0, .2)
    brace = (27, -14, -6, 14, -46, -7, 5, .17)
    lift = (53, -2, -16, 63, -45, 0, -12, .22)
    skim = (31, 16, -22, 65, -50, 2, -10, .22)
    def arm(old, lap, offset):
        arc = [(32, open_out), (43, reach), (58, brace), (67, brace),
               (76, lift), (85, skim), (96, lap)]
        return (old[0], *((t + offset, p) for t, p in arc),
                *((s.end-t + offset, p) for t, p in reversed(arc)), (s.end-19+offset, old[-2][1]), old[-1])
    r, l = arm(s.right, LAP_R, -2), arm(s.left, LAP_L, 2)
    return replace(s, right=r, left=l, r_shoulder=clavicle(r), l_shoulder=clavicle(l))


def floor_legs(s, frames, keys):
    end = s.end
    def band(a, b, exit_offset=0):
        return curve(frames, [(a, 0.), (b, 1.), (end-b-exit_offset, 1.),
                              (end-a-exit_offset, 0.)], 0.)
    def unit(vec):
        return vec / np.linalg.norm(vec, axis=1)[:, None]
    center = curve(frames, keys, (0, 0, 0))
    center[:, 1] *= -1
    center[:, 1] -= .20 * band(42, 64)
    identity = R.identity(len(frames)).as_quat()
    q = {'全ての親': identity, 'センター': identity.copy()}
    for side, sign in [('右', -1), ('左', 1)]:
        front = sign == -1
        reach = band(22, 53) if front else band(27, 56)
        fold = band(39, 76) if front else band(35, 63)
        rock = band(31, 69) if front else band(36, 63)
        ankle = np.zeros_like(center)
        ankle[:, 0] = sign*(1.2 - (2.71 if front else 2.68)*fold)
        ankle[:, 2] = (2.82 if front else .49)*reach + (-.67 if front else -.36)*fold
        ankle[:, 1] = (-.50 if front else -.45)*rock
        ankle[:, 1] += (.63 if front else .51)*4*rock*(1-rock)
        ankle[:, 2] += (.78 if front else -.22)*4*fold*(1-fold)
        # The bend pole remains above the ankle during descent. Pointing
        # it at the floor can flip the knee backwards as the hip drops.
        open_hip = band(10, 56)
        settle = band(48, 81)
        pole = np.column_stack((sign * (.88*open_hip + .18*settle),
                                .72*open_hip - (.60 if front else .53)*settle, 1-.11*settle))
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
        # Roll onto the outer edge, then tuck each toe past the other shin.
        shoe = R.from_euler('YZ', [-sign*(173 if front else 158), sign*80], degrees=True)
        foot = R.from_rotvec(rock[:, None]*shoe.as_rotvec())
        for name, rot in [('足', thigh), ('ひざ', knee), ('足首', (thigh*knee).inv()*foot)]:
            q[side+name] = rot.as_quat()
    return q, {'センター': center}
