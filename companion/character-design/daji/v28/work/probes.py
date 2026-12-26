from common import *
from collections import defaultdict
import json
parts,b=load('look.dat')
group=defaultdict(list)
for r in parts:group[r[1]].append(r)
idx={};start=0
anchors=json.loads((work/'anchor-rings.json').read_text('utf8'))
for mat in sorted(group,key=lambda k:k=='Chiffon'):
 for r in group[mat]:
  p=r[2];name=r[0]
  if '耳底' in name:
   ids=np.arange(len(p));label='fox'+name[-1]
  elif name=='02 Face·Ear':
   label='pinna'+('左' if p[0,0]>0 else '右')
   ids=np.asarray(anchors[label[-1]])
  else:
   start+=len(p);continue
  assert all(r[4][i]==[(23,1.)] for i in ids)
  idx[label]=(start+ids).tolist()
  start+=len(p)
assert len(idx)==4
(work/'temp/anchors.json').write_text(json.dumps(idx,ensure_ascii=False),'utf8')
