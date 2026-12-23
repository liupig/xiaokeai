"""Rebuild the malar, mandibular and mental contour in 3D while carrying the lip rig.
Coordinate system: +x right, +y down, +z anterior, 130 art units per model unit.
"""
from sections import *
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from functools import partial
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-12)
def ease(a,b,x):
 t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def bell(x,c,r):return np.exp(-((x-c)/r)**2)
def ramp(x,table):
 u,v=np.asarray(table).T
 return CubicSpline(u,v,bc_type='natural')(np.clip(x,u[0],u[-1]))
def lerp(a,b,u):return a+(b-a)*u[:,None]
def form(v):
 x,y,z=v.T;l=np.abs(x)
 # Below the lower lid, place the high point on the cheekbone. Roll the
 # support away from the corners of the mouth and into the jaw angle.
 pad=bell(l,67,32)*ease(356,391,y)*ease(441,390,y)*ease(68,118,z)
 front=ease(58,122,z)
 dx=-x*(.009*bell(y,433,31)+.004*bell(y,403,24))*ease(28,72,l)*ease(10,64,z)
 dz=4.7*pad-3.95*bell(l,64,26)*bell(y,445,29)*front
 dz-=3.55*bell(l,41,18)*bell(y,464,22)*front
 dy=-2.18*bell(l,72,27)*bell(y,420,35)*ease(22,64,z)*ease(363,396,y)
 # Lift the rear angle, keeping the bone's breadth at the ear. The underplane
 # rolls up into the neck progressively instead of ending in a horizontal ledge.
 dy-=8.2*ease(385,451,y)*ease(112,38,z)*ease(-40,12,z)*ease(13,57,l)
 dy-=2.85*ease(400,448,y)*ease(120,12,z)*ease(-39,12,z)
 # Cheek and mental pad are separate structures. Soften protrusion of the
 # mouth in profile while retaining the upper / lower lip offset.
 centre=bell(l,0,24)
 dz+=ramp(y,[(345,0),(370,-.45),(383,-1.1),(392,-2.6),(398,-1.9),(405,-.7),(411,1.0),(416,.74),(422,-1.55),(427,-2.90),(433,-2.35),(437,-1.73),(444,-2.63),(449,-2.13),(456,-.95),(462,-.46),(470,-1.29),(477,-2.08),(484,-2.54),(491,-2.65),(497,-2.5)])*centre*ease(343,365,y)*ease(100,148,z)
 dz+=3.0*bell(l,32,16)*bell(y,431,16)*ease(110,140,z)
 dz+=0.54*bell(l,21,14)*bell(y,473,14)*ease(112,137,z)
 # Round the mental eminence in both projections.
 dy+=.28*ease(453,497,y)*ease(91,132,z)
 dy+=0.58*bell(l,22,12)*bell(y,479,14)*ease(85,111,z)
 dx+=x*.174*bell(l,10,16.5)*ease(461,488,y)*ease(76,116,z)

 # Restore the frontal arc over the bony rim. Limit the change on the front
 # plane so that the far cheek only advances minimally in three-quarter view.
 dx+=x*(.064*bell(y,434,31)+.025*bell(y,459,26))*ease(12,49,l)*bell(z,97,31)*ease(376,409,y)
 dz+=bell(l,0,19)*ease(125,154,z)*(1.79*bell(y,426,6.85)+1.79*bell(y,447,8.8)+1.92*bell(y,480,11.9))
 dz-=.56*bell(l,0,16)*bell(y,463,6)*ease(127,149,z)
 dy+=1.68*bell(l,0,22)*bell(z,144,12)*ease(470,489,y)
 # Redistribute the chin's inferior arc into the neck.
 dy-=1.73*bell(l,0,44)*ease(450,490,y)*bell(z,99,30)
 dy+=1.19*bell(l,0,20)*ease(465,487,y)*bell(z,90,10)
 # Widen the lower part of the smile where it enters the cheek.
 dy-=1.28*bell(l,31,14)*bell(y,433,12)*ease(108,140,z)
 return v+np.column_stack([dx,dy,dz])
def collar(v):
 x,y,z=v.T;a=np.abs(x)
 t=ease(427,476,y)*ease(520,502,y)*ease(50,18,a)*ease(24,72,z)


 # Distribute the first rings of the throat along a rounded turn, and
 # keep the collar attachment fixed on both sides of the neck.
 dz=ramp(y,[(420,0),(462,0),(476,3.61),(482,7.3),(486,8.91),(489,7.22),(492,3.68),(495,.36),(499,-.72),(503,-.68),(510,0),(518,0)])
 q=v.copy();q[:,2]+=t*dz
 q[:,1]+=t*ramp(y,[(425,0),(470,0),(478,1.52),(484,2.95),(487,2.07),(490,.12),(492,-.96),(495,-1.49),(499,-1.4),(504,-.51),(518,0)])
 return q
# Area sampling avoids a bias towards the densely tessellated lip and chin.
def samples(P):
 vs=[];ns=[];ws=[]
 for name,_,p,f,*_ in P:
  if name not in ('Face_','02 Face·Mandible'):continue
  A=p[f];A=A[(A[:,:,1].max(1)>290)&(A[:,:,2].max(1)>-42)]
  a,b,c=A.transpose(1,0,2);N=np.cross(b-a,c-a);W=np.linalg.norm(N,axis=1);N=unit(N)
  e=np.linalg.norm(A-np.roll(A,1,axis=1),axis=2).max(1)
  for step,lo,hi in [(1,0,3.6),(3,3.6,9),(6,9,17),(10,17,1000)]:
   m=(e>=lo)&(e<hi)&(W>1e-9)
   if not m.any():continue
   bc=[]
   for i in range(step):
    for j in range(step-i):
     bc.append([(i+1/3)/step,(j+1/3)/step])
     if j<step-i-1:bc.append([(i+2/3)/step,(j+2/3)/step])
   U=np.array(bc);U=np.c_[1-U.sum(1),U]
   vs.append((U@A[m]).reshape(-1,3));ns.append(np.repeat(N[m],len(U),0));ws.append(np.repeat(W[m]/len(U),len(U)))
 return np.vstack(vs),np.vstack(ns),np.concatenate(ws)
class Surface:
 origin=np.array([-150,288,-64]);step=2.8
 def __init__(self,V,R):
  v,n,w=V
  self.grid=[];dd=R/self.step
  coords=np.round((v-self.origin)/self.step).astype(int)
  dim=(109,84,102);j=np.ravel_multi_index(coords.T,dim,mode='clip')
  for a in np.column_stack([w,v*w[:,None],n*w[:,None]]).T:
   m=np.bincount(j,weights=a,minlength=np.prod(dim)).reshape(dim)
   self.grid.append(gaussian_filter(m,dd,truncate=3.7))
 def lookup(self,v):
  x=((v-self.origin)/self.step).T
  a=np.stack([map_coordinates(g,x,order=1,mode='nearest') for g in self.grid],1)
  m=a[:,1:4]/np.maximum(a[:,:1],1.e-12)
  n=unit(a[:,4:7])
  h=((m-v)*n).sum(1)
  return n,h
def fair(v,fields):
 x,y,z=v.T;l=abs(x)
 side=ease(23,59,l)*ease(352,391,y)*ease(-32,24,z)
 floor=ease(140,112,z)*ease(432,467,y)*ease(-35,13,z)
 pad=ease(447,470,y)*ease(161,141,z)
 f=np.maximum.reduce([side,floor,pad])
 n,h=fields[0].lookup(v);n2,h2=fields[1].lookup(v)
 # Remove ridges and hollows while retaining broad curvature.
 return v+n*((.89*h-.231*h2)*f)[:,None]
def face(v,fields):return fair(form(v),fields)
def convert(p):return (p-[0,344,0])*[1/130,-1/130,-1/130]+[0,20.46,0]
def change(r,op):
 name,k,p,f,W,uv,n,K=r;v=s(p);q=op(v)
 active=(np.abs(v-q)>1e-9).any(1)
 if not active.any():return r
 dst=p.copy();dst[active]=convert(q[active])
 N=n.copy();t=v[active];d=.008
 J=np.stack([(op(t+u)-op(t-u))/(2*d) for u in np.eye(3)*d],axis=1)
 nn=unit(np.linalg.solve(J,(n[active]*[1,-1,-1])[:,:,None])[:,:,0])*[1,-1,-1]
 N[active]=nn
 out={}
 for tag,(ids,dlt) in K.items():
  q1=p[ids]+dlt;v1=s(q1);v2=op(v1);D=dlt.copy()
  act=(np.abs(v1-v2)>1e-9).any(1)|active[ids]
  D[act]=convert(v2[act])-dst[ids[act]]
  out[tag]=(ids,D)
 return name,k,dst,f,W,uv,N,out
def smooth_lighting(P):
 M=[next(r for r in P if r[0]==nm) for nm in ('Face_','02 Face·Mandible')]
 field=Surface(samples([(r[0],r[1],s(r[2]),r[3]) for r in M]),10.3)
 for r in M:
  v=s(r[2]);x,y,z=v.T;l=abs(x);N=r[6]
  n,h=field.lookup(v)
  surface=n*[1,-1,-1]
  # Keep the makeup normals on the eyelid, mobile lip and nostril.
  w=ease(351,386,y)*ease(-26,22,z)*np.maximum(ease(19,51,l),ease(444,470,y))
  # Do not let the lighting tear where the submental plane meets the throat.
  w*=1-.97*ease(128,73,z)*ease(412,476,y)*ease(75,28,l)
  mask=w>.00001
  target=unit(surface+.19*np.array([0.,.12,-1.]))
  N[mask]=unit(lerp(N[mask],target[mask],.79*w[mask]))
 F,M=M
 d,I=cKDTree(F[2]).query(M[2][:29]);assert d.max()<1.e-6;M[2][:29]=F[2][I];M[6][:29]=F[6][I]
def build(grey):
 P,B=prior()
 if grey:
  names={r[0] for r in pickle.load(open(root.parent/'v12/work/refined.dat','rb'))[0]}
  P=[r for r in P if r[0] in names]
 V=samples([(r[0],r[1],form(s(r[2])),r[3]) for r in P if r[0] in ('Face_','02 Face·Mandible')])
 fields=[Surface(V,k) for k in (11.,19.5)]
 Q=[];go=partial(face,fields=fields)
 for r in P:
  name=r[0]
  if name.startswith(('Face_','02 Face·Mandible','02 Face·Tide','02 Face·Temple','02 Face·V5','02 Face·V6','02 Face·Orbit')) or name=='Eye_':
   b=change(r,go)
  elif name=='Torso':
   b=change(r,collar)
   b[6][:]=r[6]
  else:b=r
  Q.append(b)
 smooth_lighting(Q)
 from transition import bridge_contact
 bridge_contact(Q,s,ease,unit,lerp)
 for a,b in zip(P,Q):
  if a is b:continue
  def fn(r):
   t=r[2][r[3]]
   return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
  n0=fn(a);n1=fn(b);c=(unit(n0)*unit(n1)).sum(1)
  bad=(c<=0)&(np.linalg.norm(n0,axis=1)>1.e-14)
  if bad.any():print('inversions',a[0],bad.sum(),c.min(),s(a[2])[a[3][bad]].mean(1).round(1)[:10])
  assert np.isfinite(b[2]).all() and np.isfinite(b[6]).all()
 dump((Q,B),'refined.dat' if grey else 'look.dat')
 print('Built',len(Q),'parts')
if __name__=='__main__':build('gray' in sys.argv)
