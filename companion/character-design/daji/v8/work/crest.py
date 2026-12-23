from sections import *
from scipy.spatial import cKDTree
from shape import sm,mix
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1.e-12)
def project_crest(P):
 # Anchor each vertex to the deformed skin, including the narrow top of the mark.
 T=front(P)
 T=T[(T[:,:,0].max(1)>47)&(T[:,:,1].max(1)>340)&(T[:,:,1].min(1)<441)&(T[:,:,2].max(1)>56)]
 a,b,c=T[:,0],T[:,1],T[:,2]
 d=b-a;e=c-a;det=d[:,0]*e[:,1]-d[:,1]*e[:,0];det[abs(det)<1.e-9]=np.nan
 for j,r in enumerate(r for r in P if r[0].startswith('02 Face·Tide')):
  p=r[2];x,y,z=s(p).T
  D=x[:,None]-a[:,0];E=y[:,None]-a[:,1]
  u=(D*e[:,1]-E*e[:,0])/det;v=(E*d[:,0]-D*d[:,1])/det
  Z=a[:,2]+u*d[:,2]+v*e[:,2];Z[(u<0)|(v<0)|(u+v>1)]=-np.inf
  skin=np.nanmax(Z,axis=1);assert np.isfinite(skin).all()
  p[:,2]=-(skin+.515+.057*j)/130
