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
def side(P):
 # The two face UV islands and the jaw share locations but not vertex indices.
 # Smooth only the temple to neck transition in object space, across all three surfaces.
 f=next(r for r in P if r[0]=='Face_')
 j=next(r for r in P if r[0]=='02 Face·Mandible')
 v=np.vstack([s(f[2]),s(j[2])]);x,y,d=v.T
 n=np.vstack([f[6],j[6]])
 m=(d<136)&(y>241)
 vertices=v[m];nr=n[m]
 dist,idx=cKDTree(vertices).query(vertices,k=38)
 w=np.exp(-(dist/17.)**2)
 # Decrease influence of dense sections of the main shell.
 w*=np.minimum(1.,np.maximum(.02,dist[idx,6]**2/37))
 for _ in range(3):nr=unit((w[:,:,None]*nr[idx]).sum(1))
 amt=sm(268,333,y[m])*sm(129,85,d[m])*sm(-36,-3,d[m])
 n[m]=unit(mix(n[m],nr,amt[:,None]))
 f[6][:]=n[:len(f[2])];j[6][:]=n[len(f[2]):]
 # Hide the inner scalp cap under the temple. Preserve the actual hair meshes and ear shapes.
 cap=next(r for r in P if r[0]=='QingyiScalp')
 x,y,d=s(cap[2]).T
 fade=sm(275,338,y)*sm(-48,-7,d)*sm(86,50,d)
 cap[2][:,0]*=1-.18*fade
 cap[2][:,1]+=.17*fade*sm(371,421,y)
 temples(P)
 project_crest(P)


def temples(P):
 j=next(r for r in P if r[0]=='02 Face·Mandible')
 f=next(r for r in P if r[0]=='Face_')
 for col,sign in [(0,-1),(28,1)]:
  # Continue the top two edges of the cheek shell into the hairline.
  row=np.arange(19)*29+col
  p0=s(j[2][row])
  target=np.array([[sign*121.5,285.1,61.7],[sign*123,259.3,73.4]])
  ids=cKDTree(s(f[2])).query(target)[1]
  ramp=s(f[2][ids]);ps=[p0];ns=[j[6][row]];us=[j[5][row]]
  for h,n in zip(ramp,f[6][ids]):
   delta=h-p0[0]
   q=p0+delta
   q[:,0]+=sign*np.linspace(0,4,len(q))
   ps.append(q)
   ns.append(unit(mix(j[6][row],np.tile(n,(19,1)),.32)))
   us.append(j[5][row]+[0.,-.012*len(ps)])
  pos=np.vstack(ps)
  p=np.stack([pos[:,0]/130,20.46+(344-pos[:,1])/130,-pos[:,2]/130],1)
  tri=np.array([face for k in range(2) for v in range(18) for a in [19*k+v] for face in [(a,a+1,a+20),(a,a+20,a+19)]])
  normals=np.vstack(ns)
  if (np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])*normals[tri[:,0]]).sum()<0:tri=tri[:,::-1]
  P.append(('02 Face·Temple '+('L' if sign>0 else 'R'),'Face',p,tri,[j[4][i] for i in row]*3,np.vstack(us),normals,{}))
