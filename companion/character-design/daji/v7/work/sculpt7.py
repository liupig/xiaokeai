"""Sculpt in head space. Retain frontal XY and UV, reshape the sagittal and transverse curves.
Distances in the reference-plane units used by V6. Forward depth is positive."""
from sections import *
from shape import sm,mix,calc_normal,PC
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
def G(x,w):return np.exp(-(x/w)**2)
def F(x,w):return np.exp(-(x/w)**4)
def curve(y,rows):
 a,b=np.array(rows).T;return PC(a,b)(np.clip(y,a[0],a[-1]))
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1.e-12)
def space(x,y,d):return np.stack([x/130,20.46+(344-y)/130,-d/130],1)
# Depth at half-widths 0, 5, 10, 15, 21, 29, 40. Slope is zero at centre.
# Transition from the glabella into a single soft bridge. Keep distinct alae.
xknots=[0,5,10,15,21,29,40]
cross=np.array([
 [315,176.0,175.6,175.1,174.1,172.8,170.2,166.9],
 [326,173.8,173.5,172.6,171.1,168.6,165.3,161.4],
 [336,171.3,170.4,168.8,166.2,163.5,159.3,157.5],
 [344,170.1,169.2,167.1,164.5,161.7,157.8,156.0],
 [350,170.5,169.6,167.5,165.2,162.3,159.5,157.6],
 [359,173.6,172.2,169.6,166.9,164.1,162.3,161.5],
 [368,178.35,176.7,173.6,169.9,166.7,164.6,163.2],
 [377,183.5,182.2,178.0,172.9,168.4,165.7,164.2],
 [383,187.7,186.2,181.6,174.8,169.8,166.6,164.6],
 [387.5,190.6,189.3,184.7,177.0,171.2,167.5,164.6],
 [390,191.0,189.7,185.6,179.0,172.3,167.8,164.6],
 [393,190.1,188.8,185.4,180.6,173.0,168.3,164.6],
 [396.5,186.8,185.3,183.6,180.3,173.2,168.6,164.2],
 [399.5,182.8,180.7,180.1,178.1,172.65,168.6,163.9],
 [402.5,179.2,177.7,177.6,176.4,172.3,168.5,163.7],
 [406.5,176.2,175.7,175.6,174.2,172.3,168.8,163.8],
 [411.0,175.55,175.4,174.7,173.9,172.25,169.0,164.2],
 [416.0,176.4,176.25,175.5,174.25,172.8,169.3,164.7],
 [421.0,177.65,177.6,176.9,175.4,173.2,169.4,164.6],
 [426.0,179.2,179.2,178.7,177.35,174.4,168.9,163.5]])
drows=PC(cross[:,0],cross[:,1:],axis=0)
def crossdepth(a,y):
 v=drows(np.clip(y,cross[0,0],cross[-1,0]))
 coeff=CubicSpline(xknots,v.T,axis=0,bc_type=((1,np.zeros(len(a))),'natural')).c
 x=np.minimum(a,40)
 j=np.clip(np.searchsorted(xknots,x)-1,0,len(xknots)-2)
 dx=x-np.asarray(xknots)[j];c=coeff[:,j,np.arange(len(j))]
 return ((c[0]*dx+c[1])*dx+c[2])*dx+c[3]
def foundation(a,y,d):
 orbital=(6.15*G(a-34,37)+2.98*G(a-70,31))*G(y-344,24)
 cheek=(6.8*G(a-39,40)+2.9*G(a-68,26))*G(y-383,38)
 malar=3.0*G(a-57,20)*G(y-419,32)
 cheek-=5.5*G(a-65,24)*G(y-379,24) + 1.75*G(a-77,19)*G(y-364,14)
 malar-=3.83*G(a-44,18)*G(y-420,14)+2.35*G(a-56,15)*G(y-433,12)
 return (orbital+cheek+malar)*sm(81,125,d)*sm(112,83,a)
def mouthdelta(a,y,d):
 # Deltas for upper vermilion, lower vermilion, sublabial fold and chin.
 # The lip aperture is moved with its lining, teeth and tongue.
 central=curve(y,[(375,0),(392,-2.0),(400,-7.3),(408,-7.45),(414,-8.6),(419,-9.32),(423,-10.02),
  (426.9,-10.20),(429.4,-9.03),(431.3,-6.61),(432.9,-5.4),(435.2,-4.57),(437.4,-4.31),
  (440.3,-5.87),(443.4,-7.68),(445.4,-7.06),(448.1,-4.43),(451.5,-.79),(454.9,3.56),(458.8,6.51),
  (463.1,8.28),(468,9.25),(473,10.37),(480.5,11.38),(486.5,11.37),(491,9.75),(495.5,7),(503,3)])
 t=mix(G(a,33.5),G(a,44.4),sm(449,474,y))
 amt=central*t
 amt-=2.36*G(a-20.4,8.24)*G(y-431.0,5.3)
 amt+=1.8*G(a-28,15)*G(y-453.2,6.2)
 amt-=1.15*G(a-8,7)*G(y-427.4,2.8)
 amt+=5.0*G(a-27,16)*G(y-465,14)+1.5*G(a-38,11)*G(y-459,11)
 amt+=.78*G(a,13)*G(y-427,5)
 return amt*sm(105.,141.,d)
def sculpt(p,name):
 x,y,d=s(p).T;a=abs(x);e=foundation(a,y,d)
 D=d+e
 if name=='Face_' or name.startswith('Face_Mouth') or name.startswith('02 Face·Tide'):
  D+=mouthdelta(a,y,d)
 if name=='Face_':
  nasal=sm(317,340,y)*sm(426,415,y)*sm(41,19,a)*sm(118,145,d)
  # Preserve the original contours right at the inner eye boundaries.
  nasal*=1-.925*sm(13,26,a)*F(y-344,13)
  m=nasal>0
  U,V=a[m],y[m]
  target=crossdepth(U,V)
  target-=1.57*G(U-9.3,3.16)*G(V-400.25,1.72)+.65*G(U-18.2,2.62)*G(V-398.9,4.85)
  target+=.35*G(U,3.1)*G(V-402.5,3.8)
  target+=2.7*G(U,12)*G(V-387,6.85)-.84*G(U,12)*G(V-370,11)
  D[m]=mix(D[m],target,nasal[m])
  # Limit front projection of the lips, round the upper lip at its summit.
  mid=sm(415,423,y)*sm(433.8,429.5,y)*sm(29,9,a)*sm(175,186,d)
  upper=curve(y,[(412,175.68),(416,176.33),(420,177.48),(423,178.74),(425.9,179.14),(428.1,178.71),(430.2,176.91),(432.7,172.61),(436,172.43)])
  D=mix(D,upper+1.45*G(y-426.8,5)-.0093*a*a+.22*G(a-8,3.8),.76*mid)
 if name=='Face_Mouthin':
  # Leave the rim welded to the vermilion. Give the inner lining room behind open vowel shapes.
  D-=(5.55*sm(434.7,437.8,y)+4.25*sm(439,451,y))*G(a,35)*sm(121,151,d)
 if name=='Face_Mouthtooth':D-=.38*F(y-433.5,11)*G(a,25)
 if name=='02 Face·Orbit':
  D+=3.85*G(a-40,25)*G(y-345,17)*sm(119,147,d)
 if name in ('Face_','02 Face·Mandible'):
  # Blend the chin pad into the submandibular surface and throat.
  Y=y-19.2*sm(142,31,d)*sm(421,475,y)*sm(82,38,a)
  Y-=3.36*G(d-110,36)*sm(455,488,y)*G(a,41)
  Y-=1.04*G(d-145,19)*sm(484,496,y)
  D+=3.7*G(d-121,22)*sm(465,494,y)*G(a,35)
 else:Y=y
 return space(x,Y,D)
def smooth(n,f,k):
 edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
 A=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(n),len(n))).tocsr();A=A+A.T
 d=np.maximum(A.sum(1).A,1.)
 for _ in range(k):n=unit(.58*n+.42*(A@n/d))
 return n
def normal(q,f,n):
 x,y,d=s(q).T;a=abs(x)
 raw=calc_normal(q,f)
 if (raw*n).sum()<0:raw*=-1
 raw=smooth(raw,f,5)
 w=(.60*F(x,29)*F(y-381,32)+.46*F(x,33)*F(y-434,17)+.28*G(a,47)*G(y-461,36)+.118*G(y-394,76))*sm(103,142,d)
 return unit(mix(n,raw,np.minimum(.89,w)[:,None]))
def fix(row):
 nm,k,p,f,w,uv,n,K=row
 permitted=('Face_','Eye_','02 Face·Tide','02 Face·V','02 Face·Orbit','02 Face·Mandible')
 if not nm.startswith(permitted):return row
 q=sculpt(p,nm)
 keys={}
 for tag,(i,d) in K.items():
  # Rest-space transport keeps shape deltas intact at the teeth and lip margins.
  # Do not project a talking mouth back onto the neutral expression.
  x,y,z=s(p[i]).T
  t=sm(388,412,y) if tag in 'あいうえお' else np.zeros(len(i))
  z2=sculpt(p[i]+d,nm)-q[i]
  keys[tag]=(i,mix(z2,d,t[:,None]))
 if nm=='Face_':
  n=normal(q,f,n)
  # Remap the separate underside UV island into clear skin, avoiding the red rim.
  x,y,d=s(p).T;uv=uv.copy()
  m=(y>350)&(uv[:,1]<.195)&(np.abs(x)<110)
  uv[m,0]=.48+.000475*x[m]
  uv[m,1]=.116-.027*sm(56,99,np.abs(x[m]))+.018*sm(67,116,d[m])
 if nm=='02 Face·Mandible':
  x,y,d=s(p).T;uv=uv.copy()
  uv[:,0]=.48+.000475*x
  uv[:,1]=.115-.027*sm(56,99,abs(x))-.038*sm(62,-11,d)
 return (nm,k,q,f,w,uv,n,keys)
def jawjoin(parts):
 face=next(r for r in parts if r[0]=='Face_')
 jaw=next(r for r in parts if r[0]=='02 Face·Mandible')
 faceQ=face[2];jawQ=jaw[2].reshape(19,29,3);n=jaw[6].reshape(19,29,3)
 dist,idx=cKDTree(faceQ).query(jawQ[0]);assert np.max(dist)<.012,dist
 err=faceQ[idx]-jawQ[0]
 jawQ+=err[None,:,:]*(1-np.linspace(0,1,19)[:,None,None])**3
 orig=n.copy();calc=calc_normal(jaw[2],jaw[3]).reshape(n.shape)
 if np.sum(calc*orig)<0:calc*=-1
 n[:]=unit(mix(orig,calc,.48).reshape(-1,3)).reshape(n.shape)
 n[:5]=mix(n[:5],face[6][idx][None],np.linspace(1,0,5)[:,None,None])
 n[:]=unit(n.reshape(-1,3)).reshape(n.shape)
def build(file):
 from finish7 import side
 src,bones=prior(file);parts=[fix(r) for r in src]
 jawjoin(parts)
 side(parts)
 dump((parts,bones),file)
 print(file,len(parts),sum(len(r[2]) for r in parts))
if __name__=='__main__':
 build('refined.dat');build('look.dat')
