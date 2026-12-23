"""Check the two shared borders on the PMX the importer actually produced."""
from common import *
from scipy.spatial import cKDTree
from collections import defaultdict
import json,hashlib
model=Path((work/'asset.txt').read_text('utf8'))
m=pmx.load(str(model));parts,_=load('look.dat')
group=defaultdict(list)
for r in parts:group[r[1]].append(r)
offset={};base=0
for k in sorted(group,key=lambda z:z=='Chiffon'):
 for r in group[k]:
  if r[0] in ('Face_','Face_Mouthin','Face_Mouthline'):
   offset[r[0]]=np.arange(len(r[2]))+base
  base+=len(r[2])
assert base==len(m.vertices)
outer,inner,line=[offset[n] for n in ('Face_','Face_Mouthin','Face_Mouthline')]
p=np.asarray([v.co for v in m.vertices])
a=outer[cKDTree(p[outer]).query(p[line[:-32]])[1]]
b=inner[cKDTree(p[inner]).query(p[line[-32:]])[1]]
pair=np.r_[a,b]
assert len(set(pair))==len(line)
assert all(m.vertices[i].weight.bones==m.vertices[j].weight.bones for i,j in zip(pair,line))
gap={}
for mo in m.morphs:
 if mo.name not in ['あ','い','う','え','お','口閉じ','にこり','怒り','困る']:continue
 field=np.zeros_like(p)
 for v in mo.offsets:field[v.index]=v.offset
 gap[mo.name]=max(float(np.linalg.norm((p[line]+t*field[line])-(p[pair]+t*field[pair]),axis=1).max()) for t in np.linspace(0,1,11))
assert len(gap)==9 and max(gap.values())<1.e-6
report=dict(modelSHA256=hashlib.sha256(model.read_bytes()).hexdigest(),samplesPerShape=11,pairs=len(pair),sameBones=True,maxGapByShape=gap)
(rev/'pmx-lips.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(report)
