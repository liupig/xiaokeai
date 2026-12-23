"""Daji V24. Same motion data, protected body parts and silhouette, fewer abrupt surface turns."""
from curvature import *
import hashlib
def read(name):return json.loads((rev/(name+'.json')).read_text('utf8'))
A,b=source('v23');C,B=source('v24')
before=info('v23');new=info('v24')
assert len(A)==len(C) and pickle.dumps(b)==pickle.dumps(B)
assert all(pickle.dumps(x)==pickle.dumps(y) for x,y in zip(A[1:],C[1:]))
_,_,p,f,w,uv,n,k=A[0];_,_,q,F,W,U,N,K=C[0]
assert pickle.dumps(k)==pickle.dumps(K) and np.array_equal(uv,U[:len(p)])
assert len(F)-len(f)==2*(len(q)-len(p))
assert np.isfinite(q).all() and np.isfinite(N).all()
assert np.max(abs(np.linalg.norm(N,axis=1)-1))<1e-5
changed=np.any(p!=q[:len(p)],axis=1)|np.any(n!=N[:len(p)],axis=1)|np.array([i!=j for i,j in zip(w,W)])
protected=((abs(p[:,0])>2.7)&(p[:,1]<13.38))|(p[:,1]<=1.72)|(p[:,1]>=19.05)
for j in ('fingers','wrist','ankle','toes'):
 protected|=mark(p,b)[j]
assert not changed[protected].any()
assert np.all((q[len(p):,1]>1.70)&(q[len(p):,1]<10.7)&(abs(q[len(p):,0])<2.66))
assert all(1<=len(row)<=4 and abs(sum(y for _,y in row)-1)<1.e-5 for row in W)
assert info('v23')['clips']==info('v24')['clips'] and info('v23')['names']==info('v24')['names']
sha=hashlib.sha256((out/'Daji.pmx').read_bytes()).hexdigest()
assert sha==new['hash']==read('source-match')['PMXSHA256']
assert before['hash']==hashlib.sha256((root.parent/'v23/runtime/Daji.pmx').read_bytes()).hexdigest()
for name in ('check-runtime','pmx-lips','physics','shoulder-constraints'):assert read(name)['modelSHA256']==sha
assert read('source-match')['checkedWeights']==read('check-runtime')['vertices']
assert not read('audit')['missing'] and read('check-runtime')['installedMatches']
assert max(read('shoulder-constraints')['angleErrorsDegrees'].values())<.1
frames={k:len(v['frames']) for k,v in new['clips'].items()}
assert len(frames)==7 and sum(frames.values())==681
prev=read('v23-motion');now=read('v24-motion')
peaks={j:[max(m[1] for m in t[j].values()) for t in (prev,now)] for j in prev}
print('edge peaks',peaks,flush=True)
for j in ('ankle','toes','fingers','wrist'):
 assert prev[j]==now[j],j
mask=region(p)
smooth={'v23':creases(p,f,w,n,b,before,mask),'v24':creases(q,F,W,N,B,new,np.pad(mask,(0,len(q)-len(p))))}
for field in ('normalDegrees','faceDegrees'):
 for pose,row in smooth['v24'][field].items():
  a0=smooth['v23'][field][pose]
  assert row['count']==a0['count'] and row['p95']<a0['p95'] and row['above8']<a0['above8'],(field,pose)
 print(field,[s[field]['pooled'] for s in smooth.values()],flush=True)
thigh={'v23':hip(p,f,n),'v24':hip(q,F,N)}
assert thigh['v24']['oppositeNormals']==thigh['v24']['tinyFaces']==0
outline0=outline(p,w,b,before);outline1=outline(q,W,B,new)
assert all(v['max']<=u['max'] and v['mean']<=u['mean'] for u,v in zip(outline0,outline1))
report=dict(modelSHA256=sha,passed=True,frames=frames,frameCount=sum(frames.values()),bonesUnchanged=len(b),untouchedNonTorsoParts=len(A)-1,protectedOriginalVertices=int(protected.sum()),editedVertices=int(changed.sum()),legVerticesAdded=len(q)-len(p),peakEdgeLengthOverRestV23V24=peaks,edgeLengthThresholdPMX=.008,idleUpperContourRisePMX={'v23':outline0,'v24':outline1},shoulderAngles=smooth,upperThighStrip=thigh)
(rev/'joints.json').write_text(json.dumps(report,indent=2),'utf8')
print('Verified',sha,flush=True)
