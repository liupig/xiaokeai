import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
def ramp(x,a,b):
 u=np.clip((x-a)/(b-a),0.,1.)
 return u*u*(3.-2.*u)
def unit(x):return x/np.maximum(1.e-12,np.linalg.norm(x,axis=1,keepdims=True))
def edges(f):
 return np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
def smooth_normals(p,f):
 q=np.zeros_like(p);a,b,c=p[f[:,0]],p[f[:,1]],p[f[:,2]]
 face=unit(np.cross(b-a,c-a))
 for j in range(3):
  x,y,z=p[f[:,j]],p[f[:,(j+1)%3]],p[f[:,(j+2)%3]]
  angle=np.arccos(np.clip((unit(y-x)*unit(z-x)).sum(1),-1,1))
  np.add.at(q,f[:,j],face*angle[:,None])
 return unit(q)
def heat(p,f,radius):
 # Lumped-mass finite element diffusion. No Euclidean neighbors across an air gap.
 u,v,c=p[f[:,0]],p[f[:,1]],p[f[:,2]]
 twice=np.maximum(1e-9,np.linalg.norm(np.cross(v-u,c-u),axis=1))
 mass=np.maximum(np.bincount(f.ravel(),weights=np.repeat(twice/6.,3),minlength=len(p)),.000015)
 a,b,d=np.vstack([f[:,[0,1,2]],f[:,[1,2,0]],f[:,[2,0,1]]]).T
 coeff=((p[a]-p[d])*(p[b]-p[d])).sum(1)/np.tile(twice,3)*.5
 G=coo_matrix((np.r_[coeff,coeff],(np.r_[a,b],np.r_[b,a])),shape=(len(p),len(p))).tocsr()
 G.data=np.clip(G.data,0,4.5)
 D=diags(mass)
 H=splu((D+(radius**2)*(diags(G.sum(1).A1)-G)).tocsc())
 def solve(v):return H.solve(D@v)
 return solve
