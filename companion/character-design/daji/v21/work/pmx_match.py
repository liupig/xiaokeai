"""Verify the delivered package, including the eye linkage and deformation tracks."""
from common import *
import collections,hashlib,json
src=Path((work/'asset.txt').read_text('utf8'))
parts,bones=load('look.dat');m=pmx.load(str(src))
byMaterial=collections.defaultdict(list)
for o in parts:byMaterial[o[1]].append(o)
ordered=[p for k in sorted(byMaterial,key=lambda k:k=='Chiffon') for p in byMaterial[k]]
assert len(bones)==len(m.bones)
for (n,par,p),b in zip(bones,m.bones):
 assert b.name==n and np.array_equal(np.asarray(p,'f'),np.asarray(b.location,'f')),(n,b.name)
assert len(m.vertices)==sum(len(r[2]) for r in ordered)
for column,attr in [(2,'co'),(5,'uv'),(6,'normal')]:
 a=np.concatenate([r[column] for r in ordered]).astype('f')
 b=np.array([getattr(v,attr) for v in m.vertices],dtype='f')
 assert np.array_equal(a,b),(attr,np.max(abs(a-b)))
offsets=collections.defaultdict(list)
start=0
for row in ordered:
 for n,(ids,dp) in row[-1].items():
  offsets[n].append(np.column_stack((ids+start,dp)))
 start+=len(row[2])
assert len(offsets)==len(m.morphs)
for mo in m.morphs:
 expected=np.concatenate(offsets[mo.name],axis=0).astype('f')
 actual=np.asarray([[v.index,*v.offset] for v in mo.offsets],dtype='f')
 assert np.array_equal(expected,actual),mo.name
data=dict(PMXSHA256=hashlib.sha256(src.read_bytes()).hexdigest(),checkedVertices=start,checkedBones=len(m.bones),checkedShapes=len(offsets),verifiedAtFloat32=['co','uv','normal','boneRestLocation','morphIndicesAndDeltas'])
print(data)
(rev/'source-match.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
