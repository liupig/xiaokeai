"""Verify the frontal lock, expression borders and silhouette after local refinement."""
from sections import *
from scipy.spatial import cKDTree
import json
old,B=prior('look.dat');new,C=load('look.dat')
assert len(B)==len(C) and len(old)==len(new)
assert all(i[0:2]==j[0:2] and np.array_equal(i[2],j[2]) for i,j in zip(B,C))
changed=[];tags=set()
for a,b in zip(old,new):
 assert a[:2]==b[:2] and set(a[-1])==set(b[-1])
 assert all(np.isfinite(b[i]).all() for i in (2,5,6))
 assert np.min(b[3])>=0 and np.max(b[3])<len(b[2]) and len(b[4])==len(b[2])
 if not np.array_equal(a[2],b[2]):changed.append(b[0])
 else:
  assert np.array_equal(a[3],b[3]) and np.array_equal(a[5],b[5]) and np.array_equal(a[6],b[6])
 for tag,(idx,dp) in b[-1].items():
  assert np.isfinite(dp).all() and len(dp)==len(idx)
  assert idx.min()>=0 and idx.max()<len(b[2]);tags.add(tag)
assert set(changed)=={'Face_','Face_Mouthin','Face_Mouthline','Face_Mouthtooth','Face_Mouthtongue'}
def part(P,name):return next(t for t in P if t[0]==name)
a=part(old,'Face_');b=part(new,'Face_')
v=s(a[2]);u=s(b[2][:len(v)])
x,y,d=v.T;oral=(abs(x)<37)&(y>=414)&(y<451)&(d>127)
assert np.max(abs(v[oral,:2]-u[oral,:2]))<1.e-8
assert np.max(abs(v[y<403]-u[y<403]))<1.e-8
assert np.max(abs(v[:,:2]-u[:,:2]))<1.75
def gaps(P):
 face=part(P,'Face_');ring=part(P,'Face_Mouthline');mouth=part(P,'Face_Mouthin')
 def pose(row,tag,t):
  p=row[2].copy()
  if tag:
   I,D=row[-1][tag];p[I]+=D*t
  return p
 g=np.zeros(2)
 h=len(ring[2])-32
 for l,(row,w) in enumerate([(face,slice(0,h)),(mouth,slice(h,None))]):
  dist,idx=cKDTree(row[2]).query(ring[2][w])
  assert len(np.unique(idx))==len(idx)
  for tag in 'あいうえお':
   for weight in [0.,.25,.5,.75,1.]:
    d=pose(row,tag,weight)[idx]-pose(ring,tag,weight)[w]
    g[l]=max(g[l],np.linalg.norm(d,axis=1).max())
 assert max(g)<1.e-9
 return dict(outer=h,inner=32,maximumGapPMX=float(max(g)),weightsPerVowel=5)
def contour(P):
 # Compare the angles of successive 5-unit chords at the cheek/chin junction.
 T=front(P);T=T[(T[:,:,1].max(1)>425)&(T[:,:,2].max(1)>92)]
 secs=[section(T,y+.001) for y in range(440,483)]
 report={}
 for angle in (45,-45,53,-53,90,-90):
  r=np.radians(angle)
  ux=np.cos(r)*np.sign(angle);ud=abs(np.sin(r))
  profile=np.array([(sec[:,0]*ux+sec[:,2]*ud).max() for sec in secs])
  slope=np.degrees(np.arctan((profile[5:]-profile[:-5])/5))
  bend=np.abs(slope[5:]-slope[:-5])
  report[str(angle)]=round(float(bend.max()),3)
 return report
result=dict(unchangedMeshes=len(new)-len(changed),changed=changed,bones=len(B),expressions=sorted(tags),
 originalLipVertices=int(oral.sum()),lipMaxXYChange=float(np.abs(v[oral,:2]-u[oral,:2]).max()),
 beforeFaceVertices=len(a[2]),afterFaceVertices=len(b[2]),maxOriginalFaceXYShift=(abs(v[:,:2]-u[:,:2]).max(axis=0)).round(5).tolist(),
 lipSeam=gaps(new),largestTurnDegrees=dict(V8=contour(old),V9=contour(new)),
 method='Orthographic silhouette. Largest direction change between adjacent five-unit chords, lower lip through middle chin, rows 440–482. One unit is 1/130 PMX. Same views and pose in V8 and V9.')
(rev/'alignment.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
print(result)
