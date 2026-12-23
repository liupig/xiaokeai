"""Original V21 cup, blade and root freehand sections. Coordinates are Daji PMX units."""
from common import *
from scipy.interpolate import CubicSpline,PchipInterpolator
import math,json,copy
from collections import Counter
from math import pi,sin,cos
previous=root.parent/'v20/work'
prev,bones=pickle.load(open(previous/'look.dat','rb'));rig=pickle.load(open(previous/'finalrig.pkl','rb'))
def is_ear(row):
 return row[0].startswith(('04 Ears·','03 Hair·Ear silk','03 Hair·Ear tuft ends','03 Hair·Soft inner plume','03 Hair·Temple feather'))
parts=[x for x in prev if not is_ear(x)];offset=len(parts)
assert all(not any(i in (215,216) for i,_ in w) for r in parts for w in r[4])
rng=np.random.default_rng(21751)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-10)
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
def interp(A,t):return PchipInterpolator(np.linspace(0,1,len(A)),A)(t)
def guide(P,t):
 a=np.array(P,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
 return CubicSpline(d/d[-1],a,bc_type='natural')(t)
def xyz(x,h,z):
 return np.stack(np.broadcast_arrays(s*x,h,z),-1)
def axis(u):
 # Width falls slowly over the concha and quickly through the long, inward-curled point.
 g=CubicSpline([0,.12,.26,.41,.59,.74,.88,1],np.array([
  [.859, .015,.377,.196,.278,41],[.922,.015,.532,.246,.313,41],
  [1.016,-.021,.551,.269,.325,39],[1.106,-.061,.488,.242,.277,36],
  [1.243,-.101,.328,.16,.208,34],[1.362,-.164,.196,.084,.132,29],
  [1.427,-.249,.098,.033,.071,24],[1.415,-.361,.0025,.001,.002,19]]),bc_type='natural')(u)
 x,z,w,c,d,a=np.moveaxis(g,-1,0)
 a=a*pi/180.
 return x,z,w,c,d,a
def surf(u,b,back=False,extra=0):
 u,b=np.broadcast_arrays(u,b);x,z,w,c,d,a=axis(u)
 arch=np.sqrt(np.maximum(0,1-b*b));tuck=.126*(1-u)*b
 # The front wall returns on itself inside both rolled edges.
 depth= -d*arch-.026*(1-u)*(1-b*b) if back else -.55*c*(1-b*b)+c*(.631*np.exp(-((b+.813)/.201)**2)+.44*np.exp(-((b-.807)/.193)**2))*arch**.49
 depth+=extra
 h=21.32+2.145*u-tuck-.026*np.sin(pi*u)*b
 return xyz(x+w*b*np.cos(a)+depth*np.sin(a),h,z+w*b*np.sin(a)-depth*np.cos(a))
def make_bone(name,parent,v,end,idx=None):
 b=copy.deepcopy(rig.bones[215]);b.name=b.name_e=name;b.location=list(v);b.parent=parent;b.displayConnection=(np.asarray(end)-v).tolist()
 row=(name,parent,list(v))
 if idx is None:idx=len(bones);bones.append(row);rig.bones.append(b)
 else:bones[idx]=row;rig.bones[idx]=b
 return idx
def body(name,idx,pos,mode,radius,mass):
 rb=copy.deepcopy(rig.rigids[24]);rb.name=rb.name_e=name;rb.bone=idx;rb.location=list(pos);rb.mode=mode;rb.size=[radius,0.,0.];rb.mass=mass
 rb.velocity_attenuation=.999;rb.rotation_attenuation=.999;rb.collision_group_mask=0
 rig.rigids.append(rb);return len(rig.rigids)-1
# Non-contact spheres give the short chains rotational inertia. Avoid mixed type 2 / 1 chains in the stage loader.
def attach(ids,pts,amp,spring,base,fur):
 parent=base
 for i,idx in enumerate(ids):
  p,e=pts[i:i+2];name=bones[idx][0]
  rid=body(name,idx,p*.8992+e*.1008,1,.82,.15)
  j=copy.deepcopy(rig.joints[-1]);j.name=j.name_e=name;j.src_rigid=parent;j.dest_rigid=rid;j.location=list(p)
  delta=np.array([.84,.57,1.])*amp[i]*.14
  j.minimum_rotation=(-delta).tolist();j.maximum_rotation=delta.tolist();j.spring_rotation_constant=[spring[i]*14]*3
  rig.joints.append(j);parent=rid
def chain(s):
 side='左' if s>0 else '右'
 A=np.array([xyz(.872,21.645,-.018),xyz(1.047,22.092,-.044),xyz(1.268,22.587,-.103),xyz(1.393,23.036,-.203),xyz(1.415,23.465,-.361)])
 B=np.array([xyz(1.011,21.642,-.261),xyz(1.223,21.908,-.341),xyz(1.376,22.156,-.351)])
 a=[];b=[]
 for i in range(4):
  a.append(make_bone('狐耳'+side+('' if i==0 else str(i+1)),a[-1] if a else 23,A[i],A[i+1],(215 if s<0 else 216) if i==0 else None))
 for i in range(2):b.append(make_bone('耳绒'+side+str(i+1),b[-1] if i else 23,B[i],B[i+1]))
 base=body('狐耳支点'+side,23,A[0],0,.055,0.)
 attach(a,A,[.025,.036,.049,.063],[7.,5.4,4.4,3.5],base,False)
 attach(b,B,[.043,.069],[4.4,2.8],base,True)
 return a,b
def weights(p,fluff=0):
 # Same coordinates on separate layers have the same skinning. Hold the embedded foot on the skull.
 h=p[:,1]
 a=np.interp(h,[21.49,21.87,22.351,22.827,23.255],[0,1,2,3,4])
 b=np.interp(h+.21*(np.abs(p[:,0])-1.12),[21.456,21.802,22.173],[0,1,2])
 A=np.maximum(0,1-abs(a[:,None]-np.arange(5)))
 B=np.maximum(0,1-abs(b[:,None]-np.arange(3)))
 f=fluff*smooth((22.52-h)/.49)
 A*=1-f[:,None];B*=f[:,None];A[:,0]+=B[:,0]
 w=np.column_stack([A,B[:,1:]]);ids=[23]+ear+tuft
 return [[(bone,float(val)) for bone,val in zip(ids,row) if val>1.e-6] for row in w]
def add(n,k,p,f,uv,N,fluff):
 p=p.reshape(-1,3);N=N.reshape(-1,3)
 W=weights(p,fluff);assert max(map(len,W))<=4 and min(map(len,W))>=1
 assert np.isfinite(p).all() and np.min(np.linalg.norm(N,axis=1))>.998,n
 parts.append(('04 Ears·'+n+side,k,p,f,W,uv.reshape(-1,2),N,{}))
def surface(name,mat,q,uv,flip=False,fluff=0):
 n,m=q.shape[:2];z=(np.arange(n-1)[:,None]*m+np.arange(m-1)).ravel()
 f=np.column_stack([z,z+1,z+m,z+m,z+1,z+m+1]).reshape(-1,3)
 N=unit(np.cross(np.gradient(q,axis=1),np.gradient(q,axis=0)))
 if name=='耳底':
  N[:,0]=N[:,1];N[:,-1]=N[:,-2]
  f=f[1:-1]
 if flip:f=f[:,::-1];N=-N
 add(name,mat,q,f,uv,N,fluff)
def cup():
 u,b=np.meshgrid(np.linspace(.004,1,51),np.sin(np.linspace(-pi/2,pi/2,55)),indexing='ij')
 for back in (False,True):
  p=surf(u,b,back);uv=np.stack([.5+.497*b,1-u],-1)
  surface('外耳背' if back else '耳窝','FrostMantle' if back else 'IrisDown',p,uv,(s>0)!=back)
 # Close the footprint below the hairline.
 p=surf(u[0],b[0]);q=surf(u[0],b[0],True)
 surface('耳底','FrostMantle',np.stack([p,q]),np.stack([uv[0],uv[0]]),s<0)
def tuftmesh(n,P,R,D=.48,material='OpalFleece',vRange=None,fluff=0,roll=0.,N=17,S=9,span=None,normal=None):
 t=np.linspace(0,1,N);q=guide(P,t)
 T=unit(np.gradient(q,axis=0))
 face=np.array(normal if normal is not None else [.57*s,0,-.822])
 U=unit(np.cross(face,T))
 for j in range(1,N):
  if U[j]@U[j-1]<0:U[j]*=-1
 V=np.cross(T,U)
 a=(roll*np.sin(t*3.8-.8))[:,None]
 U,V=U*np.cos(a)+V*np.sin(a),V*np.cos(a)-U*np.sin(a)
 r=interp(R,t);d=r*D if np.isscalar(D) else interp(D,t)
 angle=np.linspace(0,2*pi,S+1)[None,:]
 w=np.cos(angle);h=np.sin(angle)
 ridge=1+.067*np.sin(7*w+3*t[:,None]+rng.uniform(-3,3)) if S>7 else 1
 p=q[:,None]+(r[:,None]*w)[...,None]*U[:,None]+(d[:,None]*h*ridge)[...,None]*V[:,None]
 sideq=p[:,:-1];norm=unit(np.cross(np.roll(sideq,-1,1)-np.roll(sideq,1,1),np.gradient(sideq,axis=0)))
 norm=np.concatenate([norm,norm[:,0:1]],axis=1)
 z=(np.arange(N-1)[:,None]*(S+1)+np.arange(S)).ravel();f=np.column_stack([z,z+1,z+S+1,z+S+1,z+1,z+S+2]).reshape(-1,3)
 u0=rng.uniform(.18,.82)
 uvX=u0+(span or np.clip(np.max(r)*.736,.008,.143))*w+.002*np.sin(t[:,None]*6)
 uvY=(np.clip(1-(q[:,1]-21.32)/2.145,.008,.992) if vRange is None else interp(vRange,t))[:,None]+0*w
 add(n,material,p,f,np.stack([uvX,uvY],-1),norm,fluff)
def local(P):return np.array(P,float)*[s,1,1]
for s in (-1,1):
 side='左' if s>0 else '右';ear,tuft=chain(s)
 cup()
 exec((work/'plumes.py').read_text('utf8'))
report=dict(previous=len(prev),unchanged=offset,otherVertices=sum(len(r[2]) for r in parts[:offset]),earVertices=sum(len(r[2]) for r in parts[offset:]),earGroups=Counter(r[0] for r in parts[offset:]),boneCount=len(bones),rigids=len(rig.rigids),joints=len(rig.joints))
(rev/'ear-build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8');print(report)
dump(rig,'finalrig.pkl');dump((parts,bones),'refined.dat');dump((parts,bones),'look.dat')
