from shape import *
from scipy.interpolate import CubicSpline as CS
from PIL import Image,ImageDraw
import random
random.seed(14);rng=np.random.default_rng(4901)
parts,bones=load('gray.dat')
m=load('rig.pkl')
def bone(name,parent,p,end):
 b=pmx.Bone();b.name=b.name_e=name;b.parent=parent;b.location=list(p);b.displayConnection=list(np.subtract(end,p));b.isMovable=False
 m.bones.append(b);bones.append((name,parent,b.location));return len(bones)-1
def chain(n,parent,P):
 arr=[]
 for i,(a,b) in enumerate(zip(P,P[1:])):
  parent=bone(n+str(i+1),parent,a,b);arr.append(parent)
 return arr
def bind(t,ids):
 t=np.clip(t,0,.99999)*(len(ids)-1);i=int(t)
 return [(ids[i],1-t+i),(ids[i+1],t-i)] if len(ids)>1 else [(ids[0],1)]
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-10)
def grid(n,m):
 a=(np.arange(n-1)[:,None]*m+np.arange(m-1)[None,:]).ravel()
 return np.vstack([np.stack([a,a+m,a+1],1),np.stack([a+1,a+m,a+m+1],1)])
def surface(name,mat,P,W,uv=None,orient=None,loop=False):
 n,l=P.shape[:2];f=grid(n,l);p=P.reshape(-1,3)
 if uv is None:uv=np.stack(np.meshgrid(np.linspace(0,1,l),np.linspace(0,1,n)),2)
 N=calc_normal(p,f).reshape(n,l,3)
 if loop:N[:,0]=N[:,-1]=unit(N[:,0]+N[:,-1])
 if orient is not None and np.sum(N*orient)<0:N*=-1;f=f[:,::-1]
 if isinstance(W,int):W=[[(W,1.)]]*len(p)
 elif callable(W):W=[W(*q) for q in p]
 elif len(W)==n:W=[r for r in W for j in range(l)]
 parts.append((name,mat,p,f,W,uv.reshape(-1,2),N.reshape(-1,3),{}))
def spline(P,n):
 P=np.asarray(P);t=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1),1e-5))]
 return CS(t/t[-1],P)(np.linspace(0,1,n))
def sample(r,t):
 if np.isscalar(r):return np.full(len(t),r)
 return PC(np.linspace(0,1,len(r)),r)(t)
def tube(n,k,P,r,w,depth=None,axis=None,S=8,L=None,twist=0,texture=(0,1),flute=0):
 P=np.asarray(P,dtype=float);P=spline(P,L) if L else P;T=unit(np.gradient(P,axis=0));t=np.linspace(0,1,len(P));R=sample(r,t);D=R if depth is None else sample(depth,t)
 if axis is None:axis=np.eye(3)[abs(T[0]).argmin()]
 U=[unit(np.cross(T[0],axis))]
 for i in range(1,len(P)):U.append(unit(U[-1]-T[i]*np.dot(U[-1],T[i])))
 U=np.array(U);V=np.cross(T,U)
 A=np.linspace(0,2*pi,S+1)[None,:]+t[:,None]*twist
 ds=(np.cos(A)*R[:,None])[...,None]*U[:,None]+(np.sin(A)*D[:,None])[...,None]*V[:,None]
 if flute:ds*=1+flute*np.sin(A*5)[:,:,None]
 uv=np.stack(np.meshgrid(np.linspace(0,1,S+1),mix(*texture,t)),2)
 surface(n,k,P[:,None]+ds,w,uv,ds,True)
 return P,U,V,R,D
def gem(n,k,c,r,w,rot=0,S=12,H=9,pear=0,tilt=0):
 if np.isscalar(r):r=(r,r,r)
 a,b=np.meshgrid(np.linspace(0,2*pi,S+1),np.linspace(-pi/2+.002,pi/2-.002,H))
 x=np.cos(a)*np.cos(b)*r[0]*(1-pear*np.sin(b));y=np.sin(b)*r[1];z=np.sin(a)*np.cos(b)*r[2]*(1-pear*np.sin(b))
 x,y=x*cos(rot)-y*sin(rot),x*sin(rot)+y*cos(rot)
 d=np.stack([x*cos(tilt)+z*sin(tilt),y,z*cos(tilt)-x*sin(tilt)],2)
 surface(n,k,d+c,w,orient=d,loop=True)
def line(n,k,P,r,w,L=24,S=7):return tube(n,k,P,r,w,L=L,S=S)
def oval(c,r,plane='xy',N=33):
 a=np.linspace(0,2*pi,N);v=np.zeros((N,3));v[:,'xyz'.index(plane[0])]=r[0]*np.sin(a);v[:,'xyz'.index(plane[1])]=r[1]*np.cos(a);return v+c
def ring(n,k,c,r,s,w,plane='xy'):tube(n,k,oval(c,r,plane),s,w)
def tex(n,a):
 (out/'textures').mkdir(exist_ok=True);Image.fromarray(np.clip(a,0,255).astype('uint8')).save(out/'textures'/(n+'.png'))
def color(x,stops):
 v,c=zip(*stops);return np.stack([np.interp(x,v,k) for k in zip(*c)],-1)
from pigment import makeup,amber
def paint():
 y,x=np.mgrid[-1:1:512j,-1:1:512j];r=np.hypot(x,y);a=np.arctan2(x,y)
 col=color(y, [(-1,(40,15,22)),(-.14,(137,58,17)),(.35,(249,163,38)),(.7,(255,219,85)),(1,(124,65,25))])
 col+=(16*np.sin(78*a+np.sin(13*a))+10*np.sin(197*a+r*10)+rng.normal(size=x.shape)*6)[...,None]
 col=mix(col,np.array([49,20,24]),sm(.69,.87,r)[...,None]);col=mix(col,np.array([41,14,22]),sm(.278,.21,np.hypot(x*1.45,y))[...,None])
 for u,v,z in [(-.32,-.25,.122),(.41,.19,.054),(-.18,-.41,.046)]:
  col=mix(col,np.array([255,253,239]),sm(z,.79*z,np.hypot(x-u,y-v))[...,None])
 tex('Iris',amber(x,y))
 y,x=np.mgrid[0:1:1024j,0:1:1024j]
 face=Image.open(m.textures[0].path).convert('RGB').resize((1024,1024));rgb=np.array(face).astype(float)
 rgb=rgb*[.997,1.182,1.121]+[0,2,6];rgb=mix(rgb,[250,217,207],.18)
 l=(x-.5)/.067;v=y-.504+.007*l*l-.002*np.cos(6*l)
 lip=np.exp(-l**4*1.455-((v-.001)/.021)**2)
 rgb=mix(rgb,[168,58,60],(.818*lip)[...,None])
 rgb=mix(rgb,[255,237,242],(.88*np.exp(-((v-.012)/.003)**2-((l+.109)/.271)**4))[...,None])
 for s in [-1,1]:
  rgb=mix(rgb,[133,63,77],(.161*np.exp(-((x-.5-s*.113)/.093)**4-((y-.302)/.041)**2))[...,None])
  rgb=mix(rgb,[201,106,101],(.41*np.exp(-((x-.5-s*.022)/.012)**2-((y-.421)/.012)**2))[...,None])
 tex('Face',makeup(rgb,x,y))
 for n,stops in [('Hair',[(0,(142,145,193)),(.29,(224,221,248)),(.65,(222,227,253)),(.84,(124,178,244)),(1,(48,119,196))]),('Silver',[(0,(112,105,141)),(.18,(196,188,218)),(.34,(246,235,249)),(.48,(196,194,223)),(.677,(225,224,245)),(1,(158,169,209))]),('Fur',[(0,(204,206,231)),(.23,(252,249,255)),(.44,(201,209,238)),(.61,(116,145,210)),(.78,(36,60,128)),(1,(21,26,70))]),('Tip',[(0,(198,202,232)),(.38,(255,247,247)),(.65,(190,200,237)),(.91,(44,57,115)),(1,(11,23,68))])]:
  s=x+.0015*np.sin(y*14+x*7)
  v=y+.028*np.sin(s*110)+.015*np.sin(s*245)
  a=color(v,stops)
  if n in ('Hair','Silver'):
   a*=1-.173*sm(.646,1.,abs(np.cos(s*25.1327+v*1.91)))[...,None]
  a*=1+(.056*np.sin(s*712)+.039*np.sin(s*1301+y*6)+.069*np.sin(s*310)+.054*np.sin(s*82+y*7)+.023*rng.normal(size=x.shape))[...,None]
  tex(n,a)
def face():
 global parts
 parts=[p for p in parts if p[1] not in ['Glint','Iris2','Nose']]
 # cheek brushstrokes projected onto the animated face
 from scipy.interpolate import LinearNDInterpolator
 _,_,p,f,W,uv,n,K=parts[1]
 mask=(p[:,0]>.15)&(p[:,1]>19.85)&(p[:,1]<20.57)&(p[:,2]<-.56)
 interp=LinearNDInterpolator(p[mask,:2],p[mask,2])
 for i,ctrl in enumerate([[(.438,20.291),(.526,20.279),(.585,20.216),(.71,20.363)],[(.346,20.217),(.463,20.202),(.558,20.153),(.693,20.251)],[(.435,20.093),(.541,20.116),(.626,20.138),(.449,19.928)]]):
  v=spline(np.array(ctrl),26);u=unit(np.gradient(v,axis=0));U=np.stack([-u[:,1],u[:,0]],1)
  q=v[:,None]+U[:,None]*sample([.001,.016,.029,.001],np.linspace(0,1,26))[:,None,None]*np.linspace(-1,1,6)[None,:,None]
  z=interp(q);z=np.where(np.isfinite(z),z,-1.06)
  surface('02 Face·Tide '+str(i),'Jade',np.dstack([q,z-.012]),23,orient=[0,0,-1])
 for s in [-1,1]:
  gem('02 Face·Ear','Skin',(s*.915,20.29,-.025),(.144,.27,.13),23,-.32*s)
  c=oval([s*.94,20.31,-.126],(.104,.197));tube('02 Face·Helix','Skin',c,.025,23)
  for j in range(4):
   line('02 Face·Liner','Lash',[(s*(.616+j*.031),20.506+j*.015,-1.003+j*.036),(s*(.688+j*.028),20.54+j*.013,-.946+j*.042),(s*(.738+j*.035),20.565+j*.025,-.896+j*.048)],[.013,.009,.0005],23,7,5)
def runfile(n):exec((work/(n+'.py')).read_text('utf8'),globals())
def finish(n):
 dump((parts,bones),n+'.dat');dump(m,'finalrig.pkl');print(len(parts),sum(len(p[2]) for p in parts),'verts')
if __name__=='__main__':
 if 'paint' in sys.argv:paint()
 face()
 for n in sys.argv[1:]:
  if n!='paint':runfile(n)
 from form3 import adapt
 adapt(parts,bones,m)
 from lining import fit_underband
 finish('look')
 original=load('gray.dat')
 revised={p[0]:p for p in parts if not '·' in p[0]}
 # independent, already fitted grey model retained


 fit_underband(parts)
 dump((parts,bones),'look.dat')
