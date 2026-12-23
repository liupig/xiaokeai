"""Fixed-camera, seam, rig and material checks for the exported head."""
from fit import *
from PIL import Image
import hashlib
def read(key):return json.loads((rev/(key+'.json')).read_text('utf8'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def get(A,nm):return next(r for r in A if r[0]==nm)
def section(r,i,axis=2):
 p=pix(r[2]);f=r[3];a,b,c=p[f].transpose(1,0,2)
 s=np.vstack([a,b,c]);t=np.vstack([b,c,a])
 cut=(s[:,axis]>i)!=(t[:,axis]>i);s=s[cut];t=t[cut]
 return s+(t-s)*((i-s[:,axis])/(t[:,axis]-s[:,axis]))[:,None]
def contact(A):
 # Hidden hair and jewelry. At each depth, find the last part of the jaw
 # in front of the throat on a level orthographic profile.
 def width(r,z):
  v=np.vstack([section(t,z) for t in r]);v=v[(v[:,0]<=0)&(v[:,1]>300)&(v[:,1]<780)];v=v[v[:,1].argsort()]
  return np.interp(rows,v[:,1],-v[:,0],left=0,right=0)
 rows=np.arange(365,708)
 f=get(A,'Face_');m=get(A,'02 Face·Mandible')
 ys=[]
 for z in levels:
  fx=width([f,m],z);nx=width([A[0]],z)
  ys.append(int(max(rows[(fx>nx)&(nx>0)])))
 return ys
def area(p,f):
 a,b,c=p[f].transpose(1,0,2)
 return np.cross(b-a,c-a)
def corner(tag):
 # Fixed region high above the colored lip edge in the same untextured render.
 rgb=np.asarray(Image.open(rev/(tag+'-clay-lip.png')))[157:197,256:320,:3]
 l=rgb@np.array([.2126,.7152,.0722])
 return dict(rectXYWH=[256,157,64,40],sd=float(l.std()),p05=float(np.percentile(l,5)),median=float(np.median(l)))
A,b=source('v24');C,B=source('v25')
F,M=get(C,'Face_'),get(C,'02 Face·Mandible')
assert len(A)==len(C) and pickle.dumps(b)==pickle.dumps(B)
assert digest(work/'refined.dat')==digest(work/'look.dat')
unchanged=0;changed=[];geom={};lipMotion={}
for r,t in zip(A,C):
 assert r[:2]==t[:2]
 if pickle.dumps(r)==pickle.dumps(t):unchanged+=1;continue
 assert r[0].startswith(('Face_Mouth','02 Face·Tide')) or r[0] in ('Face_','02 Face·Mandible'),r[0]
 changed.append(t[0])
 if r[0]=='02 Face·Mandible':r=refine(r)
 assert np.array_equal(r[3],t[3]) and r[4]==t[4] and np.array_equal(r[5],t[5])
 assert set(r[7])==set(t[7])
 for tag,(ids,vec) in r[7].items():
  gain={'い':.88,'え':.88,'お':.8}.get(tag,1.)
  assert np.array_equal(t[7][tag][0],ids) and np.array_equal(t[7][tag][1],vec*gain)
 assert np.isfinite(t[2]).all() and np.isfinite(t[6]).all()
 p,q,f=r[2],t[2],t[3];a0=area(p,f);a1=area(q,f)
 assert not (((a0*a1).sum(1)<=0)&(np.linalg.norm(a0,axis=1)>1e-14)).any(),t[0]
 if t[0] in ('Face_','Face_Mouthline','Face_Mouthin','Face_Mouthtooth','Face_Mouthtongue'):
  counts={}
  for tag,(idx,d) in t[-1].items():
   if tag not in ('あ','い','う','え','お','にこり','口閉じ','怒り','困る'):continue
   h=p.copy();k=q.copy();h[idx]+=r[7][tag][1];k[idx]+=d
   before=area(h,f);after=area(k,f)
   if t[0]=='Face_' and tag in 'あいうえお':
    vals={}
    for part,which in ((r,'v24'),(t,'v25')):
     rest=area(part[2],f)
     vals[which]=[]
     for ratio in np.linspace(.1,1.,10):
      pose=part[2].copy();pose[idx]+=ratio*part[7][tag][1]
      vals[which].append(int(((rest*area(pose,f)).sum(1)<0).sum()))
    lipMotion[tag]=vals
   counts[tag]=int((((before*after).sum(1)<0)&(np.linalg.norm(before,axis=1)>1.e-13)).sum())
  geom[t[0]]=counts
print('outer skin rotations over 90 degrees, full vowels',[(k,v['v24'][-1],v['v25'][-1]) for k,v in lipMotion.items()],flush=True)
assert all(max(row['v25'])==0 for row in lipMotion.values())
assert not any(any(d.values()) for d in geom.values()),geom
# Every border edge of the new strip must match an original boundary exactly.
def border(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
 edges,count=np.unique(e,axis=0,return_counts=True)
 assert count.max()<=2
 return edges[count==1]
assert np.array_equal(border(M[3]),border(get(A,'02 Face·Mandible')[3]))
d,j=cKDTree(F[2]).query(M[2][:29])
assert d.max()<1.e-6 and np.max(abs(M[6][:29]-F[6][j]))<1.e-6
for idx,delta in F[7].values():
 a=np.zeros_like(F[2]);a[idx]=delta
 assert np.max(abs(a[j]))<1.e-7
old=get(A,'Face_')
v=pix(old[2]);fixed=(v[:,1]<295)|((v[:,1]>665)&(v[:,2]<390))|((abs(v[:,0])<16)&(v[:,1]<511))
# The outer limits include part of the blending zone. Keep the tip, upper face and central bow exact.
anchors=(v[:,1]<295)|((v[:,1]>687)&(v[:,2]<343))|((abs(v[:,0]-2.45)<14)&(v[:,1]<511))
assert np.max(abs(old[2][anchors]-F[2][anchors])*390)<1.e-6
assert np.array_equal(old[2][v[:,1]>=705],F[2][v[:,1]>=705])
extent=float(np.max(np.linalg.norm((old[2][fixed]-F[2][fixed])*390,axis=1)))
assert extent<.5
levels=np.arange(450,721,15);goal=jawline(levels)
contact0=contact(A);contact1=contact(C)
widths=[np.array([np.ptp(section(x,i,1)[:,0])/2 for i in range(410,701,10)]) for x in (old,F)]
front=float(abs(widths[0]-widths[1]).max())
errors=[float(abs(goal-t).mean()) for t in (contact0,contact1)]
print('Jaw to guide, mean deviation',errors,'max front half-width change',front,flush=True)
assert errors[1]<errors[0] and front<5
light=[corner(tag) for tag in ('v24','v25')]
assert light[1]['sd']<light[0]['sd'] and light[1]['p05']>light[0]['p05']
sha=digest(out/'Daji.pmx')
jaw=dict(modelSHA256=sha,sideDepthPx=levels.tolist(),guideY=goal.round(2).tolist(),v24Y=contact0,v25Y=contact1,meanAbsoluteDeviation=errors,maxFrontHalfWidthShift=front,outerAnchorFalloffMaxPx=extent,originalJawVertices=len(get(A,'02 Face·Mandible')[2]),newJawVertices=len(M[2]),cornerLightV24V25=light,vowelSurfaceCheck=lipMotion,morphReversalsRelativeToV24=geom,mandibleSeamMaxModelUnits=float(d.max()),unchangedParts=unchanged,changed=changed)
(rev/'jaw-fit.json').write_text(json.dumps(jaw,ensure_ascii=False,indent=2),'utf8')
print('corner',light,flush=True)
if '--shape' in sys.argv:sys.exit(0)
for k in ('check-runtime','physics','pmx-lips'):assert read(k)['modelSHA256']==sha
assert read('source-match')['PMXSHA256']==sha and read('source-match')['checkedWeights']==read('check-runtime')['vertices']
assert not read('audit')['missing'] and read('check-runtime')['installedMatches']
oldclips=info('v24');new=info('v25')
assert sha==new['hash'] and oldclips['hash']==digest(root.parent/'v24/runtime/Daji.pmx')
assert new['clips']==oldclips['clips'] and oldclips['names']==new['names']
counts={nm:len(k['frames']) for nm,k in new['clips'].items()}
frames=[f for k in new['clips'].values() for f in k['frames']]
assert len(frames)==681
points=[]
for r,ids in ((F,j),(M,np.arange(29))):
 sample,_,_=skin(r[2],r[4],B,frames);points.append(sample(ids))
worst=np.linalg.norm(points[0]-points[1],axis=2)
assert worst.max()<1e-6
data=dict(modelSHA256=sha,passed=True,bones=len(B),frameCount=len(frames),frames=counts,seamPairs=29,maxPosedGap=float(worst.max()),lipCheck=read('pmx-lips'),vertices=read('check-runtime')['vertices'])
(rev/'joints.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
print('verified',sha,'max gap',worst.max())
