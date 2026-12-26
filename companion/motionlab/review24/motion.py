"""Full performance reconstruction in the performer's own left/right coordinates.
Inputs are measured landmarks only. No prior dance VMD is read.
"""
import sys, json, hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter, percentile_filter, maximum_filter1d
from scipy.spatial.transform import Rotation as R
from scipy.optimize import minimize
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'originals'),str(HERE.parent/'originals/revision13')]
from dance import solve, unit
import rig
from types import SimpleNamespace
deg=np.deg2rad
def smooth(x,s):return gaussian_filter1d(x,s,axis=0,mode='nearest')
def med(x,w):return median_filter(x,size=(w,)+(1,)*(x.ndim-1),mode='nearest')
def clip(x,a,b):return np.clip(x,a,b)
def norm(x):return np.linalg.norm(x,axis=-1)
def ease(x):
    x=clip(x,0,1)
    return x*x*(3-2*x)
def turn(ang):return R.from_euler('y',ang)
def rx(ang):return R.from_euler('x',ang)
def rz(ang):return R.from_euler('z',ang)
def clean(r,s):
    q=r.as_quat()
    q[1:]*=np.cumprod(np.where(np.sum(q[1:]*q[:-1],axis=1)<0,-1,1))[:,None]
    return R.from_quat(smooth(q,s))
def blend(a,b,t):return a*R.from_rotvec((a.inv()*b).as_rotvec()*t[:,None])
def rows(*args):return np.column_stack(args)
def dot(a,b):return np.sum(a*b,axis=-1)
def relative(a,b):return np.arctan2(np.sin(a-b),np.cos(a-b))
from scipy.interpolate import PchipInterpolator
ID=int(sys.argv[1])
WD=HERE.parent/'out/v24'/str(ID)
cfg=json.loads((WD/'config.json').read_bytes())
opt=json.loads((HERE/'takes.json').read_bytes())[str(ID)]
r0=np.load(WD/'rt.npy')
m0=np.load(WD/'mp.npy')
count=min(len(r0),len(m0))
r0=r0[:count]
m0=m0[:count]
# A back-view lesson needs a half turn about the vertical, preserving anatomy.
if opt.get('rear'):
    r0[:,:,0]=2*cfg['x']-r0[:,:,0]
    m0[:,:,0]=2*cfg['x']-m0[:,:,0]
    m0[:,:,[2,4,6]]*=-1
# A solo performer can face away; use visually confirmed sections only.
# Exchange the complete COCO sides together, including hands and feet.
for a,b in opt.get('backView',[]):
    t=np.arange(len(r0))/15
    wrong=(t>=a)&(t<=b)&(r0[:,5,0]>r0[:,6,0])
    mirror=np.arange(133)
    for j,k in [(1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,14),(15,16),(17,20),(18,21),(19,22)]+[(j,j+21) for j in range(91,112)]:
        mirror[j],mirror[k]=k,j
    r0[wrong]=r0[wrong][:,mirror]
# Correct front/back ambiguities only if the two trackers disagree on the
# order of both shoulder endpoints. Keep the original left/right timing.
d1=r0[:,5,0]-r0[:,6,0]
d2=m0[:,11,0]-m0[:,12,0]
flip=(d1*d2<0)&(abs(d1)>.22*np.percentile(abs(d1),85))
sw=np.arange(33)
for l,r in [(1,4),(2,5),(3,6),(7,8)]+[(i,i+1) for i in range(9,32,2)]:
    sw[l],sw[r]=r,l
m0[flip]=m0[flip][:,sw]
m0[flip,:,6]*=-1
start=int(round(opt.get('start',0)*30))
stop=min(len(r0)*2,len(m0)*2,round(opt.get('last',1e5)*30))
stop-=((stop-start)%2)
n=stop-start+1
zero=np.zeros(n)
secs=(start+np.arange(n))/30
tt=np.arange(len(r0))/15
def mask(windows):
    return np.logical_or.reduce([(tt>=a)&(tt<=b) for a,b in windows],initial=False) if windows else np.zeros(len(tt),dtype=bool)
def interpolate(arr,good):
    ind=np.flatnonzero(good)
    return PchipInterpolator(tt[ind],arr[ind],axis=0)(clip(secs,tt[ind[0]],tt[ind[-1]]))
valid=(r0[:,5:13,2].mean(1)>1.95)&~mask(opt.get('bridge',[]))
active=(tt>=secs[0]-.04)&(tt<=secs[-1]+.04)
valid&=active
if opt.get('ensemble'):
    # At lane changes use body position, scale and continuity to detect
    # wrong-person single-frame associations and blend across the cuts.
    center=r0[:,11:13,:2].mean(1)
    rise0=center[:,1]-r0[:,5:7,1].mean(1)
    unit0=np.median(rise0[valid])
    valid&=norm(center-med(center,9))<unit0*.50
    jump=np.where((norm(np.diff(center,axis=0))>unit0*.62)&valid[:-1]&valid[1:])[0]
    for ix in jump:
        valid[max(0,ix-2):ix+4]=False
    print('lead handoffs',np.round(tt[jump],2))
ok=np.isfinite(m0).all(axis=(1,2))&(abs(m0[:,23:25,0].mean(1)-r0[:,11:13,0].mean(1))<.10)&valid
assert valid[active].mean()>.68 and ok[active].mean()>.20, (valid[active].mean(),ok[active].mean())
rt=interpolate(r0,valid)
mp=interpolate(m0,ok)
np.save(WD/'tracked.npy',rt.astype(np.float32))
# When the depth tracker drifts onto a bystander or is lost, keep the
# observed 2-D skeleton and remove the extrapolated twist and foot depth.
from scipy.ndimage import distance_transform_edt
depthTrust=1-ease((np.interp(secs,tt,distance_transform_edt(~ok))-.8)/4)
if cfg.get("upper"):
    # A waist-up hand routine gets a quiet, balanced stance. Never treat
    # predictions below the crop as measured footwork.
    size0=np.median(rt[:,11:13,1].mean(1)-rt[:,5:7,1].mean(1))
    for j in [0,1]:
        rt[:,15+j,0]=np.median(rt[:,11:13,0])+(1-2*j)*.27*size0
        rt[:,15+j,1]=np.median(rt[:,11:13,1])+1.71*size0
        rt[:,13+j,:2]=(rt[:,11+j,:2]+rt[:,15+j,:2])*.5
        mp[:,27+j,6]=0
# Rescale the measured skeleton without letting a squat change scale.
span=rt[:,11:13,1].mean(1)-rt[:,5:7,1].mean(1)
rawleg=rt[:,15:17,1].max(1)-rt[:,11:13,1].mean(1)
size=np.percentile(span,77)
h0=np.percentile(rawleg,79)
arm=max(np.percentile(norm(rt[:,6,:2]-rt[:,8,:2]),85),size*.4)
fac=251/size
pts=smooth(med(rt[:,:,:2]*fac,3),1.10)
world=smooth(med(mp[:,:,4:]*[1,-1,-1],3),1.6)
pelvis=pts[:,11:13].mean(1)
chest=pts[:,5:7].mean(1)
rise=pelvis[:,1]-chest[:,1]
scale=clip(smooth(percentile_filter(rise,73,41),7)/251,.52,1.78)
world[:,:,2]*=depthTrust[:,None]
conceal=zero.copy()
for a,b in opt.get('conceal',[]):
    conceal=np.maximum(conceal,ease((secs-a+.28)/.38)*ease((b+.28-secs)/.38))
if opt.get('skirt'):
    obscured=ease((np.max(rt[:,15:17,1],1)-.94)/.13)
    conceal=np.maximum(conceal,smooth(obscured,4.3)*.83)
# Estimate relative leg length only from unobstructed upright samples.
vis=(conceal<.3)&(span>size*.63)
if vis.sum()>25:
    h0=clip(np.percentile(rawleg[vis]/scale[vis],76),size*1.34,size*1.99)
arm_len=arm*fac
shwidth=np.percentile(abs(pts[:,5,0]-pts[:,6,0]),91)
hpwidth=np.percentile(abs(pts[:,11,0]-pts[:,12,0]),91)
spins=opt.get('turns',[])
spin=np.maximum.reduce([zero]+[np.exp(-((secs-c)/.44)**4) for c,d in spins])
def getyaw(j,k,width):
    v=world[:,j]-world[:,j+1]
    raw=np.arctan2(-v[:,2],v[:,0])
    delta=(pts[:,k,0]-pts[:,k+1,0])/(width*scale)
    if opt.get('circular'):
        # Decode the most likely whole-body heading on a circle. Motion
        # continuity resolves short occlusions without reversing a turn.
        phase=np.arange(72)*np.pi/36
        phi=phase[None]
        cost=(np.cos(phi)-clip(delta[:,None],-1,1))**2+.66*(np.sin(phi)-np.sin(raw[:,None]))**2
        cost+=.27*(np.cos(phi)-np.cos(raw[:,None]))**2
        inferred=(np.cos(phi)-clip(delta[:,None],-1,1))**2+.085*np.sin(phi)**2
        cost=depthTrust[:,None]*cost+(1-depthTrust[:,None])*inferred
        score=cost[0].copy()
        motions=np.arange(-4,5)[:,None]
        ix=(np.arange(72)[None]+motions)%72
        history=np.empty(cost.shape,dtype=np.int16)
        for i in range(1,n):
            choices=score[ix]+.081*motions**2
            score=cost[i]+choices.min(axis=0)
            history[i]=(np.arange(72)+choices.argmin(axis=0)-4)%72
        ix=np.empty(n,dtype=int);ix[-1]=score.argmin()
        for i in range(n-1,0,-1):ix[i-1]=history[i,ix[i]]
        return smooth(np.unwrap(phase[ix]),2.25)
    if opt.get('rear') or opt.get('simple'):
        # Use the azimuth of the projected shoulder line to stabilize profile
        # poses. Do not add a revolution at the -pi/pi seam of an open turn.
        z=smooth(med(-v[:,2]/np.maximum(.02,norm(v)),5),2.6)
        sine=clip(z*2.65,-1,1)
        phi=sine*np.arccos(clip(delta,-1,1))
        angle=np.arctan2(z,clip(delta,-1,1))
        angle=angle+relative(phi,angle)*.38
        return smooth(med(clip(angle,-2.47,2.47),7),2.9)
    # Use the observed shoulder width together with monocular depth.
    # Each manually checked back pass fixes the ambiguity of left vs right.
    heading=zero.copy()
    mod=1
    for at,d in spins:
        heading+=np.where(secs>=at,2*np.pi*d,0)
    di=np.sign(smooth(np.sin(raw),2.7)+.00001)
    for at,d in spins:
        w=abs(secs-at)<.42
        di[w]=d*np.where(secs[w]<at,1,-1)
    phi=di*np.arccos(clip(delta,-1,1))
    unwrapped=raw+relative(phi,raw)*(.29+.71*spin)
    unwrapped=relative(unwrapped,zero)+heading
    for at,d in spins:
        w=abs(secs-at)<.46
        unwrapped[w]=phi[w]+heading[w]
    for a,b,d in opt.get('faces',[]):
        w=(secs>=a)&(secs<=b)
        unwrapped[w]=d*np.arccos(clip(delta[w],-1,1))+heading[w]
    for a,b,d in opt.get('back',[]):
        w=(secs>=a)&(secs<=b)
        u=heading+np.pi*d+clip(relative(raw,np.pi*d),-.57,.57)
        unwrapped[w]=u[w]
    return smooth(med(unwrapped,5),2.26)
def guide(a):
    for knots in opt.get("guidance",[]):
        tx,angles=np.array(knots).T
        start,end=tx[[0,-1]]
        target=deg(angles)
        target+=np.round((a[np.searchsorted(secs,start)]-target[0])/(2*np.pi))*2*np.pi
        # Move the cut in angular coordinates to the middle of the hand-keyed arc,
        # so a genuine turn stays continuous on both sides of the blend.
        turns=np.round((target[-1]-a[np.searchsorted(secs,end)])/(2*np.pi))
        a=a+turns*2*np.pi*(secs>(start+end)*.5)
        w=ease((secs-start)/.33)*ease((end-secs)/.33)
        curve=PchipInterpolator(tx,target)(clip(secs,start,end))
        a=(1-w)*a+w*curve
    # Limit isolated optical flips, leaving the groove of normal steps intact.
    for _ in range(5):
        speed=maximum_filter1d(abs(np.gradient(a)),7)
        w=smooth(ease((speed-deg(8))/deg(7)),3.0)
        a+=w*(smooth(a,3.8)-a)
    return a
ty=guide(getyaw(11,5,shwidth))
hy=guide(getyaw(23,11,hpwidth))
hy=ty+clip(relative(hy,ty),-.84,.84)*.78
root=turn(hy)
# Camera pitch and estimated shape perspective from the two collar landmarks.
tilt=clip(smooth(np.arctan2(pelvis[:,0]-chest[:,0],rise),2),-.6,.6)
shoulder_tilt=smooth(np.arctan2(pts[:,6,1]-pts[:,5,1],np.maximum(105,abs(pts[:,5,0]-pts[:,6,0]))),2)
roll=clip(tilt*.85+shoulder_tilt*.34,-.64,.64)*(1-.5*spin)
pitch=clip(smooth((world[:,11:13,2].mean(1)-.047)*1.46,3),-.25,.43)*(1-.85*spin)
# Deep bows invert the projected shoulder/hip line. Preserve the broad
# lateral sweep without letting the 2-D slope flip the entire torso.
for a,b in opt.get('fold',[]):
    w=ease((secs-a+.14)/.37)*ease((b+.14-secs)/.37)
    roll=roll*(1-.46*w)
    pitch=pitch*(1-w)+w*.88
torso=rz(roll)*rx(pitch)*turn(ty)
tw=(root.inv()*torso).as_rotvec()
bones={'センター':root,'全ての親':R.identity(n),'下半身':R.identity(n),
       '上半身':R.from_rotvec(tw*.57),'上半身2':R.from_rotvec(tw*.43)}
eye=world[:,7]-world[:,8]
ear=np.arctan2(-eye[:,2],eye[:,0])
face=clip(smooth(relative(ear,ty)*(1-spin)*depthTrust,2.4),-.88,.88)
look=clip(smooth(depthTrust*(world[:,7:9,1].mean(1)-world[:,0,1]-.018)*4,2.6),-.42,.47)
lean=np.arctan2(pts[:,2,1]-pts[:,1,1],np.maximum(26,pts[:,1,0]-pts[:,2,0]))
head_roll=clip(smooth(lean*(1-spin)-roll*.79,2.2),-.56,.56)
neck=clean(rz(head_roll)*turn(face)*rx(look-.32*pitch),1.4).as_rotvec()
bones.update({'首':R.from_rotvec(neck*.37),'頭':R.from_rotvec(neck*.63)})

def roots():
    # Estimate support intervals from relative shoe height, foreshortening
    # and velocity. Heel height is independent of the platform camera.
    main=smooth(pelvis[:,0],2.3)
    for cut in opt.get("cuts",[]):
        # Recenter on the tracked dancer across camera edits. Remove the cut
        # displacement, retain local traveling steps and the original times.
        i=np.searchsorted(secs,cut)
        shift=np.median(main[i+5:i+11])-np.median(main[i-10:i-4])
        main[i:]-=shift
        main[i-5:i+6]=np.linspace(main[i-5],main[i+5],11)
    dx=(main-np.median(main))/(40*scale)
    dx-=smooth(dx,47)*opt.get('follow',.38)
    dx=5.9*np.tanh(dx/6.6)
    if cfg.get('upper'):dx*=.45
    x=dx[:,None]+(pts[:,[16,15],0]-pelvis[:,0,None])/(39*scale[:,None])
    y=pts[:,[16,15],1]
    # Projected feet can leave the bottom of the video. Infer the free shoe
    # from the higher ankle and the shin bend, never from an extrapolated toe.
    depth=world[:,[28,27],2]
    sep=smooth(depth[:,0]-depth[:,1],2.5)
    z=clip(sep*10.7,-4.6,4.6)
    vz=clip(((y[:,0]-y[:,1])/24),-1,1)
    z+=.42*vz
    # Preserve near/far order throughout cross steps, including pedal turns.
    lateral=(x[:,0]-x[:,1])*np.cos(hy)-z*np.sin(hy)
    front=(x[:,0]-x[:,1])*np.sin(hy)+z*np.cos(hy)
    sign=np.sign(smooth(front,4)+.0001)
    for a,b in np.flatnonzero(np.diff(np.r_[0,lateral>-1.55,0])).reshape(-1,2):
        if b-a<4:continue
        sign[a:b]=1 if np.median(front[a:b])>=0 else -1
    crossing=ease((1.52+lateral)/1.42)
    front+=sign*np.maximum(0,3.43-sign*front)*crossing
    front=smooth(front,1.75)
    span=lateral*np.cos(hy)+front*np.sin(hy)
    sep=-lateral*np.sin(hy)+front*np.cos(hy)
    x=x.mean(1)[:,None]+span[:,None]*[.5,-.5]
    dist=smooth((y.max(1)-np.median(y.max(1)))*.014,12)
    dz=clip(dist,-1.55,1.55)
    z=dz[:,None]+sep[:,None]*[.5,-.5]
    delta=(y[:,1]-y[:,0]+sep*5.1)
    gap=delta[:,None]*[1.,-1.]
    lift=clip((gap-22)/38,0,5)
    vel=abs(np.gradient(smooth(x,1.35),axis=0))
    lift+=ease((vel-.115)/.44)*.69
    lift=smooth(lift,1.4)
    h=clip((y.max(1)-pelvis[:,1])/(scale*h0*fac),.14,1.13)
    dip=clip((1-h)*8.32+.16,.04,5.13)+.13*crossing
    # Distinguish airborne beats from camera drift using the planted baseline.
    floor=percentile_filter(y.max(1),79,37)
    jump=clip((floor-y.max(1)-15)/45,0,1.34)*ease((h-.74)/.23)
    lift+=smooth(jump,1.35)[:,None]
    if np.any(conceal):
        # Preserve weight transfer from the visible pelvis in close-ups.
        # At a turn, steps arc around the support rather than sliding sideways.
        w=conceal[:,None]
        quiet=clip(smooth(dx-smooth(dx,12),4),-.65,.65)
        dx+=(quiet*.60-dx*.70)*conceal
        dz*=1-conceal
        spread=1.54+.14*np.sin(quiet)
        pivot=clip(smooth(np.gradient(hy),2)*6,-.75,.75)
        swing=spread[:,None]*[-1,1]
        targetX=swing*np.cos(hy[:,None])+.35*dx[:,None]
        targetZ=-swing*np.sin(hy[:,None])+.31*np.cos(hy[:,None])*[1,-1]
        x=x*(1-w)+w*targetX
        z=z*(1-w)+w*targetZ
        lift=(1-w)*lift+w*clip(pivot[:,None]*[-1,1]+quiet[:,None]*[.31,-.31],0,.62)
        dip=dip*(1-conceal)+(.29+.19*abs(quiet)+.26*abs(pivot))*conceal
        vel=abs(np.gradient(smooth(x,1.35),axis=0))
    if cfg.get("upper"):
        dip=clip(smooth(dip,4)*.2+.12,.12,.46)
        lift[:]=0
        z[:]=0
        x[:]=[-1.79,1.79]
        dz[:]=0
    # A single drift-free anchor for each stationary interval. Rapid steps
    # fall back to the smoothed positions to avoid locking the free foot.
    for j in range(2):
        conf=(lift[:,j]<.20)&(vel[:,j]<.19)&(spin<.29)
        for a,b in np.where(np.diff(np.r_[0,conf,0]))[0].reshape(-1,2):
            if b-a<5:continue
            for value in [x,z]:
                v=value[a:b,j]
                w=ease(np.minimum(np.arange(b-a)+1,np.arange(b-a,0,-1))/3)
                v[:]=v*(1-w)+np.median(v)*w
    x=smooth(x,1.48);z=smooth(z,1.88)
    # Support the trailing foot in crossings even when the camera loses depth.
    delta3=rows(x[:,0]-x[:,1],lift[:,0]-lift[:,1],z[:,0]-z[:,1])
    local=root.inv().apply(delta3)
    close=ease((1.62-abs(local[:,0]))/.87)*ease((2.9-abs(local[:,2]))/1.4)
    for a,b in np.flatnonzero(np.diff(np.r_[0,close>.07,0])).reshape(-1,2):
        v=np.median(local[a:b,2])
        if b-a>1:
            j=0 if v>=0 else 1
            bump=smooth(close*np.exp(-((np.arange(n)-(a+b)*.5)/max(5,b-a))**4),2.45)
            x[:,j]+=np.sin(hy)*bump*2.12
            z[:,j]+=np.cos(hy)*bump*2.12
    # Solve both legs in the same local frame. Lower the hips once if
    # either leg is near full extension, then recompute both chains.
    c=rows(dx,zero,dz)
    L=[]
    for j,side in enumerate('右左'):
        s=2*j-1
        a=np.array([s*.08390105,-5.71766329,-.20551934])
        b=np.array([s*.08246481,-6.12937069,-.80796087])
        hip=np.array([s*1.22072315,0.,0.])-a-b
        foot=rows(x[:,j],lift[:,j],z[:,j])
        target=root.inv().apply(foot-c)-hip
        reach=np.maximum(1,norm(target[:,[0,2]])/8.45)
        target[:,[0,2]]/=reach[:,None]
        req=-(target[:,1]+np.sqrt(np.maximum(4.,(norm(a+b)-.025)**2-target[:,0]**2-target[:,2]**2)))
        dip=np.maximum(dip,req)
        local=root.inv().apply(foot-c)
        # The toe follows the direction of the knee with an outward limit.
        knee=pts[:,14-j,0]-pelvis[:,0]
        extra=(knee/(39*scale)-s*1.08)*.14
        fy=smooth(clip(extra*(1-conceal)*np.cos(hy)+s*.115,-.53,.53)*(1-spin),3.5)
        tip=smooth(clip(lift[:,j]*.25,0,.66),1.35)
        tip=np.minimum(tip,lift[:,j]*.40)
        L.append((side,a,b,target,fy,tip))
    dip=smooth(maximum_filter1d(dip,5),2.05)
    for side,a,b,v,fy,tip in L:
        minimum=-np.sqrt((norm(a+b)-.01)**2-v[:,0]**2-v[:,2]**2)
        dip=np.maximum(dip,minimum-v[:,1])
    c[:,1]=-dip
    for side,a,b,v,fy,tip in L:v[:,1]+=dip
    # Keep a channel for the trailing knee as the other foot crosses it.
    # Only steer the plane of flexion, preserving the ankle targets.
    steer=zero.copy()
    for _ in range(2):
        knees=[]
        lever=zero.copy()
        for j,(side,a,b,v,fy,tip) in enumerate(L):
            t=solve(a,b,v,turn(.88*fy+(2*j-1)*steer).apply([0.,0.,1.]))[0].apply(a)
            knees.append(t+[(2*j-1)*1.054,0,0])
            lever+=norm(np.cross(v,t))/norm(v)
        d=knees[1]-knees[0]
        gap=np.sqrt(np.maximum(0,1.39**2-d[:,1]**2-d[:,2]**2))
        delta=clip((gap-d[:,0])/np.maximum(1.3,lever),0,.54)*ease(gap/.82)
        steer=smooth(clip(steer+delta,0,.57),1.6)
    for j,(side,a,b,v,fy,tip) in enumerate(L):
        thigh,knee=solve(a,b,v,turn(.88*fy+(2*j-1)*steer).apply([0.,0.,1.]))
        bones[side+'足']=thigh
        bones[side+'ひざ']=knee
        bones[side+'足首']=(thigh*knee).inv()*turn(fy)*rx(tip)
    pivot=np.array([0.,0.,.997272])
    pos=(c+root.apply(pivot)-pivot)*11.91/(norm(a)+norm(b))
    print('hip X / depth / sink',*[np.percentile(t,[0,50,100]).round(2) for t in (dx,dz,dip)])
    if opt.get('azimuth'):
        rotation=turn(deg(opt['azimuth']))
        bones['センター']=rotation*bones['センター']
        pos=rotation.apply(pos)
    return pos
