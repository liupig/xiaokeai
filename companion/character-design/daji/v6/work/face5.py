"""Front-only facial retopology, rest sculpture and expression-key transport.
Drawing coordinates use 130 px per PMX unit, centred under the brow part."""
from shape import *
from scipy.sparse import coo_matrix,csr_matrix,eye,vstack
from scipy.sparse.csgraph import connected_components
import json
v4=root.parent/'v4'
def read(n):return pickle.load(open(v4/'work'/n,'rb'))
def unit(p):return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1e-9)
def screen(p):return np.stack([p[:,0]*130,344+(20.46-p[:,1])*130,p[:,2]],axis=1)
def xyz(x,y,z):return np.stack([x/130,20.46+(344-y)/130,z],axis=1)
def G(x,w):return np.exp(-(x/w)**2)
def F(x,w):return np.exp(-(x/w)**4)
def smooth(x,keys):
 a,b=np.array(keys).T
 return PC(a,b)(np.clip(x,a[0],a[-1]))
def components(p,f):
 E=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
 return connected_components(coo_matrix((np.ones(len(E)),E.T),shape=(len(p),len(p))),directed=False)[1]
def refine(row):
 name,k,p,f,w,uv,n,K=row
 mat=eye(len(p),format='csr')
 # Split each shared edge once, including triangles next to the refined zone.
 for h in range(5):
  X=screen(mat@p);ne=len(X)
  edges,ix=np.unique(np.sort(f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0,return_inverse=True)
  edge=X[edges];x,y,z=edge.mean(1).T
  D=np.linalg.norm(edge[:,1]-edge[:,0],axis=1)
  central=(abs(x)<38)&(y>348)&(y<458)&(z<-.97)
  detail=(abs(x)<21)&(y>368)&(y<412)&(z<-1.08)
  lips=(abs(x)<30)&(y>415)&(y<450)&(z<-1.09)
  mid=(abs(x)<109)&(y>299)&(y<487)&(z<-.61)
  level=np.where(detail,1.07,np.where(lips,1.65,np.where(central,2.95,5.55)))
  keep=(D>level)&mid
  if not np.any(keep):break
  off=np.full(len(edges),-1,dtype=int);off[keep]=ne+np.arange(keep.sum())
  nextrows=coo_matrix((np.full(2*keep.sum(),.5),(np.arange(keep.sum()).repeat(2),edges[keep].ravel())),shape=(keep.sum(),ne)).tocsr()
  mat=vstack([mat,nextrows@mat],format='csr')
  ijk=off[ix.reshape(-1,3)];count=(ijk>=0).sum(1)
  rows=[f[count==0]]
  mask=count==3;a,b,c=f[mask].T;u,v,w0=ijk[mask].T
  rows.extend([np.stack(t,1) for t in [(a,u,w0),(u,b,v),(w0,v,c),(u,v,w0)]])
  for j in range(3):
   mask=(count==1)&(ijk[:,j]>=0)
   a,b,c=np.roll(f[mask],-j,axis=1).T;u=ijk[mask,j]
   rows.extend([np.stack(t,1) for t in [(a,u,c),(u,b,c)]])
   mask=(count==2)&(ijk[:,(j+2)%3]<0)
   a,b,c=np.roll(f[mask],-j,axis=1).T;u,v,_=np.roll(ijk[mask],-j,axis=1).T
   rows.extend([np.stack(t,1) for t in [(a,u,c),(u,b,v),(u,v,c)]])
  f=np.vstack(rows)
 keys={}
 for key,(ids,d) in K.items():
  delta=mat[:,ids]@d;mask=np.flatnonzero(np.linalg.norm(delta,axis=1)>1e-8)
  keys[key]=(mask,delta[mask])
 return (name,k,mat@p,f,[[(23,1.)]]*mat.shape[0],mat@uv,unit(mat@n),keys)
def warp(p,name):
 x,y,z=screen(p).T;a=abs(x);s=np.sign(x)
 # Keep the eye line horizontal. Soften inner canthus and lift the brow apex.
 face=sm(-.35,-1.,z)
 eye=sm(11.,27.,a)*sm(122.,102.,a)*sm(302,327,y)*sm(388,358,y)
 E=eye*face
 dy=smooth(a,[(0,-3),(22,-4.85),(36,-3.28),(50,-1.63),(60,-.47),(73,.45),(87,1.19),(101,.88),(112,-.08)])
 Y=y+E*(dy-.074*(y-344)*G(y-344,19))
 X=x+s*E*(.028*(60-a)+.13)
 Z=z+.012*G(y-316,16)*G(a-52,43)*face
 if name=='Face_Eyebrow':
  X=x+s*(-4.76*G(a-24,17)+1.25*G(a-97,20))
  Y=y-2.24*G(a-76,26)+1.2*G(a-32,10)+2.31*G(a-107,12)
  Z=z-.011
 if name=='Eye_':
  X=s*(59.83+(a-59.86)*.921);Y=342.21+.952*(y-343.7)+.008*(a-60);Z=z-.004
 if name=='Face_Eyewhite':Z-=.004
 if name=='02 Face·Orbit':
  # Sclera fitted behind the mobile iris across the whole aperture, including outer corner.
  u=(a-50.36)/19.48;v=(y-345.17)/15.98
  X=s*(60.5+u*38.8);Y=343.26+v*17.72
  Z=-.991+(z+.93)*.502+.058*u+.010*u**2+.117*sm(.56,1.,u)
 if name=='Face_Mouthtooth':
  Y+=2.96*sm(428,430,y)*sm(437,433,y)*G(a,14)
 if name.startswith('02 Face·Tide'):
  X=73+(X-73)*.883+2.3
  Y=380+(Y-380)*.938-1.75
 # Lift upper cheeks, lengthen the lower face subtly, round the chin rather than adding a tip.
 if name in ['Face_','02 Face·Mandible'] or name.startswith('02 Face·Tide'):
  d=smooth(y,[(325,0),(360,1.08),(382,2.8),(407,3.14),(426,3.77),(444,3.15),(462,1.36),(475,.78),(483,1.37),(488,2.29),(492,2.62)])
  X+=s*d*sm(17.,75.,a)*sm(117,99,a)
  Y+=sm(441,492,y)*(3.38+1.7*G(a-14,15)-.87*G(a,5))
  X+=s*2.52*sm(475,490,y)*sm(0,11,a)
  Z-=face*.031*G(a-61,26)*G(y-382,22)
  Z-=face*.041*G(a,24)*G(y-474,13)
  Z+=face*.021*G(a,18)*G(y-455,7)
 # Nose in facial coordinates. The alar dome is distinct from the columella and nostril inset.
 if name=='Face_':
  nasal=sm(347,372,y)*sm(418,405,y)*sm(32,17,a)*sm(-.91,-1.125,z)
  surface=-1.189-.058*G(a,37)*G(y-395,31)-.156*G(a,30)*G(y-418,19)
  surface-=.144*G(a,7.89)*G(y-373,24)+.051*G(a,13.55)*G(y-371,19)
  surface-=.175*G(a,11.15)*G(y-389.8,10.5)+.047*G(a,6.8)*G(y-391.,7.29)
  surface-=.093*G(a-11.67,5.81)*G(y-397.32,6.91)+.062*G(a,4.78)*G(y-401.15,5.46)
  surface+=.026*G(a-8.4,3.33)*G(y-400.64,1.86)+.014*G(a-17.88,1.95)*G(y-398.4,6.71)
  Z=mix(Z,surface,nasal)
 if name.startswith('Face_Mouth') or name=='Face_':
  u=sm(398,420,y)*sm(466,444,y)*sm(67,28,a)*sm(-.62,-1.09,z)
  X+=x*.257*u
  Y+=u*(2.31+.037*(y-430)+1.18*G(a-16,7.25)+1.06*G(a-26,4.91)-.83*G(a-7.,4.93)*G(y-425,4.78))
  Y-=u*.52*G(a-5.73,4.1)*G(y-430,2.51)
  Y-=.32*u*sm(9,22,a)*G(y-430,3.93)*(Y-433.1)
  Y-=.54*u*G(a-25,3.61)
  Z+=u*(.018*G(y-419,7)-.034*G(y-426,3.75)*G(a-7,10.2)-.033*G(y-438,4.83)*F(a,16.71)+.012*G(a-25.,3.92)*G(y-430,3.84))
 return xyz(X,Y,Z)
def smooth_normals(p,f,n):
 raw=calc_normal(p,f)
 if (raw*n).sum()<0:raw*=-1
 e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
 A=coo_matrix((np.ones(len(e)),e.T),shape=(len(p),len(p))).tocsr();A=A+A.T;D=np.maximum(A.sum(1).A,1.)
 for _ in range(4):raw=unit(raw*.43+.57*(A@raw/D))
 x,y,z=screen(p).T
 t=(.74*F(x,22)*F(y-388,25)+.48*F(x,34)*F(y-434,16)+.132*G(y-402,73))*sm(-.53,-1.,z)
 return unit(mix(n,raw,sat(t)[:,None]))
def remap(row):
 name,k,p,f,w,uv,n,K=row
 if name=='Face_':name,k,p,f,w,uv,n,K=refine(row)
 if name.startswith(('Face_','Eye_','02 Face·')):
  q=warp(p,name);keys={}
  for key,(ids,d) in K.items():keys[key]=(ids,warp(p[ids]+d,name)-q[ids])
  if 'あ' in keys and (name=='Face_' or name.startswith('Face_Mouth')):
   ids,d=keys['あ'];base=np.zeros_like(p);base[ids]=d
   x,y,z=screen(q).T
   # Tiny relaxed opening. Full vowel shapes continue to reach the native endpoints.
   bias=.202*F(x,15.16)*sm(404,420,y)*sm(460,444,y)
   travel=base*bias[:,None];q=q+travel
   for key in 'あいうえお':
    if key not in keys:continue
    a,b=keys[key];v=-travel.copy();v[a]+=b;ii=np.flatnonzero(np.linalg.norm(v,axis=1)>1.e-8);keys[key]=(ii,v[ii])
  if name=='Face_':n=smooth_normals(q,f,n)
  if name=='Face_Eyewhite':
   r=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
   if np.sum(n[f].mean(1)*r)<0:f=f[:,::-1].copy()
   n=unit(n*.34+np.array([0,.025,-.68]))
  if name=='Face_Eyebrow':
   # Arch and taper; thinning the tail softens the heavy original bar.
   x,y,z=screen(q).T
   mid=smooth(abs(x),[(19,319.6),(31,315.4),(53,311.26),(74,308.4),(91,308.7),(110,311.49)])
   y=mid+(y-mid)*(.79+.398*G(abs(x)-41,26))
   q=xyz(x,y,z)
  return name,k,q,f,w,uv,n,keys
 return row
def process(file):
 parts,bones=read(file)
 parts=[remap(r) for r in parts if not r[0].startswith(('02 Face·Liner','Face_Noseline','02 Face·V5'))]
 from lashes5 import finish
 finish(parts)
 from inlay import tide
 tide(parts)
 dump((parts,bones),file)
 print(file,len(parts),sum(len(a[2]) for a in parts))
if __name__=='__main__':
 process('refined.dat');process('look.dat')
