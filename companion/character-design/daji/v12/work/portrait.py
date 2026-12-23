"""Daji V12. Refit the orbital mask and the submental / cervical transition.
The neutral face xy projection, lashes, expression tracks and topology come from V11.
Coordinates are in the original study frame, with z positive toward the camera.
"""
from sections import *
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline, PchipInterpolator

def sm(a,b,v):
 u=np.clip((v-a)/(b-a),0,1)
 return u*u*(3.-2.*u)
def unit(v):
 return v/np.maximum(1.e-12,np.linalg.norm(v,axis=1,keepdims=True))
def curve(y,t,smooth=False):
 u,z=np.array(t).T
 return (CubicSpline if smooth else PchipInterpolator)(u,z)(np.clip(y,u[0],u[-1]))
def gauss(a,w):return np.exp(-(a/w)**2)

def portrait(p):
 x,y,z=s(p).T;a=abs(x)
 # Constant orbital depth over both iris caps and the moving lid rims. Roll
 # the medial orbital wall into the bridge, fading to the temple at the sides.
 outer=curve(y,[(213,0),(238,.9),(266,6.8),(291,12.6),(310,15.6),(323,16.75),(334,16.85),(355,16.85),(374,15.8),(392,13.1),(408,9.1),(423,5.7),(443,2.3),(461,0)])
 inner=curve(y,[(230,0),(261,3.4),(291,7.6),(311,8.0),(324,7.5),(340,6.0),(351,3.45),(362,.23),(369,0)])
 under=sm(355,398,y)
 orbit=inner+(outer-inner)*(1-gauss(a,15.8+22*under))
 orbit+=sm(55,96,a)*sm(284,320,y)*sm(448,392,y)*(3.45+6.0*under)
 orbit*=sm(146,111,a)*sm(12,100,z)
 # The lower centre stays on the previously approved nose and lip contour.
 d=orbit*sm(465,438,y)
 # Coarse lateral cheek triangles with nearly collinear projected edges
 # need a locally affine depth gradient. Maintain their signed areas.
 rail=sm(80,92,a)*sm(118,106,a)*sm(352,372,y)*sm(429,402,y)*sm(45,74,z)*sm(108,84,z)
 d+=(18.45-.126*(y-390)-d)*rail
 q=p.copy();q[:,2]+=d/130.
 # Soften the floor of the mandible where it approaches the throat.
 floor=curve(z,[(35,0),(50,1.4),(65,2.7),(74,4.46),(77,4.81),(84,4.45),(90,3.55),(95,2.43),(104,1.16),(120,.37),(137,0)],True)
 floor*=sm(38,57,z)*sm(428,480,y)*gauss(a,34)
 q[:,1]-=floor/130.
 return q

# Distribute the additional volume at the throat over the entire neck, with a
# rounded fillet under the chin and a taper from the collar to the clavicle.
def throat(p):
 x,y,z=s(p).T;a=abs(x)
 back=curve(y,[(385,0),(423,2.3),(466,8),(505,12.7),(523,12.3),(548,8),(570,2.5),(590,0)])
 add=curve(y,[(388,0),(407,6),(432,12),(449,19.2),(461,25.85),(470,30.12),(477,29.17),(485,29.19),(492.5,29.35),(501,29.7),(511,29.6),(520,27.7),(531,23.1),(545,16.6),(565,7.0),(585,1.2),(596,0)])
 extent=sm(111,55,a)
 # Outside the front half of each section, drift as a continuous ellipse.
 u=sm(-64,38,z)
 dz=(back+(add-back)*u)*extent
 dz-=5.45*sm(8,42,a)*sm(66,46,a)*sm(5,33,z)*sm(411,462,y)*sm(510,469,y)
 dy=curve(y,[(398,0),(424,4),(446,9),(457,14.1),(464,16.24),(470,16.53),(477,14.48),(485,9.96),(493,5.95),(501,4.1),(511,2.6),(527,.7),(547,0)])*sm(-8,51,z)*sm(63,26,a)
 q=p.copy()
 q[:,1]-=dy/130.;q[:,2]-=dz/130.
 return q

def framing(p,i):
 # Allow the swept lock and its fine strands to clear the outer canthus
 # while preserving their entire xy shape when seen face-on.
 x,y,z=s(p).T
 move=(.39*sm(220,320,y)+.61*sm(302,334,y))*sm(400,354,y)*sm(42,105,x)*sm(-8,104,z)
 q=p.copy();q[:,2]+=34.1*move/130.
 # Sweep the opposite face-framing locks out of the eye line.
 if 1711<=i<=1725 or 1787<=i<=1800 or i in (2242,2247):
  u=(.46*sm(225,322,y)+.54*sm(299,333,y))*sm(404,343,y)
  if 1711<=i<=1725:
   dz=36.*sm(222,333,y)*sm(10,100,z)
  elif i<=1793:
   # The long lock curls clear of the cheek instead of terminating inside it.
   tip=sm(388,410,y)*sm(90,44,-x)
   dz=43.*u-28.8*tip
   q[:,0]-=(5.1*u+11.5*tip)/130.
   q[:,1]+=(1.48*tip-2.65*gauss(x+84,17)*sm(359,401,y))/130.
  else:
   dz=60.7*u-5.*gauss(y-383,12)
   q[:,1]+=(3.4*sm(81,42,-x)*sm(360,389,y)-1.4*gauss(x+87,14)*sm(350,375,y))/130.
   q[:,0]-=8.0*u/130.
  q[:,2]+=dz/130.
 if i in (2129,2143):
  # Keep the stray lock ending beside the earring and off the chin.
  q[:,2]+=44*sm(356,495,y)/130.
  q[:,1]+=38*sm(349,492,y)/130.
 return q

def field(p,fun):
 e=1.e-5
 return np.stack([(fun(p+d)-fun(p-d))/(2*e) for d in np.eye(3)*e],axis=1)
def transform(r,i):
 name,k,p,f,w,uv,n,keys=r
 neck=name=='Torso' or name.startswith(('06 Jewels·Choker','06 Jewels·Embroidery','06 Jewels·Collar','05 Swim·Moon halter'))
 head=name.startswith(('Face_','02 Face·Mandible','02 Face·Orbit','02 Face·V5','02 Face·V6','02 Face·Tide','02 Face·Temple')) or name=='Eye_'
 if name.startswith('06 Jewels·') and 361<=i<=429:
  q=p.copy();q[:,2]+=21./130.
  return name,k,q,f,w,uv,n,keys
 fringe=name.startswith(('03 Hair·Temple fan','03 Hair·Fringe','03 Hair·Brow silk','03 Hair·Wind filament','03 Hair·Swept part'))
 if k=='Skin' and name!='Torso':
  # Ear details keep the preceding untextured skin shader.
  return name,'EarSkin',p,f,w,uv,n,keys
 if not neck and not head and not fringe:return r
 fun=throat if neck else (lambda v:framing(v,i)) if fringe else portrait
 q=fun(p)
 if np.array_equal(q,p):return r
 active=np.flatnonzero(np.any(q!=p,axis=1))
 J=field(p[active],fun)
 det=np.linalg.det(J)
 if det.min()<.1:print('Jacobian',name,det.min(),s(p[active])[det.argmin()])
 assert det.min()>.04
 N=n.copy()
 N1=unit(np.linalg.solve(J,n[active,...,None])[...,0])
 blend=.30 if name=='Face_' or name=='02 Face·Mandible' else 1.
 N[active]=unit(n[active]+(N1-n[active])*blend)
 if name=='Torso':
  # Feather the normal change to soften the reflected band under the jaw.
  N[active]=unit(.56*n[active]+.44*N[active])
  # Keep the curved submental area attached to the skull in extension.
  x,y,z=s(p).T
  w=w.copy()
  for i in active:
   if not 411<y[i]<512:continue
   h=sm(-12,50,z[i])*sm(62,19,abs(x[i]))*sm(411,437,y[i])*sm(512,490,y[i])
   if h==0:continue
   row=dict(w[i])
   headweight=sm(500,463,y[i])
   if 21 in row:continue
   h0=row.get(23,0.)
   h1=h0+(headweight-h0)*h
   w[i]=[(j,float(v)) for j,v in [(22,1-h1),(23,h1)] if v>1e-8]
 K={}
 for tag,(ids,d) in keys.items():
  K[tag]=(ids,fun(p[ids]+d)-q[ids])
 return name,k,q,f,w,uv,N,K
def build(file):
 P,B=prior(file)
 Q=[transform(r,i) for i,r in enumerate(P)]
 # Maintain the original eye-to-pivot lever arm and the full IK chain.
 bones=list(B)
 for i,(name,parent,pos) in enumerate(B):
  if i in range(25,37):
   assert '目' in name
   t=np.asarray(pos).copy();t[2]+=16.85/130.
   bones[i]=(name,parent,t.tolist())
 face,mand=[next(r for r in Q if r[0]==name) for name in ('Face_','02 Face·Mandible')]
 d,idx=cKDTree(face[2]).query(mand[2][:29]);assert d.max()<1.e-6
 mand[2][:29]=face[2][idx];mand[6][:29]=face[6][idx]
 print(file,'objects',len(Q),'changes',len([1 for a,b in zip(P,Q) if not np.array_equal(a[2],b[2])]))
 dump((Q,bones),file)
if __name__=='__main__':
 for f in sys.argv[1:] or ['refined.dat','look.dat']:build(f)
