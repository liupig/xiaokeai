"""Validate actual BDEF1 and BDEF2 records of every new head-hair vertex after import."""
from common import *
import json,collections
src=Path((work/'asset.txt').read_text('utf8'))
parts,bones=load('look.dat')
m=pmx.load(str(src))
n0=json.loads((rev/'groom.json').read_text('utf8'))['unchanged']
by=collections.defaultdict(list)
for j,r in enumerate(parts):by[r[1]].append((j,r))
start=0;counts=collections.Counter();delta=0
for k in sorted(by,key=lambda name:name=='Chiffon'):
 for idx,r in by[k]:
  if idx>=n0:
   for x,W in enumerate(r[4]):
    v=m.vertices[start+x];bw=v.weight
    assert bw.type in [0,1] and bw.bones==[t[0] for t in W]
    values=[1.] if bw.type==0 else [bw.weights[0],1.-bw.weights[0]]
    for val,(_,expected) in zip(values,W):delta=max(delta,abs(expected-val))
    counts['+'.join(bones[j][0] for j in bw.bones)]+=1
  start+=len(r[2])
assert start==len(m.vertices)
assert delta<1e-6 and counts['頭+银发右-1'] and counts['頭+银发左-1']
poses=json.loads((rev/'clearance.json').read_text('utf8'))
assert len(poses)==8 and not any(p['contacts'] for p in poses.values())
assert max(abs(d) for d in poses['7']['tipDeltaHeadSpace'])<1e-5
assert max(abs(d) for d in poses['2']['tipDeltaHeadSpace'])>.02
data=dict(vertexCount=sum(counts.values()),maxWeightError=delta,bindings=counts,contactSamples=len(poses))
(rev/'bindings.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
print(data)
