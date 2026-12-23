"""V10. Only the lower chin and submental surface change relative to V9.
Sections follow the face in head coordinates, independent of pose and view.
"""
from sections import *
from shape import sm,calc_normal
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree

def g(a,r):return np.exp(-(a/r)**2)
def unit(v):return v/np.maximum(1e-16,np.linalg.norm(v,axis=1,keepdims=True))

# Head-space landmarks, rows in order from below the lip to under the jaw.
# Paired sagittal coordinates (down, forward), in V9 study units.
old=np.array([(447,163.36),(450,161.30),(453,159.82),(456,159.0),(460,158.60),(465,158.60),(470,158.22),(475,157.29),(480,155.39),(484.36,152.72),(487.56,149.71),(489.92,146.40),(491.8,142.0),(492.94,135.29),(492.37,129.2),(490.6,122.45),(487.20,112.13),(484.39,102.16),(481.75,91.68),(480.,84.19)])
variants={
 # A. Restrained projection and short V37-style taper.
 'A':[(447,163.36),(450,161.30),(452.6,159.14),(455,157.22),(458.3,155.66),(462.2,154.56),(466,154.1),(470.3,153.65),(474.8,152.9),(478.5,151.54),(481.2,149.49),(483.0,146.8),(484.35,143.1),(485.0,137.55),(484.7,131.34),(483.78,124.04),(481.95,113.05),(479.68,102.16),(477.23,91.68),(475.65,84.19)],
 # B. A visible shallow lip fold followed by a small, defined chin pad.
 'B':[(447,163.36),(450,161.30),(452.85,159.34),(455.55,157.90),(459.18,157.23),(463.6,157.84),(468.4,159.0),(472.75,159.47),(477.13,158.97),(481.0,157.41),(483.53,155.06),(485.35,151.90),(486.54,147.9),(486.99,142.16),(486.7,135.0),(485.56,126.34),(483.02,113.37),(480.38,102.16),(477.63,91.68),(475.89,84.19)],
 # C. Compact tip with a softer sublabial curve.
 'C':[(447,163.36),(450,161.30),(452.55,159.68),(454.85,158.58),(457.9,158.01),(461.4,158.10),(465.25,158.38),(469.0,158.31),(472.67,157.38),(475.84,155.52),(478.1,153.0),(479.96,149.3),(481.12,144.75),(481.64,138.72),(481.47,132.33),(480.75,124.81),(479.35,113.35),(477.53,102.16),(475.5,91.68),(474.21,84.19)]}
# D combines a lower apex with a short turn under the chin. The vertical
# profile along the face falls away continuously out to the mandibular line.
variants['D']=[(447,163.36),(450,161.3),(452.7,159.28),(455.48,157.58),(458.96,156.70),(463.39,156.73),(467.9,157.29),(472.33,157.58),(476.58,157.08),(480.2,155.58),(482.76,153.37),(484.42,150.81),(485.63,147.35),(486.39,141.48),(485.94,134.),(484.44,125.81),(482.08,114.24),(479.48,102.16),(477.12,91.68),(475.75,84.19)]
# E. Retain the V37 recession at the front, with a small light-catching plane.
variants['E']=[(447,163.36),(450,161.30),(452.76,159.31),(455.42,157.58),(458.95,156.26),(463.48,155.78),(467.65,156.02),(471.72,156.29),(475.75,155.89),(479.29,154.74),(481.76,152.98),(483.52,150.36),(484.69,146.98),(485.16,141.18),(484.54,134.05),(482.87,125.81),(479.87,114.24),(476.9,102.16),(474.68,91.68),(473.36,84.19)]
def shape(v,variant):
 x,y,d=v.T;a=abs(x)
 # Follow the meridian around the underside instead of projecting through it.
 param=old[:,0]-.58*(old[:,1]-150)
 h=(y-.58*(d-150)).clip(*param[[0,-1]])
 dy,dz=CubicSpline(param,np.array(variants[variant])-old,axis=0,bc_type='natural')(h).T
 if variant in ('D','E'):
  # Carry the underside to the throat without making a second low point.
  ba=-6.42*sm(446,490,y)
  side=g(a,17)*sm(125,155,d)
  shift=ba+(dy-ba)*side
  under=sm(147,102,d)*g(a,35)*sm(457,479,y)
  floor=CubicSpline([30,50,55,61,68,75,84.19,91.68,102.16,112.13,122.45,129.2,150],[0,-4.28,-5.5,-5.17,-4.92,-4.53,-4.25,-4.63,-4.91,-5.13,-6.16,-6.3,-6.42],bc_type='natural')(d.clip(30,150))
  shift=shift+(floor-shift)*under
  # The chin dome is narrower than the jaw. Length is distributed all
  # the way into the jaw instead of compressing the corners of the chin.
  taper=sm(450,476,y)
  proj=dz*(g(a,19)*(1-sm(475,505,h))+g(a,23)*sm(475,505,h))
  proj-=1.22*g(a-23,17)*taper*sm(97,133,d)
  proj+=.74*g(a,15)*sm(467,480,y)*sm(118,143,d)
  if variant=='E':
   extra=sm(447,488,y)
   shift-=1.15*(1-side)*extra
   shift-=g(a,36)*sm(148,103,d)*sm(28,64,d)*sm(453,478,y)*1.46
   shift+=.5*g(a,13)*sm(482,492,y)
   proj+=1.42*g(a-31,10.8)*g(y-466,9)*sm(104,133,d)
   proj-=1.08*g(a-15,9)*g(y-479,10)*sm(116,140,d)
  amp=sm(449.8,455,y)*sm(78,56,a)*sm(23,57,d)
  return np.stack([-x*.016*taper*g(a,30),shift,proj],1)*amp[:,None]
 k=sm(449.8,456,y)*sm(47,84,d)*sm(68,40,a)
 # Keep the lower jaw light in oblique views. The centre carries the
 # projection while the underside and the lateral edges taper independently.
 upper=sm(454,480,y);under=sm(142,104,d)
 fall=np.exp(-((a/(31+under*7))**2))
 pad=g(a,17+sm(143,117,d)*3)
 blend=sm(470,504,h)
 widen={'A':.009,'B':.021,'C':.005}[variant]
 dx=x*(-widen*sm(454,478,y)*g(a,42))
 lift={'A':2.4,'B':2.8,'C':4.8}[variant]
 Y=dy*(.41+.59*fall)-lift*(1-fall)*sm(451,478,y)
 D=dz*((1-blend)*pad+blend*g(a,27))
 D-=sm(451,478,y)*g(a-25,14)*sm(104,137,d)*{'A':2.6,'B':2.5,'C':3.42}[variant]
 # Ease the arc from the underside toward the neck.
 Y-=1.12*sm(463,478,y)*g(d-83,23)*g(a,34)
 return np.stack([dx,Y,D],axis=1)*k[:,None]
def smooth(d,p,f):
 # Unit-area Gaussian averaging of the displacement field only. Neither
 # the lip rim nor the original oral morphs participate.
 v=s(p);x,y,z=v.T
 i=np.flatnonzero((y>449.8)&(abs(x)<68)&(z>47))
 ab,bc,ca=v[f].transpose(1,0,2)
 area=np.bincount(f.ravel(),np.repeat(np.linalg.norm(np.cross(bc-ab,ca-ab),axis=1),3),minlength=len(v))
 tree=cKDTree(v)
 for j in range(2):
  sig=[2.2,1.65][j];e=d.copy()
  for a in i:
   b=np.asarray(tree.query_ball_point(v[a],sig*3))
   w=np.exp(-np.sum((v[b]-v[a])**2,axis=1)/(2*sig**2))*area[b]
   e[a]=np.sum(w[:,None]*d[b],0)/max(1.e-12,w.sum())
  d=e
 return d*(sm(449.8,454,y)*sm(47,61,z)*sm(68,53,abs(x)))[:,None]
def normals(q,f,n,w):
 # Average across existing UV seams. Use geometry-driven normals through
 # the small plane below the lip and across the chin into the shaded underside.
 _,i,j=np.unique(q.round(6),axis=0,return_index=True,return_inverse=True)
 j=j.ravel();v=q[i];ff=j[f]
 raw=calc_normal(v,ff)
 if np.sum(raw*n[i])<0:raw*=-1
 edges=np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]])
 A=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(i),len(i))).tocsr()
 A=A+A.T;A=A.multiply(1/np.maximum(A.sum(1).A,1)).tocsr()
 for _ in range(5):raw=unit(.46*raw+.54*(A@raw))
 out=n.copy();m=w>0
 out[m]=unit(n[m]+w[m,None]*(raw[j[m]]-n[m]))
 return out
def throat(q,n,f):
 # Only move the interior rows. Blend the floor into the neck while
 # keeping the 29 shared vertices and the cheek-side rows fixed.
 u=s(q);assert u.shape==(19*29,3)
 goal=np.array([
 [473.23,469.10,461.8],[471.95,468.13,461.1],[470.66,467.06,460.3],
 [469.39,465.99,459.47],[468.15,464.94,458.40],[466.94,463.90,457.32],
 [465.72,462.86,456.29],[464.49,461.82,455.24],[463.25,460.74,454.22],
 [462.06,459.40,453.10],[460.40,457.85,451.10],[458.26,455.92,449.00],
 [456.16,453.23,447.66]])
 w=np.zeros(len(q))
 for j in range(1,12):
  for offset in range(-2,3):
   k=j*29+14+offset
   if u[k,1]<450:continue
   u[k,1]=goal[j,abs(offset)]
   w[k]=.94*sm(13,8,j)*sm(4,1,abs(offset))
 out=q.copy();out[w>0,1]=20.46-(u[w>0,1]-344)/130
 return out,normals(out,f,n,w)

def modify(src,variant,soften=False):
 parts=src.copy()
 for j,r in enumerate(parts):
  name,mat,p,f,W,uv,n,K=r
  if name not in ('Face_','02 Face·Mandible'):continue
  v=s(p);x,y,z=v.T
  d=shape(v,variant)
  if name=='Face_':d=smooth(d,p,f)
  q=p+d*np.array([1,-1,-1])/130
  strength=.92 if variant not in ('D','E') else .25+.55*g(x,18)*sm(129,151,z)
  n=normals(q,f,n,strength*sm(450,461,y)*sm(73,38,abs(x))*sm(52,95,z))
  if name=='02 Face·Mandible' and soften:q,n=throat(q,n,f)
  parts[j]=name,mat,q,f,W,uv,n,K
 a=next(r for r in parts if r[0]=='Face_')
 b=next(r for r in parts if r[0]=='02 Face·Mandible')
 tree=cKDTree(next(r for r in src if r[0]=='Face_')[2])
 dist,ids=tree.query(next(r for r in src if r[0]=='02 Face·Mandible')[2][:29])
 assert dist.max()<1e-6
 b[2][:29]=a[2][ids];b[6][:29]=a[6][ids]
 return parts
if __name__=='__main__':
 for file in sys.argv[2:] or ['refined.dat','look.dat']:
  P,B=prior(file)
  for key in ([*variants,'F'] if sys.argv[1]=='studies' else [sys.argv[1]]):
   parts=modify(P,'E' if key=='F' else key,key=='F')
   if sys.argv[1]=='studies':
    rows={r[0]:(r[2],r[6]) for r in parts if r[0] in ('Face_','02 Face·Mandible')}
    dump(rows,key+'.dat')
   else:dump((parts,B),file)
   v=s(next(t[2] for t in parts if t[0]=='Face_'))
   print(file,key,'chin',v[v[:,1].argmax()].round(3))
