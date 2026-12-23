"""Bind the lip lining to the actual interpolated face boundary in all poses."""
from sections import np,s
from shape import sm,calc_normal
from finish import unit
from scipy.spatial import cKDTree
def rim(parts):
 face,liner,inside=[next(j for j,r in enumerate(parts) if r[0]==name) for name in ('Face_','Face_Mouthline','Face_Mouthin')]
 F,L,M=[parts[k] for k in (face,liner,inside)]
 # Ordered coarse anchors inherited from V37, one loop on each side of
 # the narrow band between the painted lip and the inside of the mouth.
 A=np.array([154,672,671,948,945,943,611,610,642,641,614,613,631,670,608,607,698,911,181,75,368,151,102,81,149,109,1033,78,450,452,454,180])
 B=np.array([2,1,52,55,39,63,47,54,57,50,49,60,37,36,56,43,42,10,22,12,14,5,4,30,19,18,28,25,15,8,7,21])
 dist,C=cKDTree(M[2]).query(L[2][B]);assert dist.max()<2.e-5 and len(set(C))==32
 f=F[3];e=np.concatenate([f[:,[j,(j+1)%3]] for j in range(3)])
 _,j,c=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True)
 step=dict(e[j[c==1]])
 ring=[A[0]]
 while step[ring[-1]]!=ring[0]:
  assert len(ring)<400
  ring.append(step[ring[-1]])
 idx=[ring.index(k) for k in A]+[len(ring)]
 assert np.min(np.diff(idx))>0
 # Triangulate the strip without skipping any of the fine contour samples.
 nf=[];nr=len(ring);o=F[2][ring]
 for j,(a,b) in enumerate(zip(idx,idx[1:])):
  left=nr+j;right=nr+(j+1)%len(A)
  z=round(.5*(a+b))
  if b-a==1:
   z=a if np.linalg.norm(o[a]-L[2][B[(j+1)%32]])<np.linalg.norm(o[b%nr]-L[2][B[j]]) else b
  for k in range(a,b):nf.append([left if k<z else right,(k+1)%nr,k])
  nf.append([left,right,z%nr])
 nf=np.asarray(nf,dtype='int64')
 def posed(row,key):
  v=row[2].copy()
  if key:
   ids,off=row[-1][key];v[ids]+=off
  return v
 def seal(key=None):
  face=posed(F,key);lining=posed(M,key)
  # The inner vermilion tucks behind its outer edge, including at maximum
  # jaw opening. Make the same correction to the shared oral cavity border.
  m=s(face[A]);x,y,d=m.T
  v=lining[C].copy()
  g=sm(34,15,abs(s(F[2][A])[:,0]))
  v[:,2]+=(((-d+.95)/130)-v[:,2])*g
  lining[C]=v
  return np.vstack([face[ring],v]),lining
 lp,mp=seal()
 lk={};mk={}
 for key in L[-1]:
  q,r=seal(key);lk[key]=(np.arange(len(q)),q-lp)
  ids=np.flatnonzero((abs(r-mp)>1.e-11).any(axis=1));mk[key]=(ids,r[ids]-mp[ids])
 # Normals follow the face into the opening and keep both colour boundaries
 # coincident for all intermediate morph weights.
 nn=unit(np.r_[F[6][ring]*.68+calc_normal(lp,nf)[:nr]*.32,L[6][B]])
 uv=np.r_[F[5][ring],L[5][B]]
 parts[liner]=L[0],L[1],lp,nf,[F[4][i] for i in ring]+[L[4][i] for i in B],uv,nn,lk
 parts[inside]=M[0],M[1],mp,M[3],M[4],M[5],M[6],mk
 print('oral seam vertices:',nr,len(B))
