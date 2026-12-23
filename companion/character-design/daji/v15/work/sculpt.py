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
def build(grey):

 from outline import form,throat,make_shift
 P,B=prior("refined.dat" if grey else "look.dat")
 original_skin={r[0]:r[6].copy() for r in P if r[0] in ("Torso","Face_","02 Face·Mandible")}
 Q=[];go=partial(form,offset=make_shift(P))
 for r in P:
  name=r[0]
  if name.startswith(('Face_','02 Face·Mandible','02 Face·Tide','02 Face·Temple','02 Face·V5','02 Face·V6','02 Face·Orbit')) or name=='Eye_':
   b=change(r,go)
   if name in original_skin:
    x,y,z=s(r[2]).T
    w=.81-.31*ease(439,463,y)
    b[6][:]=unit(lerp(b[6],original_skin[name],w))
  elif name=='Torso':
   b=change(r,throat)
   b[6][:]=r[6]
  else:b=r
  Q.append(b)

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
