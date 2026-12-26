"""Optional full-length seated reply variants. Never replace the numbered primary takes.

Preserve the performance through its cue. Freeze the planted leg solution while
the actor acknowledges the user, then resume the authored dismount. The exit
is taken from this exact score, including the two alternate floor solves.
"""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from build06 import HERE, directions, rig, solve
import numpy as np
from scipy.spatial.transform import Rotation as R
from author import arm
from gestures import angles, clavicle
from lower import SITTING

# Hand, wave profile, first frame after which to start responding. The cup
# stays in the left hand. Let the joined heart open before turning the wrist.
CUES={
 119:('R',0,92),120:('R',1,100),121:('R',2,122),122:('R',1,92),
 123:('R',0,100),124:('R',2,114),125:('L',1,114),126:('L',0,108),
 186:('L',2,110),195:('L',1,130),196:('L',0,84),197:('R',1,122),
 198:('R',2,144),199:('R',0,106),200:('R',2,116),261:('L',0,152),
 262:('R',2,128),263:('L',1,138),264:('R',0,144)
}
WAVES=[
 ('6lap 18rise 30small 42in 54flutter 66rise 80lap',
  '8,2,0,1 21,-2,-3,-2 34,4,1,-4 50,0,2,-3 70,3,1,1'),
 ('6lap 18rise 29hi 38in 48out 58lastWave 70rise 82lap',
  '9,1,3,2 23,-3,0,3 40,2,-4,5 55,0,1,2 71,3,0,-1'),
 ('6lap 20rise 33lastWave 45flutter 57lastWave 71rise 82lap',
  '7,1,2,1 23,5,-1,-3 33,1,0,-2 51,-2,2,1 70,3,1,2')
]

def compose(i):
    d=directions[i]
    s=d.score
    which,style,start=CUES[i]
    assert s.posture in SITTING
    floor=s.posture=='floor'
    # Release the arm into the original lap position before the feet move.
    resume=min(s.end-(88 if floor else 86 if i==186 else 58),start+82)
    assert start < resume
    duration=88
    extra=duration-(resume-start)
    end=s.end+extra
    f,q=rig.pose_tracks(s)
    legs,pos=solve(s,f,(i,d.balance)) if d.balance else rig.lower_body(s,f)
    out=np.arange(0,end+1,2)
    t=out-start
    # All leg samples are held on a stable portion of the seated plateau.
    # Preserve both ends exactly including asymmetrical shoe placement.
    hold=np.minimum(out,start)+np.maximum(t-(duration-(resume-start)),0)
    hold=np.minimum(hold,s.end)
    assert extra>=0 and hold[-1]==s.end
    assert np.max(np.ptp(pos['センター'][(f>=start)&(f<=resume)],axis=0))<.02
    frames=hold//2
    def lower(_,timeline):
        assert np.array_equal(out,timeline)
        return {k:v[frames] for k,v in legs.items()},{k:v[frames] for k,v in pos.items()}
    seq,h=WAVES[style]
    wave=arm(seq.replace('lap','knee') if floor else seq)
    lap=arm('6knee 80knee' if floor else '6lap 80lap')
    right,left=(wave,lap) if which=='R' else (lap,wave)
    sign=1 if which=='R' else -1
    reply=replace(s,end=duration,head=angles(h),torso=angles(
        f'8,3,0,0 26,5,{sign*4},{sign*2} 45,2,{sign*5},{sign*3} 66,4,{sign*2},{sign} 80,3,0,0'),
        right=right,left=left,r_shoulder=clavicle(right),l_shoulder=clavicle(left),
        v_sign=(),shapes=(),eyes=())
    _,wave_q=rig.pose_tracks(reply)
    def mix(u):
        u=np.clip(u,0,1)
        return u*u*(3-2*u)
    def pose(_):
        tracks={}
        for bone,qs in q.items():
            time=np.where(t<=0,out,np.where(t>=duration,out-extra,start+np.minimum(t,resume-start)))
            original=qs[time//2]
            # Keep holding the cup while the other hand waves.
            if i==123 and bone.startswith('左'):
                tracks[bone]=original.copy()
                continue
            # Preserve the exact first few samples as the two hands separate.
            delay=6 if i==198 and bone[:1] in '左右' else 0
            ramp=20 if bone.startswith(('右','左')) else 14
            a=mix((t-delay)/ramp)*mix((duration-t)/18)
            loc=np.clip(t,0,duration)//2
            rot=R.from_quat(original)
            delta=rot.inv()*R.from_quat(wave_q[bone][loc])
            tracks[bone]=(rot*R.from_rotvec(a[:,None]*delta.as_rotvec())).as_quat()
            tracks[bone][a==0]=original[a==0]
            motion=R.from_quat(tracks[bone])
            peak=np.max(np.rad2deg((motion[1:]*motion[:-1].inv()).magnitude()))
            assert peak<30,(i,bone,peak)
        return out,tracks
    def finish(blink):
        return blink[1] if isinstance(blink,tuple) else abs(blink)
    blinks=tuple(x for x in s.eyes if finish(x)<start-8)+(start+12,start+72)
    linked=replace(s,eyes=blinks,end=end)
    return rig.encode(linked,leg_solver=lower,track_builder=pose),end

def build_variants(folder):
    import daily, special, companionship
    folder.mkdir(parents=True,exist_ok=True)
    index=[]
    assert set(CUES)=={i for i,d in directions.items() if d.score.posture in SITTING}
    for i,(side,profile,cue) in CUES.items():
        data,end=compose(i)
        s=directions[i].score
        name=f'原创·{i:02d} {s.title}.vmd'
        (folder/name).write_bytes(data)
        index.append(dict(id=i,title=s.title,file=name,cue=cue,wave=cue+42,hand=side,
                         lastFrame=end,sha256=hashlib.sha256(data).hexdigest()))
    (folder/'index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return index

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE.parents[1]/'out/v6/seated')
    parser.add_argument('--archive',type=Path)
    args=parser.parse_args()
    import build
    if args.out.resolve()==build.TARGET.resolve():raise ValueError('Use a separate output folder')
    rows=build_variants(args.out)
    if args.archive:
        with ZipFile(args.archive,'w',compression=ZIP_DEFLATED) as z:
            for name in ['index.json']+[r['file'] for r in rows]:
                z.write(args.out/name,'seated-reply/'+name)
    print(len(rows),'seated replies')
