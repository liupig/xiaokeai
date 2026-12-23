"""Orthographic checks against V6. Depth values are reported at the same camera scale."""
from sections import *
import json
from scipy.spatial import cKDTree
src,before=prior('look.dat')
P,after=load('look.dat')
assert len(before)==len(after) and all(a[0:2]==b[0:2] and np.allclose(a[2],b[2]) for a,b in zip(before,after))
delta2=[];nonface=0;keys=set()
for a,b in zip(src,P):
 assert a[0:2]==b[0:2] and np.array_equal(a[3],b[3])
 if a[0].startswith(('Face_', 'Eye_', '02 Face·V')):
  x,y,d=s(a[2]).T
  mask=(y>301)&(y<448)&(d>110)&((y<421)|((abs(x)<38)&(d>142)))
  if np.any(mask):delta2.extend(np.linalg.norm(s(b[2])[mask,:2]-s(a[2])[mask,:2],axis=1))
 elif not a[0].startswith(('QingyiScalp','02 Face·Orbit','02 Face·Mandible','02 Face·Tide')):
  assert np.array_equal(a[2],b[2]),a[0]
  nonface+=1
 assert set(a[-1])==set(b[-1])
 for k,(idx,dv) in b[-1].items():
  keys.add(k)
  assert len(idx)==len(dv) and (idx>=0).all() and (idx<len(b[2])).all() and np.isfinite(dv).all()
for r in P:
 assert all(np.isfinite(r[i]).all() for i in (2,5,6))
 assert r[3].min()>=0 and r[3].max()<len(r[2])
print(max(delta2));assert max(delta2)<1.e-4
def profile(parts):
 T=front(parts)
 def at(y,x=0):return round(float(sample(T,y,us=[x])[0]),3)
 result=dict(root=at(344),orbitalRim=at(355,40),cheek=at(377,50),tip=max(at(y) for y in np.arange(384,397,.25)),subnasale=at(411),upperLip=at(426.9),lowerLip=at(443),fold=at(459),chin=at(470))
 result.update(tipToRoot=round(result['tip']-result['root'],2),upperLipToChin=round(result['upperLip']-result['chin'],2),lipToFold=round(result['lowerLip']-result['fold'],2))
 return result
old,new=profile(src),profile(P)
for key in ('tipToRoot','upperLipToChin','lipToFold'):assert 0<new[key]<old[key]
j=next(r for r in P if r[0]=='02 Face·Mandible');face=next(r for r in P if r[0]=='Face_')
seam=float(cKDTree(face[2]).query(j[2][:29])[0].max());assert seam<1.e-6
results=dict(axes='Front-frame units, 130 units per model unit. Depth toward viewer is positive. Midline samples except orbital rim and cheek.',v6=old,v7=new,maxFrontalXYShiftRoundoff=round(float(max(delta2)),7),frontalSamples=len(delta2),otherMeshesUnchanged=nonface,bonesUnchanged=len(before),mandibleSeamGap=round(seam,9),morphs=sorted(keys),templeStrips=len(P)-len(src))
(rev/'comparison.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
print(results)
