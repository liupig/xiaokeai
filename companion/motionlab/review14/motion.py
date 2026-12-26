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
WD=HERE.parent/'out/v14'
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
start=204
stop=2174
idx=np.clip(np.arange(start,stop+1)-180,0,2166-180)
secs=(start+np.arange(len(idx)))/30
n=len(idx)
zero=np.zeros(n)
rt=np.load(WD/'rt.npy')[idx]
mp=np.load(WD/'mp.npy')[idx]
room=np.load(WD/'room.npy')[idx]
pts=smooth(med(rt[:,:,:2],3),1.05)
world=smooth(med(mp[:,:,4:]*[1,-1,-1],3),1.28)
pelvis=pts[:,11:13].mean(1)
chest=pts[:,5:7].mean(1)
rise=pelvis[:,1]-chest[:,1]
scale=clip(smooth(percentile_filter(rise,68,55),15)/253,.87,1.13)
# The digital pan is visible on the curtain. Attenuate the perspective shift.
wall=smooth(med(room[:,0],9),3.8)
floor=smooth(med(clip(room[:,1],780,925),9),4.5)
spins=[(19.54,1),(25.94,-1),(35.88,1),(46.36,1),(64.57,1)]
spin=np.maximum.reduce([np.exp(-((secs-c)/.42)**4) for c,_ in spins])
def getyaw(j,k,width):
    v=world[:,j]-world[:,j+1]
    raw=np.arctan2(-v[:,2],v[:,0])
    # Use observed foreshortening and the direction of each turn while
    # the face is occluded. This avoids a jump between front and back labels.
    unwrapped=raw.copy()
    for at,d in spins:
        w=np.abs(secs-at)<.39
        x=clip((pts[:,k,0]-pts[:,k+1,0])/(width*scale),-1,1)
        a=np.arccos(x)
        sign=np.where(secs<at,1,-1)*d
        unwrapped[w]=(sign*a)[w]
    return smooth(np.unwrap(unwrapped),2.15)
ty=getyaw(11,5,161)
hy=getyaw(23,11,103)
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
    dx=(pelvis[:,0]-915-(wall-200)*.78)/(40*scale)
    dx=smooth(dx,2.15)*.87
    dx-=np.median(dx)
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
    dist=smooth((y.max(1)-floor-190)*.020,12)
    dz=clip(dist,-1.55,1.55)
    z=dz[:,None]+sep[:,None]*[.5,-.5]
    delta=(y[:,1]-y[:,0]+sep*5.1)
    gap=delta[:,None]*[1.,-1.]
    lift=clip((gap-22)/38,0,5)
    vel=abs(np.gradient(smooth(x,1.35),axis=0))
    lift+=ease((vel-.115)/.44)*.69
    lift=smooth(lift,1.4)
    h=clip((y.max(1)-pelvis[:,1])/(scale*398),.65,1.13)
    dip=clip((1-h)*6.5+.12,.04,1.76)
    # The camera crops the last step and the fade covers the last few frames.
    dip+=ease((secs-71.51)/.47)*(.18-dip)
    dip+=.13*crossing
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
    # The right shoe travels over the planted left on two quick passes.
    # Keep its toe clear in the middle of the swing. On the two slower
    # passes, move the free shoe forward before transferring weight.
    def pass_at(f,width):return np.exp(-((np.arange(n)-f)/width)**2)
    lift[:,0]+=1.84*pass_at(362,3.9)+1.99*pass_at(602,4.7)
    space=2.95*pass_at(1087,6.4)+2.96*pass_at(1951,5.7)
    x[:,0]+=np.sin(hy)*space
    z[:,0]+=np.cos(hy)*space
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
        req=-(target[:,1]+np.sqrt(np.maximum(4.,(norm(a+b)-.025)**2-target[:,0]**2-target[:,2]**2)))
        dip=np.maximum(dip,req)
        local=root.inv().apply(foot-c)
        # The toe follows the direction of the knee with an outward limit.
        knee=pts[:,14-j,0]-pelvis[:,0]
        extra=(knee/(39*scale)-s*1.08)*.14
        fy=smooth(clip(extra*np.cos(hy)+s*.115,-.53,.53)*(1-spin),3.5)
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
    return pos
