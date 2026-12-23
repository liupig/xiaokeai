"""Compare the actual imported hair skinning, the frozen V16 parts, and the rebuilt blend."""
from common import *
from collections import defaultdict
import json,hashlib
def read(n):return json.loads((rev/n).read_text('utf8'))
A,B=pickle.load(open(root.parent/'v16/work/look.dat','rb'));P,bones=load('look.dat')
orig=read('groom.json')['unchangedMeshes']
assert len(B)==len(bones)
for a,b in zip(B,bones):assert a[:2]==b[:2] and np.array_equal(a[2],b[2])
old=iter(A)
def exact(a,b):
 if isinstance(a,dict):return a.keys()==b.keys() and all(exact(a[k],b[k]) for k in a)
 if isinstance(a,(list,tuple)):return len(a)==len(b) and all(exact(c,d) for c,d in zip(a,b))
 if isinstance(a,np.ndarray):return np.array_equal(a,b)
 return a==b
for row in P[:orig]:
 while True:
  a=next(old)
  if a[0]==row[0]:break
  assert a[0].startswith('03 Hair·')
 assert exact(a,row),row[0]
assert all(a[0].startswith('03 Hair·') for a in old)
assert all(a[0].startswith('03 Hair·') and a[1]=='Hair' for a in P[orig:])
assert all((root.parent/'v16/runtime/textures'/f.name).read_bytes()==f.read_bytes() for f in (out/'textures').glob('*.png'))
src=Path((work/'asset.txt').read_text('utf8'));m=pmx.load(str(src))
groups=defaultdict(list)
for j,r in enumerate(P):groups[r[1]].append((j,r))
start=0;maxd=0;count=0;ids=set()
for k in sorted(groups,key=lambda k:k=='Chiffon'):
 for j,r in groups[k]:
  if j>=orig:
   for a,v in zip(r[4],m.vertices[start:start+len(r[2])]):
    w=v.weight
    real=([1.] if w.type==0 else [w.weights[0],1.-w.weights[0]] if w.type==1 else w.weights)
    assert [i for i,_ in a]==w.bones[:len(a)]
    ids.update(i for i,_ in a)
    tot=sum(z for i,z in a)
    maxd=max(maxd,max(abs(z/tot-b) for (_,z),b in zip(a,real)))
    count+=1
  start+=len(r[2])
assert maxd<1.e-6 and count==read('groom.json')['newHairVertices'] and set(range(245,255))<=ids
assert read('check-blender.json')['Daji']['vertices']==start==read('check-runtime.json')['vertices']
assert not any(row['intersections'] for row in read('clearance.json').values())
for file in (root/'Daji.blend',root/'01-Daji-clay.blend'):assert file.is_file()
report=dict(unchangedParts=orig,checkedNewHairVertices=count,usedBones=sorted(ids),largestWeightDifference=maxd,modelSHA256=hashlib.sha256(src.read_bytes()).hexdigest())
assert report['modelSHA256']==read('source-match.json')['PMXSHA256']
print(report);(rev/'weights.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
