"""Independent motion motifs. This compiler reads authored controls, never a dance file."""
from __future__ import annotations
import argparse, hashlib, json, sys, re
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.ndimage import gaussian_filter1d

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parent/'revision06')]
from scores import Score
from gestures import clavicle
from support import solve
import rig

WORK = HERE.parents[1] / 'out/v12'
LIBRARY = HERE.parents[2] / 'artifacts/动作参考底模-12'

def recipe(source, row, mirror=False, tempo=1., hold=0):
    if not .6 <= tempo <= 1.5 or not 0 <= hold <= 120:
        raise ValueError('Use tempo 0.6..1.5, hold 0..120 frames')
    # Ramp the added time into the accent only. Never stretch the approach and
    # release when increasing the time spent showing the gesture.
    a, b = row['beats'][1:3]
    def time(f):
        return int(round(f / tempo + hold * max(0,min(1,(f-a)/(b-a)))))
    end = 2 * round(time(row['end']) / 2)
    def arm(s):
        def parse(x):
            t, name = re.fullmatch(r'(\d+)([A-Za-z]+)',x).groups()
            return time(int(t)), tuple(source['poses'][name])
        return tuple(parse(x) for x in s.split())
    def keys(name):
        sign = (-1,1,1) if name=='weight' else (1,-1,-1)
        scale = .01 if name=='weight' else 1.
        return tuple((time(t),tuple(n*scale*(s if mirror else 1) for n,s in zip(p,sign))) for t,*p in row[name])
    r,l = arm(row['right']),arm(row['left'])
    if mirror: r,l=l,r
    shift = keys('weight')
    s=Score(row['name'],'idle' if row['ref']==13 else 'talk','basis','full',end,time(row['peak']),row['use'],
        torso=keys('spine'),head=keys('head'),right=r,left=l,r_shoulder=clavicle(r),
        l_shoulder=clavicle(l),posture='balance',eyes=())
    for seq in (s.head,s.torso,s.left,s.right,shift):
        stamps = [0]+[t for t,v in seq]+[s.end]
        if not all(a<b for a,b in zip(stamps,stamps[1:])):raise ValueError((s.title,stamps))
    return s, shift, list(map(time,row['beats']))

def smooth(q):
    # Align quaternion signs, filter, then return to the unit sphere.
    # Keep the shared rest pose exact at both ends.
    q=q.copy()
    for i in range(1,len(q)):
        if np.dot(q[i-1],q[i])<0:q[i]*=-1
    out=gaussian_filter1d(q,.88,axis=0,mode='nearest')
    out[[0,-1]]=q[[0,-1]]
    return out/np.linalg.norm(out,axis=1)[:,None]

def generate(s,weight):
    f, upper=rig.pose_tracks(s)
    # Avoid character-specific face, hair or skirt bones.
    for name,q in upper.items():
        upper[name]=smooth(q)
    legs,pos=solve(s,f,(0,weight))
    speed={}
    for name,q in {**upper,**legs}.items():
        r=R.from_quat(q)
        if (r[0].inv()*r[-1]).magnitude()>1e-6: raise AssertionError(name)
        speed[name]=float(np.degrees((r[1:]*r[:-1].inv()).magnitude()).max())
    assert np.max(abs(pos['センター'][[0,-1]]))<1e-8
    data=rig.encode(s,leg_solver=lambda *_:(legs,pos),track_builder=lambda *_:(f,upper))
    return data,max(speed.values()),max(speed,key=speed.get)

def build(source,output,only=None,mirror=False,tempo=1.,hold=0):
    if source.get('fps')!=30:raise ValueError('The MMD time base is 30 fps')
    output.mkdir(parents=True,exist_ok=True)
    items=[]
    for row in source['motions']:
        i=row['id']
        if only is not None and only!=i:continue
        s,w,beats=recipe(source,row,mirror,tempo,hold)
        data,v,bone=generate(s,w)
        name=str(i)+'.vmd'
        (output/name).write_bytes(data)
        items.append(dict(id=i,name=s.title,frames=s.end,peak=s.peak,ref=row['ref'],use=s.cue,
                         beats=beats,phases=row['phases'],sha256=hashlib.sha256(data).hexdigest(),
                         mirror=mirror,tempo=tempo,hold=hold,maxRotation2f=round(v,2),bone=bone))
        print(i,s.title,s.end,round(v,1),bone)
    if not items:raise ValueError('Unknown motif')
    (output/'index.json').write_text(json.dumps(items,indent=2,ensure_ascii=False),encoding='utf8')
    return items

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--only',type=int,choices=range(1,9))
    parser.add_argument('--mirror',action='store_true')
    parser.add_argument('--tempo',type=float,default=1.)
    parser.add_argument('--hold',type=int,default=0)
    parser.add_argument('--recipe',type=Path,default=HERE/'motifs.json')
    args=parser.parse_args()
    variant=args.only or args.mirror or args.tempo!=1 or args.hold or args.recipe!=HERE/'motifs.json'
    folder=WORK/'clips' if not variant else LIBRARY/'另制样片'/f"{args.recipe.stem}-{args.only or 'all'}-{'mirror' if args.mirror else 'base'}-{args.tempo:g}-{args.hold}"
    build(json.loads(args.recipe.read_bytes()),folder,args.only,args.mirror,args.tempo,args.hold)
    print(folder)

if __name__=='__main__':main()
