"""From anatomical controls to MMD A-pose tracks. Coordinates match Three.js (+Z faces the viewer)."""
from __future__ import annotations

import struct

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation

from lower import lower_body

FPS = 30
# Outward lift, forward reach, external rotation, elbow flexion, forearm
# supination, wrist toward thumb, palm flexion, finger curl (0..1).
REST_R = (21, -6, -8, 15, -9, -2, 3, .38)
REST_L = (21, -5, -6, 13, -8, -1, 4, .34)
ZERO = (0, 0, 0)
# Padded linear Bezier channels. The VMD reader uses the first 16 bytes.
_LINEAR = bytes([20] * 8 + [107] * 8)
INTERP = b"".join(_LINEAR[i:] + bytes(i) for i in range(4))


def curve(frames, keys, rest):
    """Monotone cubic per control, with a stationary entry and exit."""
    end = frames[-1]
    anchors = [(-2, rest), (0, rest), *keys, (end, rest), (end + 2, rest)]
    t, values = zip(*anchors)
    return PchipInterpolator(t, values)(frames)


def rotate(seq, values):
    return Rotation.from_euler(seq, values, degrees=True)


def axis(vector, angles):
    return Rotation.from_rotvec(np.radians(angles)[:, None] * np.array(vector))


def arm(side, values, shoulder, victory, tracks, shapes):
    """Conjugate a down-facing FK chain into the common 35° MMD A-pose.

    Work in one anatomical frame, reflect the rotations for the other arm.
    Roll the forearm along its own shaft so the wrist only steers the hand.
    """
    a, b, roll, flex, sup, dev, bend, grip = values.T
    sign = np.array([1, -1, -1, 1]) if side == "左" else 1

    def put(bone, rotation):
        tracks[side + bone] = rotation.as_quat() * sign

    bind = rotate("z", -54.5)  # hanging arm -> rest arm
    put("肩", rotate("xyz", shoulder))
    put("腕", rotate("ZXY", np.column_stack((-a, -b, -roll))) * bind.inv())
    put("ひじ", bind * rotate("x", -flex) * bind.inv())
    twist = bind * rotate("y", -sup) * bind.inv()
    wrist = bind * rotate("xz", np.column_stack((-dev, bend))) * bind.inv()
    if "pinch" in shapes:
        # Present the crossed tips edge-on. Share the turn with the forearm
        # instead of bending the wrist sideways to fake the silhouette.
        turn = np.radians(shapes["pinch"])[:, None] * np.array([15., 59., -29.])
        shared = bind * rotate("y", 42 * shapes["pinch"]) * bind.inv()
        twist = twist * shared
        wrist = shared.inv() * wrist * Rotation.from_rotvec(turn)
    put("手捩", twist)
    put("手首", wrist)

    # Uneven flexion from the index to the little finger. Splay only at
    # the metacarpals. The thumb has a separate opposition axis.
    point, thumb, heart, pinch = (shapes.get(k, 0.) for k in ("point", "thumb", "heart", "pinch"))
    pinky, corner, horns = (shapes.get(k, 0.) for k in ("pinky", "corner", "horns"))
    for digit, spread, amount in (("人", 5, .72), ("中", 1, .87), ("薬", -3, 1), ("小", -7, 1.13)):
        for index, magnitude in enumerate((32, 43, 19)):
            curl = (grip * magnitude + (1 if index == 0 else 0)) * amount
            if digit in ("人", "中"):
                curl *= 1 - victory
            else:
                curl += (48, 48, 25)[index] * victory
            if digit == "人":
                curl *= 1 - point - corner - horns
                # Cross the index behind the thumb, keeping both tips visible.
                curl = curl * (1 - pinch) + pinch * (82, 3, 1)[index]
            else:
                curl += (14, 16, 6)[index] * (point + pinch + corner)
            curl += (17, 22, 10)[index] * thumb
            # The fingertips dip at the centre of the heart, thumbs form its base.
            curl += ((-8, 52, 35) if digit == "人" else (10, 32, 18))[index] * heart
            if "arc" in shapes:
                curl += (18, 23, 12)[index] * shapes["arc"]
            if "keys" in shapes:
                curl += (24, 14, 5)[index] * shapes["keys"].get(digit, 0.)
            if digit == "人" and "sliver" in shapes:
                curl = (1-shapes["sliver"])*curl + shapes["sliver"]*(18,56,24)[index]
                curl += shapes["narrow"]*(14,15,6)[index]
            if "fist" in shapes:
                closed = np.clip((grip - .61) / .36, 0., 1.)
                if digit == "人":
                    closed *= 1 - point - pinch - corner - horns - shapes.get("sliver", 0.)
                curl += closed * (32, 40, 17)[index]
            if digit == "小":
                curl *= 1 - .85*pinky - horns
            else:
                if digit in ("薬", "中"):
                    curl += (18, 22, 12)[index] * horns
                curl *= 1 - shapes.get(digit, 0.)
            rot = rotate("z", curl)
            if index == 0:
                fan = spread * (.87 - grip) + {"人": 10, "中": -10}.get(digit, 0) * victory
                if digit == "人":
                    fan += -27 * pinch + 9 * horns - 11 * heart
                elif digit == "小":
                    fan -= 13 * (pinky + horns)
                fan += {"人": 11, "薬": -11}.get(digit, 0) * shapes.get(digit, 0.)
                rot = rot * bind * rotate("x", -fan) * bind.inv()
            put(digit + "指" + "１２３"[index], rot)
    extend = thumb + corner + .8*horns + .96*shapes.get("arc", 0.) + .57*shapes.get("sliver", 0.)
    base = axis((.58, -.815, 0), 13 * grip - 4 + 21 * victory - 29 * extend + 53 * pinch - 6 * heart)
    joint = axis((.66, .75, 0), 17 * grip - 3 + 24 * victory - 40 * extend - 67 * pinch - 12 * heart)
    if "pinch" in shapes or "heart" in shapes:
        base = base * rotate("z", 42 * pinch + 14 * heart)
        joint = joint * rotate("z", 29 * pinch + 9 * heart)
    put("親指０", base)
    put("親指１", joint)
    put("親指２", rotate("z", 16 * grip + 2 + 22 * victory - 17 * extend + 8 * pinch + 6 * heart))


def pose_tracks(score):
    # Three's MMD interpolator holds keys 1 frame apart. Use even frame
    # numbers so sub-frame playback still interpolates at 60/120 Hz.
    assert score.end % 2 == 0
    f = np.arange(0, score.end + 1, 2)
    torso = curve(f, score.torso, ZERO)
    gaze = curve(f, score.head, ZERO)
    # One small inhalation during a gesture. The longer idles have their
    # own timing. All gestures share the same resting pose.
    breath = np.sin(np.pi * f / score.end) ** 2
    if score.category == "idle":
        breath = np.sin(2 * np.pi * f / score.end) ** 2
    torso[:, 0] -= .68 * breath
    tracks = {}
    for bone, data in (("上半身", .65 * torso), ("上半身2", .35 * torso),
                       ("首", .34 * gaze), ("頭", .66 * gaze)):
        tracks[bone] = rotate("xyz", data).as_quat()
    for side, keys, rest, clavicle in (("右", score.right, REST_R, score.r_shoulder),
                                       ("左", score.left, REST_L, score.l_shoulder)):
        values = curve(f, keys, rest)
        shoulder = curve(f, clavicle, ZERO)
        shoulder[:, 2] -= .85 * breath
        shoulder[:, 1] += .5 * breath
        values[:, 0] += .42 * breath
        values[:, 3] += 1.25 * breath
        if not keys:
            # Let the supporting arm hang clear of a flared skirt when
            # the torso leans or one shoulder lifts.
            values[:, 0] += shoulder[:, 2] + (.5 if side == "右" else -.5) * torso[:, 2]
        victory = curve(f, score.v_sign if side == "右" else (), 0)
        shapes = {}
        if score.shapes or any(v[-1] > .86 for _, v in keys):
            shapes["fist"] = True
        for which, name, start, stop in score.shapes:
            if which in ("B", "R" if side == "右" else "L"):
                if name == "keys":
                    shapes[name] = {finger: curve(f, ((t-8, 0), (t, 1), (t+7, 0)), 0)
                                    for finger, t in zip("薬中人", (start, start+20, stop))}
                    continue
                # Keep the index extended across all three beats of a countdown.
                fingers = (("薬", start+13), ("中", start+36), ("人", stop)) if name == "countdown" else ((name, stop),)
                for channel, release in fingers:
                    blend = 14 if channel == "pinch" else 10
                    shapes[channel] = curve(f, ((start-blend, 0), (start, 1), (release, 1), (release+blend, 0)), 0)
                if name == "sliver":
                    shapes["narrow"] = curve(f, ((start+6,0), (start+25,1), (stop-6,1), (stop+6,0)), 0)
        arm(side, values, shoulder, victory + shapes.get("v", 0), tracks, shapes)
    return f, tracks


def thin(q, tolerance=.065):
    """Keep keys until SLERP deviates by less than tolerance in degrees."""
    keep = {0, len(q) - 1}
    todo = [(0, len(q) - 1)]
    while todo:
        start, stop = todo.pop()
        if stop - start < 2:
            continue
        a, b = q[start], q[stop]
        dot = a @ b
        if dot < 0:
            b, dot = -b, -dot
        angle = np.arccos(min(1., dot))
        t = np.arange(1, stop - start)[:, None] / (stop - start)
        if angle < 1.e-7:
            expected = a
        else:
            expected = (a * np.sin(angle * (1 - t)) + b * np.sin(angle * t)) / np.sin(angle)
        errors = 1 - np.abs((q[start + 1:stop] * expected).sum(axis=1))
        worst = np.argmax(errors)
        if errors[worst] > 1 - np.cos(np.radians(tolerance / 2)):
            idx = start + 1 + worst
            keep.add(idx)
            todo.extend([(start, idx), (idx, stop)])
    return sorted(keep)


def encode(score, *, leg_solver=lower_body, track_builder=pose_tracks):
    """Allow alternate choreography to supply its own FK tracks without changing global state."""
    frames, tracks = track_builder(score)
    positions = {}
    if score.posture:
        legs, positions = leg_solver(score, frames)
        tracks.update(legs)
    keys = []
    for name, quats in tracks.items():
        bone = name.encode("shift_jis")
        assert len(bone) <= 15 and np.isfinite(quats).all()
        # SciPy releases differ in the sign chosen for equivalent rotations.
        # Canonicalize before writing bytes, including near-zero components.
        quats[quats[:, 3] < 0] *= -1
        quats = np.round(quats, 10)
        quats[quats == 0] = 0.
        for i in (range(len(frames)) if name in positions else thin(quats)):
            x, y, z, w = quats[i]
            dx, dy, dz = positions[name][i] if name in positions else ZERO
            keys.append(struct.pack("<15sI3f4f", bone, frames[i], dx, dy, -dz, -x, -y, z, w) + INTERP)
    # MotionPlayer keeps the idle leg pose on clips with this target name.
    rig = b"Xiaokeai LowerFK" if score.posture else b"Xiaokeai UpperBody"
    header = struct.pack("<30s20sI", b"Vocaloid Motion Data 0002", rig, len(keys))
    eyes = []
    for blink in score.eyes:
        center, release = blink if isinstance(blink, tuple) else (blink, abs(blink))
        name = ("ウィンク" if center < 0 else "まばたき").encode("shift_jis")
        for dt, weight in ((-4, 0), (-2, .4), (0, 1), (2, .95), (5, .23), (8, 0)):
            eyes.append(struct.pack("<15sIf", name, (release if dt > 0 else abs(center)) + dt, weight))
    ik = bytes(4)
    if score.posture:
        names = [side+bone for side in "左右" for bone in ("足ＩＫ", "つま先ＩＫ")]
        ik = struct.pack("<IIBI", 1, 0, 1, len(names)) + b"".join(
            struct.pack("<20sB", name.encode("shift_jis"), 0) for name in names)
    return header + b"".join(keys) + struct.pack("<I", len(eyes)) + b"".join(eyes) + bytes(12) + ik
