"""Compare the final result against the exact V9 rest mesh and poses."""
from sections import *
from scipy.spatial import cKDTree
import json
old,B=prior('look.dat');new,C=load('look.dat')
assert len(B)==len(C) and len(old)==len(new)
assert all(i[0:2]==j[0:2] and np.array_equal(i[2],j[2]) for i,j in zip(B,C))
changed=[];poses=set();mins={};shifts={};fixed=0
def norm(f,p):
 a,b,c=p[f].transpose(1,0,2)
 return np.cross(b-a,c-a)
for a,b in zip(old,new):
 name=a[0]
 assert a[:2]==b[:2] and set(a[-1])==set(b[-1])
 assert np.array_equal(a[3],b[3]) and np.array_equal(a[5],b[5]) and a[4]==b[4]
 for tag,(idx,dp) in b[-1].items():
  assert np.array_equal(a[-1][tag][0],idx) and np.array_equal(a[-1][tag][1],dp)
  poses.add(tag)
 if name not in ('Face_','02 Face·Mandible'):
  assert np.array_equal(a[2],b[2]) and np.array_equal(a[6],b[6])
  fixed+=len(a[2]);continue
 p,q=a[2],b[2];f=b[3];v=s(p);u=s(q)
 assert np.isfinite(q).all() and np.isfinite(b[6]).all()
 assert (abs(u[v[:,1]<=449.8]-v[v[:,1]<=449.8])).max()<1e-7
 mask=np.linalg.norm(q-p,axis=1)>1.e-10
 fixed+=int((~mask).sum())
 shifts[name]=dict(vertices=int(mask.sum()),minRow=round(float(v[mask,1].min()),2),maxDisplacementXYZ=abs(u-v).max(axis=0).round(3).tolist())
 changed.append(name)
 n0=norm(f,p);n1=norm(f,q)
 l0=np.linalg.norm(n0,axis=1);l1=np.linalg.norm(n1,axis=1)
 t=mask[f].any(axis=1)
 cosine=((n0*n1).sum(1)/np.maximum(1.e-18,l0*l1))[t]
 assert cosine.min()>.01,(name,cosine.min())
 mins[name]=dict(worstNormalDot=round(float(cosine.min()),4),minAreaRatio=round(float((l1[t]/l0[t]).min()),4))
def part(P,name):return next(t for t in P if t[0]==name)
def measure(P):
 f=part(P,'Face_');m=part(P,'02 Face·Mandible')
 d,i=cKDTree(f[2]).query(m[2][:29])
 assert d.max()<1.e-7
 assert all(f[4][k]==m[4][j] for j,k in enumerate(i))
 assert all(not np.intersect1d(idx,i).size for idx,_ in f[-1].values())
 assert all(not np.intersect1d(idx,np.arange(29)).size for idx,_ in m[-1].values())
 pos=s(f[2]);low=pos[pos[:,1].argmax()]
 centre=s(part(P,'Face_Mouthline')[2]); lip=centre[abs(centre[:,0])<3,1]
 T=front(P);T=T[(T[:,:,1].max(1)>428)&(T[:,:,2].max(1)>88)]
 z=lambda y:round(float(sample(T,y,[0])[0]),3)
 return dict(chinBottom=low.round(3).tolist(),lowerFaceHeight=round(float(low[1]-np.mean(lip)),3),
 depthByRow={y:z(y) for y in [450,455,460,465,470,475,480,484]},
 maxJawSeamGap=float(d.max()),jawBoundaryPairs=29,jawBoundaryEqualWeights=True,jawBoundaryUnchangedByMorphs=True)
a=measure(old);b=measure(new)
under=s(part(new,'02 Face·Mandible')[2]).reshape(19,29,3)[:12,14,1]
assert (np.diff(under)<0).all()
result=dict(underJawRows=under.round(3).tolist(),changedMeshes=changed,untouchedMeshes=len(new)-len(changed),fixedVertices=fixed,chinChanges=shifts,
 triangles=mins,unchangedTopologyUVWeights=True,unchangedExpressionOffsets=sorted(poses),bones=len(B),
 V9=a,V10=b,mouthToChinReductionPercent=round(100*(1-b['lowerFaceHeight']/a['lowerFaceHeight']),2),
 method='Study coordinates are 130 units per PMX length. Height measured from the mean of the central lip-line vertices to the lowest chin point. Identical neutral pose.')
(rev/'alignment.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
print(result)
