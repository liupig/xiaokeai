"""Targeted arm edits in the character's shoulder frame, y up, +z forward."""
from dataclasses import replace
import numpy as np
from scipy.spatial.transform import Rotation as R
from gestures import clavicle
import rig
from hands07 import fingers, mix
from gesture09 import finger_heart

# Right hand settles first. Put the other palm slightly lower and farther back.
# The two arms use different paths even on a symmetrical standing pose.
BEHIND = (18, -36)
PALMS = (52,136,143,158,191,236)
PRAYER = (20.02,18.08,-32.84,108.64,8.48,48,-44.65,.12)
FLAT = ((-5.07,-21,-6.15,6.57,4.72),(2,2,1,1.2),(2,2,1,0),(2,2,1,-1),(3,4,2,-2.5))
NEAR = (37.06, -36.98, -92.54, 70.93, 14.07, 14.65, -1.60, .30)
FAR = (29.25, -37.70, -94.32, 56.38, 19.18, 21.79, -6.93, .34)
SINGLE = (34.66, -37.30, -90.35, 63.40, 9.89, 15.64, -5.93, .29)
HOME = (51.57, 20.75, -22.72, 113.26, -32.34, 16.05, -45.18, .24)
OFFER = (50.75, 39.84, -18.51, 81.12, -16.81, 29.13, -46.48, .24)
HALF = (53.73, 6.06, -3.34, 109.35, -12.65, 39, -33.53, .24)
TOP = (135.1, 9.13, 77.41, 64.41, 65.23, 19.2, 46.43, .15)
LOBE = ((-1.1,32,4.25,15.9,16.6), (9.9,81.5,14.2,-1.4),
        (16.5,64,24,-6.2), (20,62,25,-4), (17,57,26,-4))
HIGH = ((.41,-8.35,.85,4.75,23.73),(28.55,28.79,14.48,1),(29.55,30.79,15.48,0),(31.55,32.79,16.48,-1),(33.55,33.79,17.48,-2))


def behind(s):
    return [[t for t,p in arm if p[:2]==BEHIND] for arm in (s.right,s.left)]


def ease(f, start, end, lead, release):
    def smooth(u):
        u=np.clip(u,0,1)
        return u*u*(3-2*u)
    return smooth((f-start+lead)/lead)*smooth((end+release-f)/release)


def clearance(n, name, f, w, result, score):
    """Keep a little space as the hands enter and leave a contact.

    Work at the shoulder after the two tracks have been blended. All
    corrections vanish in the held pose and outside the edited intervals.
    """
    if name not in ('右肩','左肩'):
        return result
    sign = 1 if name.startswith('右') else -1
    if any(behind(score)):
        # Move around the outside of the skirt before folding the elbows.
        arc = 4*w*(1-w)
        delta = R.from_euler('ZX',np.column_stack((-14*sign*arc,11*arc)),degrees=True)
    else:
        shift = np.zeros_like(w)
        if n==52:
            shift = 5.7*ease(f,61,62,5,9)
        for _,kind,a,b in score.shapes:
            if kind!='heart':
                continue
            # Do not let an almost-closed hand sweep through its partner.
            shift += 5.5*ease(f,a-7,a-6,8,6)+5*ease(f,b+6,b+7,6,8)
            if n==211:
                shift += .56*ease(f,40,41,4,3)+.73*ease(f,83,84,4,4)
            elif n in (80,198,217):
                shift += .32*ease(f,a-1,a,4,3)+.41*ease(f,b,b+1,3,4)
        if n==209:
            shift += 1.45*ease(f,60,60,8,5)+1.95*ease(f,98,98,5,8)
        delta = R.from_euler('z' if n==209 else 'y',sign*shift*(1 if n==209 else -1),degrees=True)
    return (delta*R.from_quat(result)).as_quat()


def poses(n,s):
    backs=behind(s)
    cues=[(who,kind,a,b) for who,kind,a,b in s.shapes if kind in ('heart','arc')]
    if n==209:
        cues.append(('B','top',65,93))
    if n in PALMS:
        start,end=[t for t,p in s.right if p[:2]==(23,20)]
        cues.append(('B','palms',start,end))
    def lead(keys,j):
        new=[]
        for t,p in keys:
            if p[:2]==BEHIND:
                p=(NEAR,FAR)[j] if all(backs) else SINGLE
            elif p[:2]==(52,27) and cues:
                p=HOME
            elif p[:2]==(52,32) and cues:
                p=HALF
            elif n==211 and t in (66,80):
                p=OFFER
            elif n==209 and t in (65,93):
                p=TOP
            elif n in PALMS and p[:2]==(23,20):
                p=PRAYER
            new.append((t,p))
        return tuple(new)
    right,left=lead(s.right,0),lead(s.left,1)
    target=replace(s,right=right,left=left,r_shoulder=clavicle(right),l_shoulder=clavicle(left))
    mirrored=any(c[1]=='pinch' for c in s.shapes)
    f,q=finger_heart(target) if mirrored else rig.pose_tracks(target)
    windows={'右':np.zeros_like(f,dtype=float),'左':np.zeros_like(f,dtype=float)}
    for j,(side,keys) in enumerate([('右',right),('左',left)]):
        if backs[j]:
            lo,hi=min(backs[j]),max(backs[j])
            first=max([0]+[t for t,_ in keys if t<lo])
            last=min([s.end]+[t for t,_ in keys if t>hi])
            windows[side]=ease(f,lo,hi,lo-first,last-hi)
    for who,kind,a,b in cues:
        for side,code in [('右','R'),('左','L')]:
            if who not in ('B',code):
                continue
            w=ease(f,a,b,12,12)
            if kind=='heart':
                # Move each half by roughly 2 mm, compensating for the
                # longer lever when the joined hands are offered forward.
                angle=.48-.14*ease(f,66,80,13,15) if n==211 else .48
                shift=R.from_euler('y',w*angle*(1 if side=='右' else -1),degrees=True)
                q[side+'肩']=(shift*R.from_quat(q[side+'肩'])).as_quat()
            shape=HIGH if kind=='top' else FLAT if kind=='palms' else LOBE
            for bone,r in fingers(shape):
                dest=r if side=='右' else R.from_quat(r.as_quat()*[1,-1,-1,1])
                q[side+bone]=mix(q[side+bone],dest,w)
            windows[side]=np.maximum(windows[side],ease(f,a,b,16,16))
    if mirrored:
        def flip(name):
            return ('左' if name[0]=='右' else '右')+name[1:]
        windows={flip(k):v for k,v in windows.items()}
        q={flip(k):v*[1,-1,-1,1] for k,v in q.items() if k[0] in '左右'}
    return f,q,windows
