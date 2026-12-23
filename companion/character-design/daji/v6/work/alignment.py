"""Check reference-plane measurements, expression support and unchanged V5 parts."""
from face5 import *
from face6 import last
from collections import Counter
from hashlib import sha256
def same(a,b):
 if isinstance(a,(list,tuple)):
  return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
 if isinstance(a,dict):
  return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
 return np.array_equal(a,b)
def unchanged(L):
 return [r for r in L if not r[0].startswith(('Face_','Eye_','02 Face·','03 Hair·Fringe','03 Hair·Brow silk'))]
old,orig_rig=last('look.dat')
new,rig=load('look.dat')
assert same(rig,orig_rig)
untouched=unchanged(new)
assert same(untouched,unchanged(old))
def inspect(P):
 data={}
 for name,k,p,f,w,uv,n,K in P:
  if name not in ['Face_','Face_Eyelash','Face_Mouthline','Eye_','Face_Eyebrow','02 Face·V6 Upper fans','02 Face·V6 Lower fans']:continue
  assert np.isfinite(p).all() and f.min()>=0 and f.max()<len(p)
  x,y,z=screen(p).T
  d={'points':len(p),'morphs':list(K.keys())}
  if name=='Eye_':
   centres=[x[np.argmin(np.linalg.norm(uv-.5,axis=1)+(x*side<0))] for side in [-1,1]]
   d.update(pupilSeparationPx=round(float(centres[1]-centres[0]),3),irisWidthPx=round(float(np.mean([np.ptp(x[x*side>0]) for side in [-1,1]])),2))
  if name=='Face_Mouthline':d.update(widthPx=round(float(np.ptp(x)),2),averageRow=round(float(y.mean()),2))
  if name=='Face_':d.update(chinRow=round(float(y.max()),2))
  for key,(ids,delta) in K.items():
   assert ids.min()>=0 and ids.max()<len(p) and np.isfinite(p[ids]+delta).all()
  data[name]=d
 return data
data={'view':'frontal orthographic, 0 yaw, 0 pitch','drawingPixelsPerUnit':130,'skeletonMatchesV5':True,'unmodifiedObjectsOutsideFaceAndFringe':len(untouched),'before':inspect(old),'after':inspect(new)}
assert set(data['after']['Face_Eyelash']['morphs'])==set(data['after']['02 Face·V6 Upper fans']['morphs'])
assert set(data['after']['Face_Eyelash']['morphs'])==set(data['after']['02 Face·V6 Lower fans']['morphs'])
assert set(data['after']['Face_Mouthline']['morphs'])==set('あいうえお')
(rev/'alignment.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
print(len(untouched),'objects outside face and fringe match V5, including weighting and morphs.')
