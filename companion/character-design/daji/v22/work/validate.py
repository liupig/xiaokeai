"""Check the revised wrist patch and compare identical motion timelines with the installed baseline."""
from measure import *
import hashlib

def read(name):
 return json.loads((rev/(name+'.json')).read_text('utf8'))
def edges(f):
 return np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0,return_counts=True)
def radius(p,b):
 return np.minimum(*[np.linalg.norm(p-b[j][2],axis=1) for j in [52,88]])
def bend(p,f,W,B):
 angles=[-30,-18,-9,9,18,30]
 frames=[]
 for t in angles:
  frame={}
  for k,s in [(0,-1),(36,1)]:
   # Same Blender-space axes used for the controlled close-ups, mapped to Three.
   def setrot(i,axis,deg):
    x,y,z=axis
    q=Rot.from_rotvec(np.array([x,z,-y])*np.radians(deg)/np.linalg.norm(axis))
    frame[str(i+k)]=[*q.as_quat(),0,0,0]
   setrot(47,(.93,-.3*s,.23*s),-t)
   setrot(52,(.75,.60*s,-.13*s),t)
   for d in [59,63,67,71]:
    for a in range(3):setrot(d+a,(-.636,-s*.758,.09*s),t*(1 if a==1 else .65))
  frames.append(frame)
 sample,_,_=skin(p,W,B,frames)
 e,_=edges(f);d=radius(p,B)
 e=e[(d[e]<.49).all(1)]
 lengths=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)
 ok=lengths>.008
 ids,idx=np.unique(e[ok],return_inverse=True);idx=idx.reshape(-1,2)
 xyz=sample(ids)
 ratios=np.linalg.norm(xyz[:,idx[:,0]]-xyz[:,idx[:,1]],axis=2)/lengths[ok]
 return dict(zip(map(str,angles),ratios.max(axis=1).round(4).tolist()))

a,A=source('v21');c,C=source('v22')
assert len(a)==len(c) and pickle.dumps(A)==pickle.dumps(C)
_,_,p,f,W,uv,n,_=a[0];_,_,P,F,w,U,N,_=c[0]
assert np.array_equal(P[:len(p)][radius(p,A)>.75],p[radius(p,A)>.75])
legs=np.flatnonzero(p[:,1]<10.25)
assert all(np.array_equal(x[legs],y[legs]) for x,y in [(p,P),(n,N),(uv,U)])
assert all(W[j]==w[j] for j in legs)
assert np.array_equal(f[p[f,1].max(axis=1)<10.25],F[P[F,1].max(axis=1)<10.25])
for x,y in zip(a[1:],c[1:]):
 if pickle.dumps(x)==pickle.dumps(y):continue
 assert x[0].startswith('06 Jewels·') and all(a0==[(83,1.)] and a1==[(84,1.)] for a0,a1 in zip(x[4],y[4]))
 assert [k for k in range(len(x)) if pickle.dumps(x[k])!=pickle.dumps(y[k])]==[4]
e,count=edges(F);d=radius(P,C);wrist=(d[e]<.66).all(1)
assert np.all(count[wrist]==2),Counter(count[wrist])
assert all(0<len(w[j])<=4 and abs(sum(v for _,v in w[j])-1)<1.e-5 and all(0<=i<len(C) and 0<v<=1 for i,v in w[j]) for j in np.where(d<.66)[0])
raw=info('v22')
frames=lambda data:{k:len(v['frames']) for k,v in data['clips'].items()}
assert frames(raw)==frames(info('v21')) and len(frames(raw))==7
modelHash=hashlib.sha256((out/'Daji.pmx').read_bytes()).hexdigest()
assert raw['hash']==modelHash==read('check-runtime')['modelSHA256']==read('source-match')['PMXSHA256']==read('pmx-lips')['modelSHA256']
assert not read('audit')['missing'] and read('check-runtime')['installedMatches']
prev=read('v21-motion');now=read('v22-motion')
peaks={j:[max(m[1] for m in t[j].values()) for t in [prev,now]] for j in prev}
for j in ('wrist','elbow','fingers'):assert peaks[j][1]<peaks[j][0],(j,peaks[j])
for j in ('ankle','toes','knee'):
 for act in frames(raw):assert prev[j][act][:4]==now[j][act][:4],(j,act)
before=bend(p,f,W,A);after=bend(P,F,w,C)
print('Controlled wrist peak before / after',before,after)
assert all(after[k]<before[k] for k in before)
report=dict(modelSHA256=modelHash,passed=True,frames=frames(raw),frameCount=sum(frames(raw).values()),originalLegVerticesUnchanged=len(legs),bonesUnchanged=len(C),twoSidedWristEdges=int(wrist.sum()),peakEdgeLengthOverRestV21V22=peaks,controlledWristPeakByDegrees={'v21':before,'v22':after},edgeLengthThresholdPMX=.008)
(rev/'joints.json').write_text(json.dumps(report,indent=2),'utf8')
print(peaks)
