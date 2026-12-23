"""Check the shoulders against the same V22 motions and verify the hand/foot regression."""
from measure import *
import hashlib
def read(name):return json.loads((rev/(name+'.json')).read_text('utf8'))
A,b=source('v22');C,B=source('v23')
before=info('v22');new=info('v23')
assert len(A)==len(C) and len(B)==len(b)+2 and pickle.dumps(list(b))==pickle.dumps(B[:len(b)])
assert all(pickle.dumps(x)==pickle.dumps(y) for x,y in zip(A[1:],C[1:]))
_,_,p,f,w,uv,n,_=A[0];_,_,q,F,W,U,N,_=C[0]
assert np.array_equal(f,F) and np.array_equal(uv,U)
changed=np.any(p!=q,axis=1)|np.any(n!=N,axis=1)|np.array([i!=j for i,j in zip(w,W)])
assert np.all((p[changed,1]>15.92)&(np.abs(p[changed,0])>.34)&(p[changed,1]<19.34))
assert all(1<=len(W[i])<=4 and abs(sum(y for _,y in W[i])-1)<1.e-6 for i in np.where(changed)[0])
assert np.all(np.isfinite(q)) and np.all(np.isfinite(N))
assert all(sum(j in dict(row) for row in W)>100 for j in (40,76,265,266))
sha=hashlib.sha256((out/'Daji.pmx').read_bytes()).hexdigest()
assert sha==new['hash']==read('source-match')['PMXSHA256']
for name in ('check-runtime','pmx-lips','physics'):assert read(name)['modelSHA256']==sha
assert read('source-match')['checkedWeights']==read('check-runtime')['vertices']
assert not read('audit')['missing'] and read('check-runtime')['installedMatches']
assert before['hash']==hashlib.sha256((root.parent/'v22/runtime/Daji.pmx').read_bytes()).hexdigest()
frames={k:len(v['frames']) for k,v in new['clips'].items()}
assert frames=={k:len(v['frames']) for k,v in before['clips'].items()} and len(frames)==7
errors={}
for k,d in new['clips'].items():
 old=before['clips'][k]['frames']
 for f0,f1 in zip(old,d['frames']):
  assert f0=={j:q for j,q in f1.items() if int(j)<265},k
 def rot(j):return Rot.from_quat([row.get(str(j),[0,0,0,1])[:4] for row in d['frames']])
 for driver,guide in [(42,265),(78,266)]:
  expected=Rot.from_rotvec(rot(driver).as_rotvec()*.405)
  errors[k+'-'+str(guide)]=float(np.degrees((expected.inv()*rot(guide)).magnitude()).max())
assert max(errors.values())<.01
prev=read('v22-motion');now=read('v23-motion')
peaks={j:[max(m[1] for m in t[j].values()) for t in (prev,now)] for j in prev}
for j in ('ankle','toes','knee','fingers','wrist','elbow','forearm'):
 assert prev[j]==now[j],j
assert peaks['armpit'][1]<peaks['armpit'][0]
# Project the upper shoulder contour into chest coordinates. Quantify upward humps above the
# lowest previous sample, moving out from the neck to the upper arm in each idle frame.
def outline(P,W,bones,clips):
 sample,T,R=skin(P,W,bones,clips['clips']['idle']['frames'])
 scores=[]
 for s in (-1,1):
  sel=np.where((P[:,0]*s>.42)&(P[:,0]*s<2.74)&(P[:,1]>17.)&(P[:,1]<19.3)&(abs(P[:,2]-.2)<.8))[0]
  x=(sample(sel)-T[:,21,None])*[1,1,-1]
  local=np.einsum('fki,fij->fkj',x,R[:,21])
  profile=np.stack([np.where(abs(local[:,:,0]*s-x)<.055,local[:,:,1],-10).max(axis=1) for x in np.arange(.8,2.105,.06)],axis=1)
  assert np.all(profile>0)
  bumps=(profile-np.minimum.accumulate(profile,axis=1)).max(1)
  scores.append(dict(max=round(float(bumps.max()),4),mean=round(float(bumps.mean()),4),peakFrame=int(bumps.argmax())))
 return scores
outline0=outline(p,w,b,before);outline1=outline(q,W,B,new)
print('idle humps (right, left)',outline0,outline1)
assert all(v['max']<u['max'] and v['mean']<u['mean'] for u,v in zip(outline0,outline1))
report=dict(modelSHA256=sha,passed=True,frames=frames,frameCount=sum(frames.values()),previousBonesUnchanged=len(b),newHelpers=new['names'][-2:],maxHelperErrorDegrees=max(errors.values()),untouchedNonTorsoParts=len(A)-1,editedVertices=int(changed.sum()),peakEdgeLengthOverRestV22V23=peaks,edgeLengthThresholdPMX=.008,idleUpperContourRisePMX={'v22':outline0,'v23':outline1})
(rev/'joints.json').write_text(json.dumps(report,indent=2),'utf8')
print(peaks)
