"""Sculpt the labiomental fold and the chin in V8 head space.
Depth is measured in 1/130 PMX units. All fitting is independent of the camera.
"""
from sections import *
from finish import split,fair
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from shape import calc_normal,sm,mix
def unit(v):return v/np.maximum(1.e-12,np.linalg.norm(v,axis=1,keepdims=True))
def G(t,w):return np.exp(-(t/w)**2)
def curve(t,knots):
 x,d=np.array(knots).T
 return CubicSpline(x,d,bc_type='natural')(t.clip(x[0],x[-1]))
def grid(knots,rows):
 # Mirror the control net to give identical horizontal tangents at the centre.
 x=np.array(knots);h=np.array(rows);M=h[:,1:]
 return RectBivariateSpline(h[:,0],np.r_[-x[:0:-1],x],np.c_[M[:,:0:-1],M])
# Horizontal displacement along the oral arch. The centre retains a distinct
# top lip, the corners roll gradually back into the cheeks.
oral=grid([0,8,16,24,32,40,50,60,72],[
 [402,0,0,0,0,0,0,0,0,0],
 [409,-.2,-.1,.15,.4,.55,.38,.12,0,0],
 [415,-1.,-.8,.1,1.,1.6,1.4,.4,0,0],
 [420,-.96,-.72,.88,2.34,3.37,2.5,.7,0,0],
 [425,-1.65,-1.21,1.37,3.68,4.74,3.61,1.,-.22,0],
 [429,-1.31,-.93,1.54,3.96,5.25,3.76,.94,-.4,0],
 [432,-.13,.37,1.93,4.1,5.34,3.9,.84,-.62,0],
 [436,.33,.74,2.47,4.46,5.41,3.99,.78,-.74,0],
 [441,.64,1.22,2.85,5.09,5.9,4.58,.92,-.86,0],
 [445,.36,1.47,3.11,5.62,6.5,4.88,1.36,-.87,0],
 [450,.52,1.72,3.25,5.55,6.56,4.92,1.63,-.75,0],
 [459,1.21,1.8,3.57,5.91,6.26,5.44,2.58,-.45,0],
 [470,1.,1.4,3.5,5.5,5.8,4.24,2.,-.21,0]])
# Oblique sections through the chin pad including its underside. A smooth
# loft replaces the old abrupt switch between cheek and narrow central chin.
jaw=grid([0,10,20,30,40,50,60,70],[
 [431,167.0,163.5,157.5,151.7,145.9,141.8,138.0,132.2],
 [437,164.7,161.9,157.3,150.9,145.0,141.2,136.6,131.0],
 [441,162.7,160.8,156.5,150.6,144.8,141.,135.3,129.0],
 [445,160.7,159.2,155.7,150.1,144.6,140.5,133.8,126.7],
 [450,159.1,158.0,154.6,149.6,144.0,139.,132.2,124.7],
 [455,158.64,157.65,153.95,148.9,143.2,137.6,130.55,121.0],
 [460,158.91,157.62,153.44,147.86,141.5,134.9,127.3,116.5],
 [465,159.0,157.23,152.56,146.14,138.9,131.1,122.9,109.7],
 [470,158.36,156.3,150.9,143.2,135.,126.3,117.3,102.],
 [475,156.96,154.63,148.39,139.8,130.22,120.65,110.2,93.8],
 [480,154.73,152.22,145.3,135.9,125.3,114.85,102.,86.],
 [485,151.57,148.87,141.12,131.4,119.7,108.,90.,59.],
 [490,147.15,144.42,136.34,125.3,113.0,98.,81.,50.],
 [495,141.35,138.5,130.0,118.7,104.65,85.,61.,44.],
 [500,133.68,130.5,121.9,110.7,94.,65.,47.,31.],
 [507,119.,116.5,107.,90.,65.,46.,34.,19.]])
def reshape(p,isface):
 x,y,d=s(p).T;a=abs(x)
 gate=sm(403,414,y)*sm(74,50,a)*sm(91,130,d)
 t=oral.ev(y.clip(402,470),a.clip(0,72))*sm(482,456,y)
 t-=1.71*G(a-31,11)*G(y-432.5,7.7)
 t+=.32*G(a,16)*G(y-425.6,3.4)
 t-=.51*G(a,15)*G(y-431.5,1.18)
 if not isface:return t*gate
 # Work in the oblique parameterisation, but only move depth. The blend
 # interval starts further down towards the corners to preserve the oral rim.
 h=y-.57*(d-150)
 w=sm(434,449,h)*sm(438,450,y)*sm(508,485,h)*sm(63,43,a)*sm(99,125,d)
 t=mix(t,jaw.ev(h.clip(431,507),a.clip(0,70))-d,w)
 # Roll the bottom lip without touching the inner rim of the mouth.
 target=curve(y,[(434,164.9),(435.6,165.7),(437.6,167.0),(440,167.35),(443,166.37),(446,164.1),(449,161.98),(452,160.2),(455,159.05),(458,158.61),(462,158.69),(466,158.96),(470,159.0),(474,158.37),(478,157.19),(482,155.2),(487,151.14),(491,144.5)])
 target-=a*a*curve(y,[(434,.037),(440,.031),(446,.024),(453,.016),(459,.013),(465,.0157),(473,.0197),(482,.023),(490,.032)])
 t=mix(t,target-d,sm(435.6,439.6,y)*sm(483,476,y)*sm(21,7,a)*sm(128,151,d))
 return gate*t
def topology(p,f):
 # Coincident UV seams share a normal and a smoothing stencil.
 _,i,ids=np.unique(p.round(7),axis=0,return_index=True,return_inverse=True)
 ids=ids.ravel();ff=ids[f];edges=np.concatenate([ff[:,(0,1)],ff[:,(1,2)],ff[:,(2,0)]])
 ed=np.unique(np.sort(edges,axis=1),axis=0);l=np.linalg.norm(p[i][ed[:,0]]-p[i][ed[:,1]],axis=1)
 A=coo_matrix((1./np.maximum(.009,l),ed.T),shape=(len(i),len(i))).tocsr();A=A+A.T
 A=A.multiply(1./np.maximum(1.e-8,A.sum(1).A)).tocsr()
 return A,i,ids,ff
def corrected(p,q,f,n,top):
 A,i,ids,ff=top
 raw=calc_normal(q[i],ff)
 if (raw*n[i]).sum()<0:raw*=-1
 x,y,d=s(p[i]).T;a=abs(x)
 # Keep cupid's bow and wet line crisp. Use a wider normal filter across the
 # junction with cheek and jaw to keep specular travel continuous.
 base=raw.copy()
 for _ in range(3):base=unit(.49*base+.51*(A@base))
 soft=base.copy()
 for _ in range(9):soft=unit(.48*soft+.52*(A@soft))
 w=sm(403,420,y)*sm(82,51,a)*sm(87,122,d)
 lip=sm(414,425,y)*sm(454,444,y)*sm(40,20,a)
 out=unit(mix(n[i],mix(soft,base,lip[:,None]),w[:,None]*(.52-.19*lip[:,None])))
 return np.where((w>0)[ids,None],out[ids],n)
def smooth_depth(p,t,top):
 A,i,ids,ff=top
 x,y,d=s(p[i]).T;a=abs(x)
 # Gently diffuse depth normal to the fitted bands, never tangentially
 # collapse the original topology or average across the mouth opening.
 w=sm(404,423,y)*sm(80,56,a)*sm(94,121,d)*sm(494,483,y)
 w*=1.-.97*sm(413,424,y)*sm(454,444,y)*sm(42,19,a)
 v=d+t[i]
 for _ in range(6):
  u=(A@v-v)
  v+=w*(.38*u-.15*(A@u))
 return (v-d)[ids]
def fit_keys(p,q,K,top):
 x,y,d=s(p).T;a=abs(x);out={}
 A,i,ids,ff=top
 for tag,(I,off) in K.items():
  if tag not in 'あいうえお':
   out[tag]=I,off;continue
  # Read the displacement of each ring in rest space. Keep the same lip
  # roll at partial weights. The jaw opens back on an arc about the ears.
  z=np.zeros(len(p));z[I]=-off[:,2]*130
  back,peak,chin={'あ':(-3.35,-2.8,-4.42),'い':(-3.7,-1.65,-2.55),'う':(-1.18,1.52,.05),'え':(-3.18,-2.88,-3.52),'お':(-6.2,-4.85,-5.68)}[tag]
  intended=curve(y,[(434,back-1.18),(435.6,back-.75),(438.4,peak-.1),(440.4,peak),(445,peak-.27),(450,peak-.65),(459,chin+.34),(471,chin),(483,chin-.1)])
  m=sm(434.3,435.55,y)*sm(477,461,y)*sm(29,9,a)*sm(124,154,d)
  z=mix(z,intended,m)
  # Smooth posed depth, while respecting each independent lip border.
  posed=s(q[i])[:,2]+z[i]
  w=(sm(411,423,y)*sm(474,454,y)*sm(49,25,a)*sm(119,145,d))[i]
  for _ in range(7):
   u=A@posed-posed
   posed+=w*(.40*u-.10*(A@u))
  z+=((posed-(s(q[i])[:,2]+z[i]))[ids])
  if tag=='お':
   # Ease the tight turns of the rounded vowel in posed space. Carry the
   # correction out over neighbouring tissue rather than adjusting a single row.
   from scipy.interpolate import RBFInterpolator
   boundary=np.array([154,672,671,948,945,943,611,610,642,641,614,613,631,670,608,607,698,911,181,75,368,151,102,81,149,109,1033,78,450,452,454,180])
   posed=q.copy();posed[I]+=off
   a1,y1,_=s(posed)[boundary].T
   target=165.02-.268*(y1-424)-.037*(a1-1.26)**2
   adjust=target-(s(q)[boundary,2]+z[boundary])
   ref=s(p)/np.array([5.4,5.4,6.5])
   correction=RBFInterpolator(ref[boundary],adjust,kernel='gaussian',epsilon=.69,smoothing=.12,degree=-1)
   z[I]+=correction(ref[I])*.95
  delta=off.copy();delta[:,2]=-z[I]/130
  out[tag]=I,delta
 return out
def build(file):
 parts,bones=prior(file)
 for j,r in enumerate(parts):
  name,k,p,f,W,uv,n,K=r
  if name!='Face_' and not name.startswith('Face_Mouth'):continue
  face=name=='Face_'
  t=reshape(p,face)
  if face:
   top=topology(p,f);t=smooth_depth(p,t,top)
  q=p.copy();q[:,2]-=t/130
  if face:
   n=corrected(p,q,f,n,top);K=fit_keys(p,q,K,top)
   for limit in [3.8,2.48]:
    q,f,W,uv,n,K=split(q,f,W,uv,n,K,limit)
   before=q
   q=fair(q,f)
   n=corrected(before,q,f,n,topology(q,f))
   print('refined',len(q),len(f),np.max(abs(s(q)-s(before)),axis=0))
  parts[j]=name,k,q,f,W,uv,n,K
  print(name,round(t.min(),3),round(t.max(),3))
 from rim import rim
 rim(parts)
 dump((parts,bones),file)
if __name__=='__main__':
 for name in (sys.argv[1:] or ['refined.dat','look.dat']):build(name)
