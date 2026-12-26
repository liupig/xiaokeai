"""Pilot foot placement solver. All lengths are in the authoring rig's MMD units."""
import numpy as np
from scipy.spatial.transform import Rotation as R
from lower import A1,A2,L1,L2
from rig import curve

def solve(score,f,meta):
    i,keys=meta
    end=score.end
    def path(*k):return curve(f,k,0.)
    def band(a,b,c,d):return path((a,0),(b,1),(c,1),(d,0))
    def pulse(a,b,c):return path((a,0),(b,1),(c,0))
    def unit(v):return v/np.linalg.norm(v,axis=1)[:,None]
    center=curve(f,keys,(0,0,0)); center[:,1]*=-1
    root=R.identity(len(f))
    rotations={'全ての親':root.as_quat(),'センター':root.as_quat()}
    for j,side in enumerate(('右','左')):
        sign=1 if j else -1
        ankle=np.tile([sign*1.2,0.,0.],(len(f),1))
        pole=np.tile([0.,0.,1.],(len(f),1))
        foot=R.identity(len(f))
        if i==117:
            # One shoe remains in full contact while the opposite toe clears the floor.
            for t in (16+23*j,62+23*j):
                ankle[:,1]+=1.08*pulse(t-9,t,t+10)
                ankle[:,2]+=path((t-9,0),(t-5,-.44),(t+4,.75),(t+10,0))
                foot=foot*R.from_euler('x',10*pulse(t-9,t-4,t+1)-5*pulse(t+1,t+5,t+10),degrees=True)
        elif i in (124,264):
            # Fold the shins only once the body is low. Open them again before rising.
            # Keep the weight on the opposite leg until that foot is planted.
            fold=band(48+j*11,69+j*11,end-71-j*10,end-48-j*11)
            angle=band(12,59,end-59,end-12)
            ankle[:,0]+=(-sign*1.62)*fold
            ankle[:,2]+=(.60 if j==0 else -.12)*fold
            ankle[:,1]+=(.10 if j==0 else .18)*fold
            ankle[:,1]+=(.39 if j==0 else .75)*(pulse(48+j*11,59+j*11,70+j*11)+pulse(end-70-j*10,end-59-j*10,end-48-j*10))
            pole[:,0]=sign*angle*1.36
            pole[:,1]=-.16*angle
            pole[:,2]=1-.01*angle
            goal=R.from_euler('YXY',[sign*55,-84,sign*88],degrees=True)*R.from_euler('x',162+sign*3,degrees=True)
            roll=band(38+j*5,68+j*8,end-70-j*8,end-39-j*5)
            foot=R.from_rotvec(roll[:,None]*goal.as_rotvec())
        hip=center+np.array([sign*1.2,11.85,1.02])
        to=ankle-hip
        d=np.linalg.norm(to,axis=1)
        assert min(d)>abs(L2-L1)+.1 and max(d)<L1+L2+.012,(i,side,min(d),max(d))
        d=np.clip(d,abs(L1-L2)+1e-4,L1+L2)
        y=-unit(to)
        x=unit(np.cross(y,pole))
        basis=R.from_matrix(np.stack((x,y,np.cross(x,y)),axis=2))
        a=np.arccos(np.clip((d*d+L1*L1-L2*L2)/(2*d*L1),-1,1))
        b=np.arccos(np.clip((d*d+L2*L2-L1*L1)/(2*d*L2),-1,1))
        thigh=basis*R.from_euler('x',A1-a)
        knee=R.from_euler('x',a+b+A2-A1)
        footrot=(thigh*knee).inv()*foot
        for bone,rotation in [('足',thigh),('ひざ',knee),('足首',footrot)]:
            rotations[side+bone]=rotation.as_quat()
    return rotations,{'センター':center}
