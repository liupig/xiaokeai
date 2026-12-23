"""Transfer the lateral curvature of the source head and re-sculpt central features.
The correspondence field lives in head space, independent of camera or pose."""
from sections import *
from shape import calc_normal,sm,mix,PC
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from crest import project_crest,unit
def G(t,w):return np.exp(-(t/w)**2)
def F(t,w):return np.exp(-(t/w)**4)
def line(x,rows):
 a,b=np.array(rows).T;return PC(a,b)(np.clip(x,a[0],a[-1]))
def space(x,y,d):return np.stack([x/130,20.46+(344-y)/130,-d/130],1)
def field():
 # Original V37 indices survive as the coarse cage of the subdivided face.
 orig=s(load('native.dat')[0][0][2]);base=s(prior()[0][1][2][:len(orig)])
 assert np.median(abs(orig[:,0]-base[:,0]))<5
 x,y,d=base.T
 use=(y>255)&(d>85)&(abs(x)<118)
 offset=(orig[use,2]-d[use]).clip(-30,8)
 cloud=base[use].copy();cloud[:,0]=abs(cloud[:,0]);cloud[:,2]*=.39
 tree=cKDTree(cloud)
 density=np.maximum(tree.query(cloud,k=12)[0][:,-1],1.5)**1.4
 def sample(a,y,d):
  dist,ids=tree.query(np.stack([a,y,d*.39],1),k=60)
  wt=np.exp(-np.minimum(110,(dist/13.7)**2))*density[ids]
  return np.sum(wt*offset[ids],axis=1)/np.maximum(1e-70,np.sum(wt,axis=1))
 return sample
native=field()
# Nasal meridians: aligned to V37, with a small rounded tip and a separate wing.
knots=[0,4,8,12,16,22,30,41]
net=np.array([
 [324,171.6,171.1,169.9,168.3,166.4,164.4,162.0,160.2],
 [336,166.5,166.0,164.6,162.5,160.5,157.6,154.1,152.3],
 [345,163.8,163.2,161.5,159.3,157.3,154.5,151.5,149.1],
 [353,163.6,162.8,161.0,158.7,156.7,154.4,151.4,149.4],
 [361,165.1,164.3,162.4,160.1,157.9,155.1,152.8,151.2],
 [370,169.7,168.1,165.6,162.4,159.9,157.1,154.2,152.0],
 [376,174.65,172.8,169.0,165.0,161.7,158.4,155.2,152.6],
 [381,180.4,178.1,172.5,167.3,163.4,159.6,156.1,153.0],
 [385,186.3,183.8,175.6,169.2,165.0,160.5,156.7,153.3],
 [387.8,190.25,186.7,178.5,170.8,166.3,161.2,157.0,153.45],
 [389.8,190.9,187.9,180.4,172.5,167.6,161.9,157.1,153.4],
 [393,189.75,187.35,181.5,174.2,169.45,162.54,157.35,153.2],
 [396,187.25,185.1,181.0,175.25,170.2,162.8,157.5,153.03],
 [400,182.4,180.9,177.25,174.5,170.5,163.35,157.55,152.9],
 [404,176.8,175.8,173.65,172.5,169.5,163.4,157.4,152.4],
 [409,171.9,171.4,170.35,168.75,166.25,162.5,157.45,151.7],
 [413,170.2,170.0,169.15,167.4,165.15,161.7,156.86,151.2],
 [418,170.35,169.98,169.1,167.0,164.14,160.14,155.0,149.2],
 [423,172.1,171.58,170.55,168.18,164.05,159.0,153.35,148.32]])
rows=PC(net[:,0],net[:,1:],axis=0)
def surface(a,y):
 v=rows(np.clip(y,324,423))
 c=CubicSpline(knots,v.T,axis=0,bc_type=((1,np.zeros(len(a))),'natural')).c
 i=np.clip(np.searchsorted(knots,a)-1,0,len(knots)-2);t=a-np.asarray(knots)[i]
 A,B,C,D=c[:,i,np.arange(len(a))]
 return ((A*t+B)*t+C)*t+D
def warp(p,name):
 x,y,d=s(p).T;a=abs(x)
 t=sm(74,130,d)*sm(255,324,y)*sm(122,101,a)
 delta=native(a,y,d)
 # Restore original zygomatic volume and a more wrapped eye socket.
 eye=sm(305,332,y)*sm(396,349,y)
 delta=mix(delta*.78,-7.45-6.*sm(21,68,a)-5.6*sm(65,99,a),eye*.84)
 delta+=1.4*G(y-371,29)*G(a-40,35)
 delta-=3.3*G(a-87,18)*G(y-387,36)
 # Carry the corners back along the muzzle. Transport lining and tongue with the lips.
 lip=line(y,[(390,-3),(409,-5.2),(417,-6.46),(424,-6.9),(427,-7.25),(430,-7.91),(433,-8.05),(437,-8.9),(442,-10.9),(447,-11.52),(453,-10.55),(458,-10.26),(464,-11.45),(473,-12.4),(478,-12.2),(483,-11.08),(489,-9.4),(494,-8)])
 lip-=line(y,[(393,7),(408,9.5),(424,14.1),(433,13.64),(442,11.56),(453,11.5),(466,8.1),(481,3.25),(491,1.21)])*sm(0,34,a)
 lip-=1.45*G(a-19,7.1)*G(y-434,6.7)
 lip+=2.23*G(a-23,14)*G(y-470,12.5)
 delta=mix(delta,lip,sm(396,419,y)*sm(66,33,a)*sm(110,151,d))
 D=d+delta*t
 if name=='Face_Mouthin':
  D-=3.85*sm(435,440,y)*sm(122,151,d)*G(a,37)
 if name=='Face_Mouthtooth':
  D-=1.85*sm(436,442,y)*G(a,31)
 if name=='Face_':
  w=sm(318,343,y)*sm(425,417,y)*sm(42,20,a)*sm(122,148,d)
  w*=1-sm(12,25,a)*F(y-345,13)
  m=w>0;u=a[m];v=y[m]
  z=surface(u,v)-1.85*G(u-9.4,3.02)*G(v-400,1.9)-.77*G(u-18,2.27)*G(v-400.5,4.25)
  z-=4.26*G(u-10.6,5.1)*G(v-399.8,6.2)+1.45*G(u-15,5.8)*G(v-392.5,8.4)
  D[m]=mix(D[m],z,w[m])
 # Underside. Keep the jaw line continuous from the chin pad into the neck.
 Y=y.copy()
 if name in ('Face_','02 Face·Mandible'):
  k=line(d,[(-35,0),(-9,3),(16,10),(30,14),(39,21.2),(45,21.9),(53,21.9),(66,17.4),(82,14.85),(100,9.83),(120,3.58),(132,1.8),(141,1.15),(147,0),(164,0)])
  Y+=k*sm(393,452,y)*mix(sm(65,6,a),sm(56,0,a),sm(100,48,d))
  Y-=1.6*sm(472,491,y)*sm(9,23,a)
  Y-=2.1*sm(462,482,y)*sm(5,35,a)*G(d-118,16)
  Y+=.58*G(a,9)*sm(478,492,y)
  D+=(1.42*G(y-473.8,8)+1.05*G(y-481.4,5.6)-.38*G(y-458,4.2))*G(a,17)*sm(118,145,d)
  D+=1.55*G(a,11)*G(y-490,5.3)*sm(121,144,d)
  Y-=.85*G(d-140,9.8)*G(a,19)*sm(478,491,y)
 return space(x,Y,D)
def normals(q,f,n):
 raw=calc_normal(q,f)
 if (raw*n).sum()<0:raw*=-1
 e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
 A=coo_matrix((np.ones(len(e)),e.T),shape=(len(q),len(q))).tocsr();A=A+A.T
 count=np.maximum(A.sum(1).A,1.)
 for _ in range(6):raw=unit(raw*.53+.47*(A@raw/count))
 x,y,d=s(q).T
 w=sm(273,332,y)*(.22*sm(82,133,d)+.53*F(x,27)*F(y-378,36)+.26*G(x,37)*G(y-427,32))
 return unit(mix(n,raw,np.clip(w,0,.8)[:,None]))
def framing(p,name):
 x,y,d=s(p).T;a=abs(x)
 if name=='Torso':
  # Round the submental angle with a gradual flare confined above the collar.
  t=sm(3,35,d)*sm(51,15,a)*sm(399,451,y)*sm(515,452,y)
  d+=28.5*t+3.35*G(y-483,8.7)*sm(8,36,d)*sm(48,14,a)
 else:
  fall=sm(284,349,y)*sm(72,112,a)
  d-=fall*np.where(x>0,35.,40.-16.*sm(121,160,d))*sm(59,119,d)
  d+=4.8*G(a,41)*sm(289,357,y)
 return space(x,y,d)
def rework(r):
 name,k,p,f,W,uv,n,K=r
 if name=='06 Jewels·Collar':
  q=p.copy();q[:,2]+=15.4/130
  return name,k,q,f,W,uv,n,K
 if name=='Torso' or name.startswith(('03 Hair·Temple fan','03 Hair·Fringe','03 Hair·Brow silk')):
  q=framing(p,name)
  if name=='Torso':
   keep=s(p)[:,1]>=515;q[keep]=p[keep]
   raw=calc_normal(q,f)
   if (raw*n).sum()<0:raw*=-1
   x,y,z=s(p).T;h=sm(518,475,y)*sm(10,36,z)
   n=unit(mix(n,raw,h[:,None]))
  return name,k,q,f,W,uv,n,K
 if not name.startswith(('Face_','Eye_','02 Face·V','02 Face·Orbit','02 Face·Mandible')):return r
 q=warp(p,name)
 keys={}
 for tag,(i,d) in K.items():
  if tag in 'あいうえお':
   # Re-roll the vermilion over the opening in the posed frame. The centre of
   # the lower lip must stay forward of the aperture during a wide vowel.
   X,Y,Z=s(q[i]+d).T
   edge,peak,amt={'あ':(441.0,447.85,1.),'い':(438.5,445.9,.9),'う':(438.2,445.2,.77),'え':(441.1,448,1.),'お':(443.8,450.4,.92)}[tag]
   dz=(-4.55*G(Y-edge,2.84)+5.1*G(Y-peak,4.58)+.96*G(Y-peak-4.,5.8))*amt
   dz*=sm(28,10,abs(X))*sm(123,153,Z)
   if name=='Face_Mouthtooth':dz=np.minimum(0.,dz)
   if name=='Face_Mouthin':dz=np.minimum(0.,dz)
   z=d.copy();z[:,2]-=dz/130
   keys[tag]=(i,z);continue
  z=warp(p[i]+d,name)-q[i]
  keys[tag]=(i,z)
 if name=='Face_':n=normals(q,f,n)
 if name=='02 Face·Mandible':
  raw=calc_normal(q,f)
  if (raw*n).sum()<0:raw*=-1
  n=unit(mix(n,raw,.37))
 return name,k,q,f,W,uv,n,keys
def build(file):
 src,B=prior(file);P=[rework(r) for r in src]
 r=next(r for r in P if r[0]=='Face_');j=next(r for r in P if r[0]=='02 Face·Mandible')
 dist,near=cKDTree(r[2]).query(j[2][:29])
 print('seam before weld',dist.max())
 j[2][:29]=r[2][near];j[6][:29]=r[6][near]
 # Move the entire comb as one rigid unit. No scaling or shearing of its pearls.
 if file=='look.dat':
  begin=next(i for i,row in enumerate(P) if row[0]=='06 Jewels·Hairpin')
  end=next(i for i,row in enumerate(P) if row[0]=='06 Jewels·Cuff')
  for i in range(begin,end):
   nm,k,p,f,w,u,n,K=P[i];q=p.copy();q[:,2]+=35.0/130
   P[i]=(nm,k,q,f,w,u,n,K)
 project_crest(P)
 dump((P,B),file)
if __name__=='__main__':
 build('refined.dat');build('look.dat')
