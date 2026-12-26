"""Foot placements and an analytic two-link leg solve in the stage's +Z space."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation

# Neutral leg segments of the authoring rig in MMD units, hip to ankle.
THIGH, SHIN = (-5.72, -.21), (-6.13, -.81)
L1, L2 = (np.hypot(*p) for p in (THIGH, SHIN))
A1, A2 = (np.arctan2(z, -y) for y, z in (THIGH, SHIN))
REST = np.array([0., -11.85, -1.02])
SITTING = {"seat", "upright", "window", "relax", "photo", "floor", "crossed"}


def lower_body(score, f):
    mode, end = score.posture, score.end

    def path(*keys):
        return PchipInterpolator(*zip((-2, 0), (0, 0), *keys, (end, 0), (end + 2, 0)))(f)

    def hold(a, b):
        return path((a, 1), (b, 1))

    def pulse(a, b, c):
        return path((a, 0), (b, 1), (c, 0))

    zero = np.zeros(len(f))
    lift = [zero, zero]
    reach = [zero, zero]
    foot_yaw = [zero, zero]
    yaw = sway = sink = shift = fold = zero
    if mode in SITTING:
        seated = hold(45, end - 43)
        sink, shift = 5.89 * seated, -5.38 * seated
        if mode == "floor":
            fold = path((31, 0), (70, 1), (end-70, 1), (end-31, 0))
            sink = sink + 5.66 * fold
            shift = shift + 1.35 * fold
        elif mode == "crossed":
            fold = hold(81,end-78)
            lift[0] = 1.9 * (pulse(43,65,86) + pulse(end-86,end-65,end-43))
            reach[0] = 2.4 * hold(64,end-64)
        else:
            # Only the free foot slides forward. Keep the other on the floor.
            dz = {"seat": .56, "upright": .28, "window": 1.05, "photo": 1.67, "relax": 2.15}[mode]
            reach[0] = dz * hold(52, end-52)
            lift[0] = .28 * (pulse(14,32,52) + pulse(end-52,end-32,end-14))
    elif mode in ("right", "pivot", "curtsy"):
        angle, a, b = {"right": (-88, 42, 74), "pivot": (-49, 36, 73),
                       "curtsy": (65, 32, 39)}[mode]
        yaw = angle * path((6,0), (a,1), (b,1), (b+35,0))
        sink = .46 * (pulse(3,a*.6,a+4) + pulse(b-3,b+19,b+40))
        for j in range(2):
            k = j if angle < 0 else 1-j
            start, back = 5+14*j, b+13*(1-j)
            foot_yaw[k] = angle * path((start,0), (start+19,1), (back,1), (back+19,0))
            lift[k] = .64 * (pulse(start,start+9,start+19) + pulse(back,back+9,back+19))
    elif mode == "round":
        # Four small pairs of steps. Keep the supporting shoe still while the
        # other foot changes direction. Unwrap yaw until the bow is finished.
        def turn(*points):
            return PchipInterpolator(*zip((0,0), *points, (end,360)))(f)
        yaw = turn((11,0),(30,62),(57,198),(82,324),(99,360))
        sink = .43 * pulse(4,15,29) + .29 * hold(30,86) + .55 * pulse(83,97,112) + .37*hold(119,134)
        for k in range(2):
            steps = [11 + 10*k + 20*j for j in range(4)]
            foot_yaw[k] = turn(*[(a+offset,90*(j+inc)) for j,a in enumerate(steps)
                                 for offset,inc in ((0,0),(15,1))])
            lift[k] = sum(.68 * pulse(a,a+7,a+15) for a in steps)
    elif mode == "walk":
        sway = path((16,.41), (39,-.41), (62,.41), (85,-.41))
        sink = path((8,.28),(17,.11),(28,.38),(39,.13),(50,.38),(62,.13),(73,.38),(85,.12),(96,.24))
        for k, t in enumerate((16,39)):
            lift[k] = 1.12 * (pulse(t-11,t,t+11) + pulse(t+35,t+46,t+57))
            reach[k] = path((t-10,-.43),(t+3,1.36),(t+13,.48),(t+36,-.55),(t+49,1.35),(t+59,.45))
    elif mode == "approach":
        sway = path((15,.4),(33,-.4),(49,0),(108,-.4),(127,.4))
        shift = 2.6 * path((6,0),(41,1),(99,1),(137,0))
        sink = path((14,.28),(24,.42),(34,.22),(48,0),(95,0),(108,.26),(118,.42),(129,.24))
        for k in range(2):
            a, b = 5+18*k, 116-18*k
            reach[k] = 2.6 * path((a,0),(a+20,1),(b,1),(b+20,0))
            lift[k] = .79 * (pulse(a,a+10,a+20) + pulse(b,b+10,b+20))
    else:
        raise ValueError(mode)

    center = np.column_stack((sway, -sink, shift))
    root = Rotation.from_euler("y", yaw, degrees=True)
    rotations = {"全ての親": root.as_quat(), "センター": Rotation.identity(len(f)).as_quat()}
    for j, side in enumerate(("右","左")):
        sign = 1 if j else -1
        orientation = Rotation.from_euler("y", foot_yaw[j], degrees=True)
        rest_ankle = np.array([sign*1.2, 0, -1.10])
        world = orientation.apply(rest_ankle) + np.column_stack((zero,lift[j],reach[j]))
        target = REST + root.inv().apply(world) - rest_ankle - center
        # Find the knee in a plane facing the same way as the toes.
        turn = root.inv() * orientation
        local = turn.inv().apply(target)
        d = np.clip(np.linalg.norm(local,axis=1), abs(L1-L2)+.001, L1+L2)
        lateral = np.arcsin(np.clip(local[:,0]/d,-1,1))
        pitch = np.arctan2(local[:,2], -local[:,1])
        alpha = np.arccos(np.clip((d*d+L1*L1-L2*L2)/(2*d*L1),-1,1))
        beta = np.arccos(np.clip((d*d+L2*L2-L1*L1)/(2*d*L2),-1,1))
        thigh = turn * Rotation.from_euler("XZ", np.column_stack((-pitch, lateral)))
        thigh = thigh * Rotation.from_euler("x", A1-alpha)
        knee = Rotation.from_euler("x", alpha + beta + A2 - A1)
        ankle = (thigh*knee).inv() * turn
        if mode == "crossed" and side == "右":
            # Lift before crossing. Bias the calf outward so the knees overlap
            # in projection, with the right knee resting above the left one.
            w = np.clip((fold-.36)/.64,0,1)
            def cross(r, angles):
                goal = Rotation.from_euler("YXZ", angles, degrees=True)
                return r * Rotation.from_rotvec((r.inv()*goal).as_rotvec()*w[:,None])
            thigh = cross(thigh,[23,-105,13])
            knee = cross(knee,[0,93,13])
            ankle = cross(ankle,[2,29,-8])
        if mode == "floor":
            # Open the hips and fold the shins across the seat, one foot above the other.
            def toward(r, goal):
                return r * Rotation.from_rotvec((r.inv()*goal).as_rotvec()*fold[:,None])
            thigh = toward(thigh, Rotation.from_euler("YXY", [sign*55,-84,sign*88], degrees=True))
            knee = toward(knee, Rotation.from_euler("X", 139+sign*3, degrees=True))
            ankle = toward(ankle, Rotation.from_euler("X", 23, degrees=True))
        for suffix, rot in (("足",thigh),("ひざ",knee),("足首",ankle)):
            rotations[side + suffix] = rot.as_quat()
    return rotations, {"センター": center}
