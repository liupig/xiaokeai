"""Measure V11 and V12 projections in the two original head-sheet frames.
Traces are sparse hand readings of the design, not identification scores.
"""
from sections import *
from scipy.spatial import cKDTree
import json
old,B=prior('look.dat');new,C=load('look.dat')
assert len(B)==len(C) and len(old)==len(new)
for index,(i,j) in enumerate(zip(B,C)):
 assert i[:2]==j[:2]
 delta=np.array(j[2])-i[2]
 assert np.allclose(delta,[0,0,16.85/130.] if index in range(25,37) else [0,0,0],atol=1e-10)
changed=[];poses=set();quality={};fixed=0
def norm(f,p):
 a,b,c=p[f].transpose(1,0,2)
 return np.cross(b-a,c-a)
for index,(a,b) in enumerate(zip(old,new)):
 name=a[0]
 assert a[0]==b[0] and set(a[-1])==set(b[-1])
 assert a[1]==b[1] or a[1]=='Skin' and b[1]=='EarSkin' and name.startswith('02 Face·')
 assert np.array_equal(a[3],b[3])
 if name=='Torso':
  for j,(u,v) in enumerate(zip(a[4],b[4])):
   if u==v:continue
   assert set(dict(v))<={22,23} and abs(sum(w for _,w in v)-1)<1e-7
   assert 411<s(a[2][j:j+1])[0,1]<512
 else:assert a[4]==b[4]
 assert np.array_equal(a[5],b[5])
 for tag,(idx,dp) in b[-1].items():
  assert np.isfinite(dp).all() and len(idx)==len(dp)
  poses.add(tag)
 if np.array_equal(a[2],b[2]):
  fixed+=len(a[2]);continue
 assert name.startswith(('Face_','Eye_','02 Face·','03 Hair·','06 Jewels·','Torso','05 Swim·Moon halter'))
 if name in ('Face_Eyelash','Face_Eyebrow','Eye_','Face_Eyewhite','Face_Mouthline'):
  assert np.array_equal(a[2][:,:2],b[2][:,:2])
 if name=='Torso':
  region=s(a[2])[:,1]>=596
  assert np.array_equal(a[2][region].astype('f'),b[2][region].astype('f'))
 p,q=a[2],b[2];f=b[3]
 assert np.isfinite(q).all() and np.isfinite(b[6]).all()
 changed.append(name)
 n0=norm(f,p);n1=norm(f,q)
 l0=np.linalg.norm(n0,axis=1);l1=np.linalg.norm(n1,axis=1)
 ok=l0>1.e-14
 cosine=(n0*n1).sum(1)[ok]/(l0[ok]*l1[ok])
 quality[str(index)+' '+name]=dict(minDot=round(float(cosine.min()),4),flips=int(sum(cosine<=0)),minAreaRatio=round(float((l1[ok]/l0[ok]).min()),4))
 assert quality[str(index)+' '+name]['flips']==0,(name,quality[str(index)+' '+name])
def part(P,name):return next(t for t in P if t[0]==name)
# Ordered from jaw angle to the chin, Y and mean half-width in design units.
jaw=np.array([[410,90.4],[420,88.6],[430,83.65],[436.7,79.7],[443.3,75.5],[448.3,70.7],[453.3,66.2],[458.3,60.75],[463.3,55.0],[468.3,48.6],[473.3,42.0],[478.3,34.7],[483.3,27.3],[488.3,19.75],[493.3,11.6],[495,7.3],[496,0]])
profile=np.array([[232,302],[215,326],[193,352],[171,370],[149,383],[146,391],[150,403],[161,420],[180,437],[201,450],[208,460],[211,474],[207,489],[199,502],[205,515],[215,528],[231,536],[226,549],[222,563],[225,577],[237,587],[246,595],[251,608],[252,622],[251,642],[249,660],[251,677],[257,694],[267,705],[281,712],[301,715],[318,714],[345,711],[372,706],[402,701],[436,698]])
def dense(curve):
 curve=np.asarray(curve)
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curve,axis=0),axis=1))]
 return np.column_stack([np.interp(np.arange(0,d[-1],.45),d,c) for c in curve.T])
def compare(ref,proj):
 a,b=dense(ref),dense(proj)
 dist=cKDTree(b).query(a)[0]
 return dict(meanPx=round(float(dist.mean()),2),p95Px=round(float(np.percentile(dist,95)),2),worstPx=round(float(dist.max()),2))
def measure(P):
 f=part(P,'Face_');m=part(P,'02 Face·Mandible')
 d,i=cKDTree(f[2]).query(m[2][:29]);assert d.max()<1.e-7
 assert all(f[4][k]==m[4][j] for j,k in enumerate(i))
 assert all(not np.intersect1d(idx,i).size for idx,_ in f[-1].values())
 assert all(not np.intersect1d(idx,np.arange(29)).size for idx,_ in m[-1].values())
 pos=s(f[2]);low=pos[pos[:,1].argmax()]
 T=front(P);T=T[(T[:,:,1].max(1)>354)&(T[:,:,2].max(1)>59)]
 frontPts=[];sidePts=[]
 for y in np.arange(357.011,low[1],.38):
  q=section(T,y)
  if len(q)==0:continue
  if y>406:frontPts.append([(q[:,0].max()-q[:,0].min())*1.5,3*(y-260)])
  sidePts.append([717-3*q[:,2].max(),3*(y-260)])
 frontPts.append([0,3*(low[1]-260)])
 sidePts.append([717-3*low[2],3*(low[1]-260)])
 for z in np.arange(low[2]-.1,86,-.4):
  q=section(T[:,:,[0,2,1]],z)
  sidePts.append([717-3*z,3*(q[:,2].max()-260)])
 fp=3*np.c_[jaw[:,1],jaw[:,0]-260]
 return dict(chin=low.round(2).tolist(),frontJaw=compare(fp,frontPts),sideNoseToJaw=compare(profile,sidePts),maxJawGap=float(d.max()),jawPairs=len(i))
report=dict(method='Mean nearest outline distance from traced design to neutral mesh projection at 918 by 783. Same camera for both versions. 3 pixels per head unit. Front trace averages left and right. Side trace includes the underside. No hairstyle, texture, lighting, or aesthetic scoring.',referenceJaw=jaw.tolist(),referenceSide=profile.tolist(),V11=measure(old),V12=measure(new),updatedMeshes=changed,fixedMeshCount=len(old)-len(changed),meshQuality=quality,shapes=sorted(poses),bones=len(B))
(rev/'alignment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(report['V11'],report['V12'])
