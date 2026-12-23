"""Compare unmodified groups to V17, including per-vertex rig weights and morph targets."""
from common import *
import json,hashlib
old=root.parent/'v17'
a,A=pickle.load(open(old/'work/look.dat','rb'));p,B=load('look.dat')
def untouched(r):
 return not r[0].startswith(('05 Swim','06 Jewels','07 Veil'))
L=[r for r in a if untouched(r)];R=[r for r in p if untouched(r)]
assert len(L)==len(R)
for x,y in zip(L,R):
 assert x[:2]==y[:2] and all(np.array_equal(x[i],y[i]) for i in (2,3,5,6)),x[0]
 assert x[4]==y[4]
 assert x[7].keys()==y[7].keys()
 for name,(indices,delta) in x[7].items():
  assert np.array_equal(indices,y[7][name][0]) and np.array_equal(delta,y[7][name][1])
assert len(A)==len(B)
for x,y in zip(A,B):assert x[:2]==y[:2] and np.array_equal(x[2],y[2])
assert (old/'work/finalrig.pkl').read_bytes()==(work/'finalrig.pkl').read_bytes()
unchanged=[]
for tex in (old/'runtime/textures').glob('*.png'):
 assert tex.read_bytes()==(out/'textures'/tex.name).read_bytes()
 unchanged.append(tex.name)
report=dict(source='V17',meshGroups=len(L),preservedVertices=sum(len(r[2]) for r in L),unchangedTextures=unchanged,bones=len(A),preservedChannels=['coordinates','triangles','weights','uv','normals','morphs','rig'],protected=['face','hair','body','hands','ears','tail fur'])
(rev/'continuity.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(report)
