"""Independent 30 fps dance scores. Beat positions are zero-based, X is screen right."""
from pathlib import Path
from types import SimpleNamespace
import argparse, datetime, hashlib, json, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as R

HERE=Path(__file__).resolve().parent
if not (HERE/'rig.py').is_file():sys.path.insert(0,str(HERE.parent))
import rig

def unit(v): return v/np.linalg.norm(v,axis=-1,keepdims=True)
def ease(u):
    u=np.clip(u,0,1)
    return u*u*(3-2*u)

def basis(to,front):
    y=-unit(to)
    x=unit(np.cross(y,front))
    return R.from_matrix(np.stack([x,y,np.cross(x,y)],axis=-1))

def solve(a,b,target,pole):
    """Map a non-planar bind leg to an exact endpoint without axial knee twist."""
    l,m=np.linalg.norm(a),np.linalg.norm(b)
    def angles(v):
        d=np.linalg.norm(v,axis=-1)
        if np.any(d>=l+m) or np.any(d<=abs(l-m)):raise ValueError(('leg reach',d.max(),l+m))
        return np.arccos((d*d+l*l-m*m)/(2*d*l)),np.arccos((d*d+m*m-l*l)/(2*d*m))
    alpha0,beta0=angles(a+b)
    alpha,beta=angles(target)
    thigh0=basis(a+b,a)*R.from_euler('x',-alpha0)
    thigh=basis(target,pole)*R.from_euler('x',-alpha)*thigh0.inv()
    knee=thigh0*R.from_euler('x',alpha+beta-alpha0-beta0)*thigh0.inv()
    assert np.max(abs(thigh.apply(a+knee.apply(b))-target))<1e-6
    return thigh,knee

def compile_dance(poses,row,tempo=1):
    n=row['beats']
    end=2*round((n*1800/row['bpm']+row.get('pickup',0))/tempo/2)
    f=np.arange(0,end+1,2)
    t=np.maximum(0,(f*tempo-row.get('pickup',0))*row['bpm']/1800)
    t[-1]=n
    def path(keys,rest,endval=None):
        last=rest if endval is None else endval
        ts,xs=zip((-.5,rest),(0,rest),*keys,(n,last),(n+.5,last))
        return PchipInterpolator(ts,xs)(t)
    def filter_track(x,sigma):
        out=gaussian_filter1d(x,sigma,axis=0,mode='nearest')
        out[[0,-1]]=x[[0,-1]]
        return out
    def radians(ang):return np.deg2rad(ang)
    def spin(v):return R.from_euler('y',v,degrees=True)
    def mix(keys,c):return path([(k[0],k[1:]) for k in keys],np.zeros(c))
    blend=ease(t/.85)*ease((n-t)/1.2)
    freq,groove,down,follow=row['feel']
    phase=(t-.09)*2*np.pi*freq
    drive=blend*(.5+.5*np.cos(phase))
    swing=blend*np.sin(np.pi*t)
    yaw=path(row['yaw'],0,row.get('turn',0))
    root=spin(yaw)
    center=mix(row['travel'],3)
    center[:,1]=-center[:,1]-drive*down
    center[:,2]+=blend*np.sin(phase-.6)*follow
    # Footstep: landing beat, swing duration, R/L, new X and Z, heading,
    # clearance, toe pitch, outward arc. Between steps the whole shoe is fixed.
    legs={}
    feet=[]
    for j,side in enumerate('RL'):
        sign=2*j-1
        a=np.array([sign*.08390105,-5.71766329,-.20551934])
        b=np.array([sign*.08246481,-6.12937069,-.80796087])
        ankle=np.array([sign*1.22072315,0,0])
        hip=ankle-a-b
        xyz=np.tile(ankle,(len(t),1))
        aim,pitch=np.zeros_like(t),np.zeros_like(t)
        last,heading=0,0
        x,z=ankle[0],0
        for at,duration,foot,x1,z1,angle,h,p,arc in row['steps']:
            if foot!=side:continue
            assert at-duration>=last-.0001 and at<n and duration>0 and h>0
            u=np.clip((t-at+duration)/duration,0,1)
            w=ease(u)
            rise=np.sin(u*np.pi)**2
            xyz[:,0]+=(x1-x)*w+sign*arc*rise
            xyz[:,2]+=(z1-z)*w
            if abs(angle-heading)>=38:
                # Walk around the supporting foot. A straight chord would
                # send the swinging shin through the other shoe in a turn.
                radius=np.hypot(x,z)*(1-w)+np.hypot(x1,z1)*w+arc*rise
                phi0=np.arctan2(-sign*z,sign*x)
                phi1=np.arctan2(-sign*z1,sign*x1)
                angle_step=np.arctan2(np.sin(phi1-phi0),np.cos(phi1-phi0))
                phi=phi0+w*angle_step
                xyz[:,0]+=sign*radius*np.cos(phi)-x-(x1-x)*w-sign*arc*rise
                xyz[:,2]+=-sign*radius*np.sin(phi)-z-(z1-z)*w
            elif p>=20:
                xyz[:,2]-=(p-13)*.135*rise
            xyz[:,1]+=rise*h
            pitch+=p*rise*(1.22-.44*u)
            aim+=w*(angle-heading)
            x,z,heading,last=x1,z1,angle,at
        assert abs(x-ankle[0])<1e-5 and z==0 and heading==row.get('turn',0)
        local=root.inv().apply(xyz-center)-hip
        # Avoid straight-knee pops at the outer reach of a diagonal stride.
        reach=np.linalg.norm(a+b)
        minimum=-np.sqrt(reach**2-local[:,0]**2-local[:,2]**2)
        extra=np.maximum(0,minimum-local[:,1])
        center[:,1]-=extra
        feet.append((xyz,aim,pitch,a,b,hip))
    center=filter_track(center,.64)
    for xyz,aim,pitch,a,b,hip in feet:
        goal=root.inv().apply(xyz-center)-hip
        min_y=-np.sqrt(np.linalg.norm(a+b)**2-goal[:,0]**2-goal[:,2]**2)
        center[:,1]-=np.maximum(0,min_y-goal[:,1])
    for side,(xyz,aim,pitch,a,b,hip) in zip('右左',feet):
        target=root.inv().apply(xyz-center)-hip
        pole=spin((aim-yaw)*.62).apply([0.,0.,1.])
        thigh,knee=solve(a,b,target,pole)
        foot=spin(aim-yaw)*R.from_euler('x',pitch,degrees=True)
        legs[side+'足']=thigh.as_quat()
        legs[side+'ひざ']=knee.as_quat()
        legs[side+'足首']=((thigh*knee).inv()*foot).as_quat()
    legs['センター']=root.as_quat()
    for k in ['全ての親','下半身']:legs[k]=R.identity(len(f)).as_quat()
    pivot=np.array([0,0,.997272])
    pos={'センター':(center+root.apply(pivot)-pivot)*11.91/(np.linalg.norm(a)+np.linalg.norm(b))}
    # Body phrasing. Counter-rotate and let the head lead the line of travel.
    trunk=mix(row['body'],3)
    head=mix(row['gaze'],3)
    trunk[:,0]+=groove*(drive-.44*blend)
    trunk[:,1]+=.56*groove*swing
    head[:,0]-=groove*.4*blend*np.cos(phase-.7)
    upper={}
    for name,v in [('上半身',trunk*.61),('上半身2',trunk*.39),('首',head*.32),('頭',head*.68)]:
        upper[name]=R.from_euler('xyz',filter_track(v,.78),degrees=True).as_quat()
    for j,(side,rest) in enumerate(zip('右左',[rig.REST_R,rig.REST_L])):
        keys=[(key[0],poses[key[1+j]]) for key in row['arms'] if key[1+j]!='-']
        values=path(keys,rest)
        # Delay the lower arm and wrist relative to the shoulder without moving the accents.
        for index,lag in enumerate([0,0,.15,.32,.58,.69,.72,.47]):
            values[:,index]=np.interp(f-lag*blend,f,values[:,index])
        values=filter_track(values,row['softness'])
        shoulder=np.column_stack([groove*.52*swing*(1-2*j),.046*(values[:,1]+6)*blend,
                                 -.078*np.maximum(0,values[:,0]-23)-groove*.65*drive])
        values[:,0]+=groove*.61*drive
        values[:,3]+=groove*.57*blend*np.sin(phase-.5)
        shapes={'fist':True}
        for hand,channel,start,end_beat,fade in row.get('hands',[]):
            if 'RL'[j] in hand:
                pulse=ease((t-start)/fade+1)*ease((end_beat-t)/fade+1)
                shapes[channel]=np.maximum(shapes.get(channel,0),pulse)
        rig.arm(side,values,shoulder,shapes.get('v',0),upper,shapes)
    anim=SimpleNamespace(end=end,eyes=[],posture='dance')
    speed={}
    for bone,q in {**upper,**legs}.items():
        r=R.from_quat(q)
        assert (r[0].inv()*r[-1]).magnitude()<1e-5,(bone,q[0],q[-1])
        speed[bone]=round(float(np.degrees((r[1:]*r[:-1].inv()).magnitude()).max()),2)
    assert np.max(abs(pos['センター'][[0,-1]]))<1e-6
    data=rig.encode(anim,leg_solver=lambda *_:(legs,pos),track_builder=lambda *_:(f,upper))
    return data,end,speed

def build(src,out,only=None,tempo=1.):
    if not .75<=tempo<=1.25:raise ValueError('Tempo must be within 0.75 to 1.25')
    book=json.loads(Path(src).read_bytes())
    out.mkdir(parents=True,exist_ok=True)
    index=[]
    for row in book['dances']:
        i=row['id']
        if only and only!=i:continue
        binary,frames,speeds=compile_dance(book['poses'],row,tempo)
        (out/f'{i}.vmd').write_bytes(binary)
        info={k:row[k] for k in ['id','name','bpm','beats','style','sections','pickup','idea']}
        info.update(frames=frames,steps=len(row['steps']),tempo=tempo,sha256=hashlib.sha256(binary).hexdigest())
        index.append(info)
        print(i,row['name'],frames,len(binary),sorted(speeds.items(),key=lambda x:-x[1])[:6])
    if not index:raise ValueError('No selected dance')
    (out/'index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--only',type=int)
    p.add_argument('--tempo',type=float,default=1.)
    p.add_argument('--source',type=Path,default=HERE/'dances.json')
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    p.add_argument('--out',type=Path,default=HERE/'新建舞蹈'/stamp)
    args=p.parse_args()
    build(args.source,args.out,args.only,args.tempo)
