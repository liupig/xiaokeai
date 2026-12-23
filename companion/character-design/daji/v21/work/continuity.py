"""Compare unmodified groups to V20, including per-vertex rig weights and morph targets."""
from common import *
import json,hashlib
old=root.parent/'v20'
a,A=pickle.load(open(old/'work/look.dat','rb'));p,B=load('look.dat')
def untouched(r):
 return not r[0].startswith(('04 Ears·','03 Hair·Ear silk','03 Hair·Ear tuft ends','03 Hair·Soft inner plume','03 Hair·Temple feather'))
L=[r for r in a if untouched(r)];R=[r for r in p if untouched(r)]
assert len(L)==len(R)
for x,y in zip(L,R):
 assert x[:2]==y[:2] and all(np.array_equal(x[i],y[i]) for i in (2,3,5,6)),x[0]
 assert x[4]==y[4]
 assert x[7].keys()==y[7].keys()
 for name,(indices,delta) in x[7].items():
  assert np.array_equal(indices,y[7][name][0]) and np.array_equal(delta,y[7][name][1])
assert len(B)==len(A)+10
for i,(x,y) in enumerate(zip(A,B)):
 if i not in (215,216):assert x[:2]==y[:2] and np.array_equal(x[2],y[2])
a0=pickle.load(open(old/'work/finalrig.pkl','rb'));b0=load('finalrig.pkl')
for key in ['rigids','joints']:
 seq=getattr(a0,key)
 assert all(vars(x)==vars(y) for x,y in zip(seq,getattr(b0,key)))
unchanged=[]
for tex in (old/'runtime/textures').glob('*.png'):
 if tex.name=='Tip.png':continue
 assert tex.read_bytes()==(out/'textures'/tex.name).read_bytes()
 unchanged.append(tex.name)
report=dict(source='V20',meshGroups=len(L),preservedVertices=sum(len(r[2]) for r in L),unchangedTextures=unchanged,bones=len(B),preservedBones=len(A)-2,preservedBodies=len(a0.rigids),preservedJoints=len(a0.joints),preservedChannels=['coordinates','triangles','weights','uv','normals','morphs','non-ear rig'],protected=['face','all hair except ear tufts','swimwear','body','hands','tail fur','veil','jewels'])
(rev/'continuity.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(report)
