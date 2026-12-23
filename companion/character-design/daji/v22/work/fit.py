"""Refit the two wrist bridges, then distribute rotations over the surface."""
from measure import source
from common import *
from scipy.sparse import coo_matrix,diags
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot
from collections import defaultdict
import json,shutil
parts,B=source('v21');base=root.parent/'v21/work'
rig=pickle.load(open(base/'finalrig.pkl','rb'))
orig=pickle.load(open(root.parent/'v4/work/core.pkl','rb'))
P=np.array([b[2] for b in B])
p,f,W,uv,n=parts[0][2:7];p=p.copy();n=n.copy();uv=uv.copy()
assert parts[0][0]=='Torso' and not parts[0][-1]
size=len(p);side={}
def unit(q):return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1.e-10)
def smooth(x):
 t=np.clip(x,0,1);return t*t*(3-2*t)
def basis(v,d):
 u=unit(np.asarray(v));z=unit(np.cross(u,d));return np.stack((u,np.cross(z,u),z),1)
def edges(f):return np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
def normals(p,f):
 q=np.zeros_like(p);a,b,c=p[f[:,0]],p[f[:,1]],p[f[:,2]]
 face=np.cross(b-a,c-a)
 for k in range(3):np.add.at(q,f[:,k],face)
 return unit(q)
def cut(p,f,uv,W,keep):
 # Red/green refinement. Each marked edge has just one new vertex on both neighboring faces.
 e=edges(f);e=e[keep[e].all(1)]
 keys={tuple(map(int,t)):i+len(p) for i,t in enumerate(e)}
 def midpoint(a,b):return keys.get((min(a,b),max(a,b)))
 new=[];sel=keep[f].sum(1)>=2
 for a,b,c in f[sel]:
  x,y,z=midpoint(a,b),midpoint(b,c),midpoint(c,a)
  if x!=None and y!=None and z!=None:new.extend([(a,x,z),(x,b,y),(z,y,c),(x,y,z)])
  elif x!=None:new.extend([(a,x,c),(x,b,c)])
  elif y!=None:new.extend([(b,y,a),(y,c,a)])
  else:new.extend([(c,z,b),(z,a,b)])
 for i,j in e:
  a=defaultdict(float)
  for b,w in W[i]+W[j]:a[b]+=w*.5
  W.append(list(a.items()))
 return np.vstack([p,p[e].mean(1)]),np.vstack([f[~sel],new]),np.vstack([uv,uv[e].mean(1)]),W
def matrix(p,f,exp):
 e=edges(f);i,j=np.vstack([e,e[:,::-1]]).T
 dist=np.linalg.norm(p[i]-p[j],axis=1)
 t=coo_matrix((1/np.maximum(.007,dist)**exp,(i,j)),shape=(len(p),len(p))).tocsr()
 return diags(1/np.maximum(t.sum(1).A1,1e-8))@t
def top(w):
 j=np.argsort(-w)[:4];j=j[w[j]>1.e-5]
 assert len(j)>0
 return [(int(i),float(w[i]/w[j].sum())) for i in j]
def frame(s,k):
 old=np.array([b.location for b in orig.bones]);j=k+52
 frm=basis(old[j]-old[j-5],[s*.578,.816,0])
 to=basis([s*.217,-.967,-.139],[s*.623,.238,-.785])
 return to@frm.T,old
# Reconstruct the base-of-thumb contributions lost when a forearm cut plane crossed the thenar area.
pts=np.asarray([v.co for v in orig.vertices]);maps={}
for s,k in [(-1,0),(1,36)]:
 R,old=frame(s,k);b=52+k;O=P[b]
 ii=np.where((pts[:,0]*s>5.5)&(np.abs(pts[:,1]-old[b,1])<1.85))[0]
 src=(pts[ii]-old[b])@R.T+O
 target=np.where((p[:,0]*s>2.87)&(np.linalg.norm(p-O,axis=1)<1.04))[0]
 d,I=cKDTree(src).query(p[target]);got=0
 for j,l in zip(target[d<.00001],ii[I[d<.00001]]):
  v=orig.vertices[l].weight
  wt=[1.] if v.type==0 else v.weights if v.type==2 else [v.weights[0],1-v.weights[0]]
  full=[(int(a),float(c)) for a,c in zip(v.bones,wt) if c>.00001 and a>=0]
  if sum(c for a,c in full if k+55<=a<=k+57)>.005 and any(a in (b-5,b-4) for a,c in W[j]):
   W[j]=full;got+=1
 maps[s]=got
 # Store changes of basis, in the stage's coordinate system, for motions authored on the source A-pose.
 Y=np.diag([1,1,-1])
 def alignment(i,j):
  a=unit(P[j]-P[i]);z=unit(old[j]-old[i])
  return Rot.from_rotvec(unit(np.cross(a,z))*np.arccos(np.clip(a@z,-1,1))).as_matrix()
 lower=alignment(k+47,b)
 axis=unit(P[b]-P[k+47]);q=Rot.from_matrix(lower.T@R.T).as_quat()
 roll=Rot.from_quat(np.r_[axis*(q[:3]@axis),q[3]]).as_matrix()
 side['左' if s==1 else '右']=[Rot.from_matrix(Y@v@Y).as_quat().tolist() for v in [alignment(k+42,k+47),lower,lower@roll,R.T]]
(work/'arm-basis.json').write_text(json.dumps(side,ensure_ascii=False,indent=2),'utf8')
radius=lambda X:np.minimum(np.linalg.norm(X-P[52],axis=1),np.linalg.norm(X-P[88],axis=1))
p,f,uv,W=cut(p,f,uv,W,radius(p)<.81)
n=np.vstack([n,np.zeros((len(p)-size,3))])
# Relax the irregular seam only. Keep the original finger lengths, hand silhouette and cuff seat.
M=matrix(p,f,1.22);d=radius(p)
alpha=.53*smooth((.75-d)/.37)[:,None]
for i in range(8):
 p+=alpha*(M@p-p)
 p-=.36*alpha*(M@p-p)
N=matrix(p,f,1.95)
w0=np.zeros((len(p),len(B)),dtype=np.float64)
for j,row in enumerate(W):
 for bone,w in row:w0[j,bone]=w
for s,k in [(-1,0),(1,36)]:
 b=k+52;O=P[b];sideIndex=(s*p[:,0]>2.38)&(w0[:,k+42:k+75].sum(axis=1)>.998)
 axis=unit(np.array([s*.235,-.967,-.177]))
 fore=unit(O-P[b-5]);H=unit(np.cross([0,0,1],axis));V=np.cross(axis,H)
 x,y,z=p.T
 along=(p-O)@axis;foreT=(p-O)@fore
 wrist=sideIndex&(y<13.98)
 # Refit the transition into the two existing surfaces without projecting across the thumb web.
 q=p-O;u=q@H;v=q@V;t=along
 a=np.clip((-t-.02)/.53,0,1)
 cx=.004+.066*a+.046*smooth(t/.21);cy=.004+.021*a
 xx=u-cx;zz=v-cy
 rx=.207+.026*a+.036*smooth((t+.02)/.205);rz=.208+.062*a-.007*smooth(t/.23)
 scale=1/np.maximum(np.hypot(xx/rx,zz/rz),.50)
 h=.81*smooth((t+.57)/.33)*smooth((.23-t)/.29)*wrist
 h*=1-.84*smooth((u-.178)/.144)*smooth((t+.17)/.21)
 p+=((scale-1)*h)[:,None]*(xx[:,None]*H+zz[:,None]*V)
 # Flatten accidental UV crossings into the same constant skin swatch as the forearm.
 uv[wrist,0]=np.arctan2(p[wrist,0],-p[wrist,2])/6.283+.5
 uv[wrist,1]=(20.19-p[wrist,1])/10.
 # Surface diffusion stays within connected skin, even across the very narrow gaps between digits.
 J=np.where(sideIndex&(y<14.25))[0];G=N[J][:,J]
 weights=w0[J,b:b+23].copy()
 weights[:,0]+=1-weights.sum(1)
 origW=weights.copy();diffuse=smooth((.92-d[J])/.39)
 for i in range(11):
  retain=.044+.39*(1-diffuse[:,None])
  weights=(1-retain)*(.36*weights+.64*(G@weights))+retain*origW
 # Keep the two distal joints crisp, while fairing the edges of the proximal finger webs.
 thumb=weights[:,3:6].sum(1)

 amount=.94*diffuse+.66*(1-diffuse)
 weights=origW+(weights-origW)*amount[:,None]
 # Bound abrupt changes across unusually short edges in the finger webs.
 # The two sides of an air gap never become neighbors in this solve.
 sub=G.tocoo()
 pick=(sub.row<sub.col)&(along[J[sub.row]]>.255)&(along[J[sub.col]]>.255)
 I,K=sub.row[pick],sub.col[pick]
 length=np.linalg.norm(p[J[I]]-p[J[K]],axis=1)
 slope=np.where(length<.021,1.66,3.1)
 limit=(length*slope)[:,None]
 for _ in range(25):
  delta=weights[K]-weights[I]
  flow=.28*delta*np.maximum(0,1-limit/np.maximum(abs(delta).max(axis=1,keepdims=True),1.e-6))
  corr=np.zeros_like(weights)
  np.add.at(corr,I,flow);np.add.at(corr,K,-flow)
  weights=np.maximum(0,weights+corr)
  weights/=weights.sum(1,keepdims=True)
 # Spread the wrist turn along the anatomical axis. Never let forearm weights reach the thumb pad.
 u=smooth((along[J]+.398+.105*smooth(((q[J]@H)-.065)/.235))/.788)
 u+=(1-u)*thumb*.52
 weights[:,0]+=np.maximum(0,1-weights.sum(1))
 weights*=u[:,None]
 # PMX twist bones 1-3 share roll progressively. All are children of the elbow in plain mixer clips.
 xfer=np.interp(foreT[J],[-2.47,-1.94,-1.29,-.65,-.19],[0,1,2,3,4])
 for h,j in enumerate(J):
  z=np.zeros(len(B));z[b:b+23]=weights[h]
  for row,chunk in enumerate([b-5,b-3,b-2,b-1,b-4]):
   z[chunk]+=(1-u[h])*max(0.,1.-abs(xfer[h]-row))
  W[j]=top(z)
 # Keep the twist distribution continuous up the forearm.
 elbow=P[k+47];upper=unit(elbow-P[k+42]);hinge=unit(upper+fore)
 T=(p-elbow)@hinge
 for j in np.where((s*p[:,0]>1.73)&(y>=14.25)&(y<16.22)&(np.linalg.norm(p-elbow,axis=1)<1.64))[0]:
  if w0[j,k+47]+w0[j,k+42]<.998:continue
  u=smooth((T[j]+.66)/1.32)
  z=np.zeros(len(B));z[k+42]=1-u
  xfer=np.interp(foreT[j],[-2.47,-1.94,-1.29,-.65,-.19],[0,1,2,3,4])
  for row,chunk in enumerate([b-5,b-3,b-2,b-1,b-4]):z[chunk]+=u*max(0.,1.-abs(xfer-row))
  W[j]=top(z)
 # Preserve the watch as a rigid piece, rotating with the nearby end of the twist chain.
 if s==1:
  for o in parts:
   if o[0].startswith('06 Jewels·') and all(len(w)==1 and w[0][0]==83 for w in o[4]):o[4][:]=[[(84,1.)]]*len(o[4])
# Renormalize both sides of the wrist seam. Clip the change to the actual edited area.
nn=normals(p,f);use=d<.93
n[use]=nn[use]
assert np.all(np.linalg.norm(n[use],axis=1)>.98)
assert all(0<len(row)<=4 for row in W)
parts[0]=('Torso','Skin',p,f,W,uv,n,{})
dump((parts,B),'look.dat');dump((parts,B),'refined.dat')
shutil.copyfile(base/'finalrig.pkl',work/'finalrig.pkl')
report=dict(thumbSources=maps,originalVertices=size,refinedVertices=len(p),added=len(p)-size,triangles=len(f))
print(report);(rev/'fit.json').write_text(json.dumps(report,indent=2),'utf8')
