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
WD=HERE.parent/'out/v15'/str(ID)
cfg=json.loads((WD/'config.json').read_bytes())
opt=json.loads((HERE/'takes.json').read_bytes())[str(ID)]
r0=np.load(WD/'rt.npy')
m0=np.load(WD/'mp.npy')
start=int(round(cfg.get('start',0)*30))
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
ok=np.isfinite(m0).all(axis=(1,2))&(abs(m0[:,23:25,0].mean(1)-r0[:,11:13,0].mean(1))<.10)&valid
rt=interpolate(r0,valid)
mp=interpolate(m0,ok)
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
scale=clip(smooth(percentile_filter(rise,78,85),19)/251,.85,1.12)
if ID==6:
    # Camera push-ins are not sudden changes in body proportions.
    scale=clip(smooth(percentile_filter(rise,65,47),10)/251,.68,1.65)
    for a,b in [(19,26),(74,85.6),(132.25,143.8)]:
        w=ease((secs-a+.46)/.68)*ease((b+.46-secs)/.68)
        # Lower legs are behind the screen. Anchor on a narrow stance while
        # keeping the visible arms, rib cage and head in their recorded poses.
        for j in range(2):
            x=pelvis[:,0]+(1-2*j)*1.28*scale*39
            y=pelvis[:,1]+scale*h0*fac*.95
            pts[:,15+j,:]+=w[:,None]*(rows(x,y)-pts[:,15+j,:])
            world[:,27+j,2]*=1-w
arm_len=arm*fac
shwidth=np.percentile(abs(pts[:,5,0]-pts[:,6,0]),91)
hpwidth=np.percentile(abs(pts[:,11,0]-pts[:,12,0]),91)
spins=opt.get('turns',[])
spin=np.maximum.reduce([zero]+[np.exp(-((secs-c)/.44)**4) for c,d in spins])
def getyaw(j,k,width):
    v=world[:,j]-world[:,j+1]
    raw=np.arctan2(-v[:,2],v[:,0])
    delta=(pts[:,k,0]-pts[:,k+1,0])/(width*scale)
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
    if ID==6:
        # Prevent isolated detector front/back swaps along the prop edges.
        unwrapped=heading+clip(relative(unwrapped,heading),-1.41,1.41)
        for at,d in spins:
            w=abs(secs-at)<.43
            unwrapped[w]=heading[w]+phi[w]
        for a,b,d in opt.get('faces',[]):
            w=(secs>=a)&(secs<=b)
            unwrapped[w]=heading[w]+d*np.arccos(clip(delta[w],-1,1))
        unwrapped=smooth(med(unwrapped,7),2.8)
    return smooth(med(unwrapped,5),2.26)
ty=getyaw(11,5,shwidth)
hy=getyaw(23,11,hpwidth)
hy=ty+clip(relative(hy,ty),-.84,.84)*.78
root=turn(hy)
# Camera pitch and estimated shape perspective from the two collar landmarks.
tilt=clip(smooth(np.arctan2(pelvis[:,0]-chest[:,0],rise),2),-.6,.6)
shoulder_tilt=smooth(np.arctan2(pts[:,6,1]-pts[:,5,1],np.maximum(105,abs(pts[:,5,0]-pts[:,6,0]))),2)
roll=clip(tilt*.85+shoulder_tilt*.34,-.64,.64)*(1-.5*spin)
pitch=clip(smooth((world[:,11:13,2].mean(1)-.047)*1.46,3),-.25,.43)*(1-.85*spin)
torso=rz(roll)*rx(pitch)*turn(ty)
tw=(root.inv()*torso).as_rotvec()
bones={'センター':root,'全ての親':R.identity(n),'下半身':R.identity(n),
       '上半身':R.from_rotvec(tw*.57),'上半身2':R.from_rotvec(tw*.43)}
eye=world[:,7]-world[:,8]
ear=np.arctan2(-eye[:,2],eye[:,0])
face=clip(smooth(relative(ear,ty)*(1-spin),2.4),-.88,.88)
look=clip(smooth((world[:,7:9,1].mean(1)-world[:,0,1]-.018)*4,2.6),-.42,.47)
lean=np.arctan2(pts[:,2,1]-pts[:,1,1],np.maximum(26,pts[:,1,0]-pts[:,2,0]))
head_roll=clip(smooth(lean*(1-spin)-roll*.79,2.2),-.56,.56)
neck=clean(rz(head_roll)*turn(face)*rx(look-.32*pitch),1.4).as_rotvec()
bones.update({'首':R.from_rotvec(neck*.37),'頭':R.from_rotvec(neck*.63)})

def roots():
    # Estimate support intervals from relative shoe height, foreshortening
    # and velocity. Heel height is independent of the platform camera.
    main=smooth(pelvis[:,0],2.3)
    dx=(main-np.median(main))/(40*scale)
    dx-=smooth(dx,47)*opt.get('follow',.38)
    dx=5.9*np.tanh(dx/6.6)
    if ID==6:dx=smooth(dx,6)*.78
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
    dip=clip((1-h)*7.8+.16,.04,4.35)+.13*crossing
    # Distinguish airborne beats from camera drift using the planted baseline.
    floor=percentile_filter(y.max(1),79,37)
    jump=clip((floor-y.max(1)-15)/45,0,1.34)*ease((h-.74)/.23)
    lift+=smooth(jump,1.35)[:,None]
    if ID==3:
        # Start on the right knee, left sole planted, then unfold.
        w=ease((5.53-secs)/1.18)
        dip=dip*(1-w)+w*5.65
        for j in range(2):
            x[:,j]+=w*(dx+(-1.48 if j==0 else 1.52)-x[:,j])
            z[:,j]+=w*(dz+(-4.98 if j==0 else 4.85)-z[:,j])
            lift[:,j]*=1-w
    if ID==6:
        dip=np.minimum(dip,2.55)
        lift=np.minimum(lift,2.15)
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
    if ID==6:
        x=smooth(x,3.6);z=smooth(z,3.4);lift=smooth(lift,3.5);dip=smooth(dip,3.3)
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
    if ID==6:
        # Widen the step around the ankle crossover as the dancer turns back.
        stride=1.10*np.exp(-((np.arange(n)-1773)/7.6)**2)
        x+=np.outer(stride*np.cos(hy),[-1,1])
        z+=np.outer(stride*np.sin(hy),[1,-1])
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
        fy=smooth(clip(extra*np.cos(hy)+s*.115,-.53,.53)*(1-spin),3.5)
        tip=smooth(clip(lift[:,j]*.25,0,.66),1.35)
        tip=np.minimum(tip,lift[:,j]*.40)
        if ID==3 and j==0:tip+=ease((5.45-secs)/1.0)*1.05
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
    if ID==3:steer+=.48*np.exp(-((np.arange(n)-1598)/5.7)**2)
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
    if ID==3:
        # Make room for the free knee before the high leg lift.
        steer+=.295*np.exp(-((np.arange(n)-1598)/4.05)**2)
    for j,(side,a,b,v,fy,tip) in enumerate(L):
        thigh,knee=solve(a,b,v,turn(.88*fy+(2*j-1)*steer).apply([0.,0.,1.]))
        bones[side+'足']=thigh
        bones[side+'ひざ']=knee
        bones[side+'足首']=(thigh*knee).inv()*turn(fy)*rx(tip)
    pivot=np.array([0.,0.,.997272])
    pos=(c+root.apply(pivot)-pivot)*11.91/(norm(a)+norm(b))
    print('hip X / depth / sink',*[np.percentile(t,[0,50,100]).round(2) for t in (dx,dz,dip)])
    return pos
