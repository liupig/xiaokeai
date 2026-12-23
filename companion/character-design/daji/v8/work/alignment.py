"""Check V8 and the V7 front at identical scale, then compare depth with V37."""
from sections import *
from scipy.spatial import cKDTree
import json
old,B=prior('look.dat');new,C=load('look.dat');orig=load('native.dat')[0]
assert (len(B),len(old))==(len(C),len(new))
assert all(i[0:2]==j[0:2] and np.array_equal(i[2],j[2]) for i,j in zip(B,C))
n=constant=0;shift=[];tags=set()
for a,b in zip(old,new):
 assert a[:2]==b[:2] and np.array_equal(a[3],b[3])
 assert set(a[-1].keys())==set(b[-1].keys())
 assert all(np.isfinite(b[i]).all() for i in (2,5,6))
 assert np.array_equal(a[5],b[5])
 for tag,(idx,dp) in b[-1].items():
  assert np.isfinite(dp).all() and len(dp)==len(idx)
  tags.add(tag)
 v=s(a[2]);u=s(b[2]);x,y,d=v.T
 if a[0].startswith(('Face_','Eye_','02 Face·V','02 Face·Tide')):
  mask=((y>294)&(y<397)&(d>105))|((y>394)&(y<450)&(abs(x)<38)&(d>125))
  if mask.any():
   shift.append(np.abs(v[mask,:2]-u[mask,:2]).max());n+=int(mask.sum())
 if a[0]=='Torso':
  assert np.max(abs(u[y>=515]-v[y>=515]))<1.e-7
 if np.max(abs(v-u))<1.e-7:constant+=1
assert max(shift)<1.e-6
f=next(r for r in new if r[0]=='Face_');j=next(r for r in new if r[0]=='02 Face·Mandible')
gap=cKDTree(f[2]).query(j[2][:29])[0].max()
assert gap<1.e-7
def profile(P,source=False):
 T=front(P)
 def depth(y,x=0):
  return float(sample(T,y,(x,))[0])
 def apex(ymin,ymax):
  return max(float(section(T,y+.001)[:,2].max()) for y in np.arange(ymin,ymax,.33))
 m=s(next(r for r in P if r[0]=='Face_Mouthline')[2])
 corner=m[m[:,0].argmax(),2]
 lip=apex(414,422) if source else apex(421,429)
 tip=apex(378,399);chin=depth(464 if source else 472)
 return {k:round(float(v),2) for k,v in dict(bridge=depth(349),tip=tip,upperLip=lip,corner=corner,chin=chin,tipToChin=tip-chin,upperLipToCorner=lip-corner).items()}
profs={label:profile(P,label=='V37') for label,P in [('V37',orig),('V7',old),('V8',new)]}
result=dict(measurement='Orthographic head space. Positive depth faces forward. V37 scaled uniformly, no expression. Vertical feature rows follow each face.',profiles=profs,sampledFrontalVertices=n,maxXYDelta=round(float(max(shift)),8),seamGap=float(gap),sameTopology=True,unchangedMeshes=constant,bones=len(B),expressions=sorted(tags))
(rev/'alignment.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(result)
