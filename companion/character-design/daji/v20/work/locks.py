"""V20. Posed guides in PMX space, with an individual camber, lean and colour path per lock."""
from common import *
from scipy.interpolate import CubicSpline, PchipInterpolator
from math import pi,sin,cos
from collections import Counter
import json
rng=np.random.default_rng(473221)
prev,bones=pickle.load(open(root.parent/'v19/work/look.dat','rb'))
def keep(r):
 if r[0] in ('04 Ears·Down','04 Ears·Guard'):return False
 return not r[0].startswith('03 Hair·') or r[1]=='Hair' or r[0].split('·')[1] in {'Crown','Nape','Underlayer','Knot','Chignon ribbon','Tie stones'}
parts=[r for r in prev if keep(r)]
start=len(parts)
def unit(x):
 return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-10)
def blend(y,t):
 return PchipInterpolator(np.linspace(0,1,len(y)),y)(t) if not np.isscalar(y) else np.full_like(t,y)
def sm(t):
 x=np.clip(t,0,1);return x*x*(3-2*x)
def path(P,t):
 a=np.asarray(P,float)
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
 C=CubicSpline(d/d[-1],a,bc_type='natural')
 k=np.linspace(0.,1.,max(160,4*len(t)))
 v=C(k);b=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))]
 return C(np.interp(t,b/b[-1],k))
def frame(q,normal,twist,t):
 T=unit(np.gradient(q,axis=0))
 A=np.asarray(normal(q,t) if callable(normal) else normal,dtype=float)
 U=unit(np.cross(A,T))
 for j in range(1,len(t)):
  if U[j]@U[j-1]<0:U[j]*=-1
 V=unit(np.cross(T,U))
 w=blend(twist,t)[:,None]
 return U*np.cos(w)+V*np.sin(w),V*np.cos(w)-U*np.sin(w)
def tube(name,q,u,v,r,d,t,seg,phase,scale,shade,bone,surface=True,mat='MoonSilk'):
 angle=np.linspace(0,2*pi,seg+1)[None,:]
 w=np.cos(angle);h=np.sin(angle)
 bend=1+.074*np.sin(w*6.35+phase+t[:,None]*1.4)+.038*np.cos(w*12.7-phase+t[:,None]*1.7) if surface else 1
 p=q[:,None]+(r[:,None]*w)[...,None]*u[:,None]+(d[:,None]*h*bend)[...,None]*v[:,None]
 # Differentiate around each section, sharing the seam normal.
 x=p[:,:-1]
 N=unit(np.cross(np.roll(x,-1,1)-np.roll(x,1,1),np.gradient(x,axis=0)))
 N=np.concatenate([N,N[:,0:1]],1)
 m=seg+1;z=(np.arange(len(t)-1)[:,None]*m+np.arange(seg)).ravel()
 f=np.column_stack((z,z+1,z+m,z+m,z+1,z+m+1)).reshape(-1,3)
 # Across the visible face use only part of the long filament atlas.
 a=(phase/(2*pi))%1+scale*(.5-.5*w)+.0024*np.sin(t[:,None]*4.67+phase)
 b=np.clip(blend(shade,t)[:,None]+.027*np.sin(2.2*w+phase+t[:,None]*1.8)*np.sin(pi*t[:,None]),.008,.993)
 uv=np.stack([a,b],axis=2).reshape(-1,2)
 W=[[(bone,1.)]]*(len(t)*m)
 # Only the free tips borrow the nearest existing strand driver. The
 # central bangs stay on the head, preserving the eye opening at all times.
 stem=name.split(' ·')[0]
 if stem in ('Wind curl','Temple drop','Temple mist','Gossamer','Slipstream'):
  influence={'Wind curl':.46,'Temple drop':.172,'Temple mist':.243,'Gossamer':.346,'Slipstream':.32}[stem]
  amount=influence*sm((20.94-q[:,1])/1.47)*sm((t-.12)/.7)
  if stem in ('Gossamer','Slipstream'):amount*=sm((1.07-t)/.42)
  chain=245 if np.mean(q[:,0])<0 else 250
  W=[([(23,1-float(a)),(chain,float(a))] if a>1.e-5 else [(23,1.)]) for a in amount for _ in range(m)]
 assert np.all(np.linalg.norm(N,axis=2)>.95),name
 parts.append(('03 Hair·'+name,mat,p.reshape(-1,3),f,W,uv,N.reshape(-1,3),{}))
def thin(name,P,r=.005,light=False,bone=23,shade=(.15,.39,.43,.7,.89),count=None):
 P=np.asarray(P,float);L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum()
 n=count or max(16,min(57,round(15*L+9)));t=np.linspace(0,1,n)
 q=path(P,t)
 T=unit(np.gradient(q,axis=0));u=np.zeros_like(q);u[0]=unit(np.cross(np.eye(3)[np.argmin(np.abs(T[0]))],T[0]))
 for j in range(1,n):
  a,b=T[j-1],T[j];u[j]=u[j-1]-(a+b)*(u[j-1]@b)/(1+a@b)
 v=np.cross(T,u)
 r=blend([.09,.88,1,.86,.55,.028],t)*r
 tube(name,q,u,v,r,r*.79,t,5,rng.random()*6.28,.007,shade,bone,False,'Silk' if light else 'MoonSilk')
front=(0,0,-1)
def radial(q,t):return q-[0,20.91,-.07]
def bun(q,t):return q-[.017,22.43,.274]
def lock(name,P,R,D=.5,norm=front,lean=0.,split=2,shade=(.037,.236,.4,.62,.784,.948),bone=23,seg=16,fine=1.,n=None):
 P=np.asarray(P,float);L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum()
 n=n or max(24,min(72,round(17*L+11)))
 t=np.linspace(0,1,n);q=path(P,t)
 if name in ('Wing','Long crescent','Countercurve','Curved temple','Outer veil','Soft split','Cheek line','Parting wisp'):
  q[:,2]-=.09*np.exp(-((q[:,1]-21.21)/.322)**2)
 if name in ('Wind curl','Temple drop','Temple mist','Gossamer','Slipstream'):
  q[:,0]*=(1-.036*np.sin(pi*t))
 if name in ('Slipstream','Wind curl'):fine*=.8
 phase=rng.uniform(.1,6.24)
 u,v=frame(q,norm,lean,t)
 r=blend(R,t);d=blend(D,t) if not np.isscalar(D) else r*D
 # Prevent self-folds on a tight return curve.
 T=unit(np.gradient(q,axis=0));k=np.linalg.norm(np.gradient(T,axis=0),axis=1)/np.linalg.norm(np.gradient(q,axis=0),axis=1)
 c=np.minimum(1,.83/np.maximum(.001,np.maximum(r,d)*k))
 r*=c;d*=c
 if name in ('Part to pearls','High fold','Loose fold','Temple underfold','Side veil','Gather','Comb wave'):
  r*=.05+.95*sm(t/.173);d*=.13+.87*sm(t/.167)
 if name=='Wind curl':r*=.68;d*=.68
 if name=='Wing':r*=.89;d*=.89
 if name=='Ear tuft ends':r*=.56;d*=.65
 if name=='Hair binding':r*=.905;d*=.92
 if name=='Slipstream':r*=.698;d*=.698
 scale=np.clip(max(r)*.66,.014,.18)
 tube(name,q,u,v,r,d,t,seg,phase,scale,shade,bone)
 for j in range(split):
  edge=1 if j%2==0 else -1
  off=rng.uniform(.45,.9) if j>1 else rng.uniform(.77,1.)
  ang=phase+1.68*j
  w=np.clip(edge*(off+.15*np.cos(4.7*t+ang)+.14*t),-.997,.997)
  h=np.sqrt(1-w*w)
  sep=sm((t-.16)/.57)*np.sin(t*2.42)
  lift=(.011+.029*rng.random())*fine*sep
  sub=q+u*(r*w+edge*lift*(1.18 if j<2 else .38))[:,None]+v*(d*h+lift*.69)[:,None]
  sub+=T*((rng.uniform(-.114,.105)*fine)*t**4)[:,None]
  if j==0 and max(r)>.052:
   # A second, narrow folded edge peels away and finishes independently.
   rs=blend([.0007,.011,.015,.012,.007,.00046],t)*fine
   tube(name+' · edge',sub,u,v,rs,rs*.611,t,7,phase+.3,.017,shade,bone,False)
  else:thin(name+' · silk',sub,rng.uniform(.0031,.0061)*fine,j==1,bone,shade,max(18,int(n*.84)))
def mirror(P,s):
 return np.array(P,dtype=float)*[s,1,1]
def run(n):exec((work/(n+'.py')).read_text('utf8'),globals())
run('updo')
run('brow')
run('breeze')
for n,k,p,f,W,uv,N,K in parts[start:]:
 assert np.isfinite(p).all() and np.isfinite(N).all() and np.isfinite(uv).all()
 assert len(p)==len(W)==len(uv)==len(N) and f.max()<len(p) and f.min()>=0
stats=dict(old=len(prev),unchanged=start,created=len(parts)-start,vertsBefore=sum(len(r[2]) for r in prev),vertsAfter=sum(len(r[2]) for r in parts),groups=Counter(r[0].split(' ·')[0] for r in parts[start:]))
print(stats)
(rev/'groom.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
dump((parts,bones),'refined.dat')
dump((parts,bones),'look.dat')
