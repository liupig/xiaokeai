"""V19 tailoring. Use the original V17 pattern blocks to regenerate V18, changing only the two swim pieces."""
from common import *
from math import pi,sin,cos
from scipy.interpolate import CubicSpline as CS,PchipInterpolator as PC,RectBivariateSpline
from scipy.spatial import ConvexHull
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates
def run(name):exec((work/(name+'.py')).read_text('utf-8-sig'),globals())
run('tools')
def mix(a,b,t):return a+(b-a)*t
def sm(a,b,t):
 k=np.clip((t-a)/(b-a),0,1);return k*k*(3-2*k)
def calc_normal(p,f):
 a,b,c=p[f].transpose(1,0,2);N=np.zeros_like(p);face=np.cross(b-a,c-a)
 for ix in f.T:np.add.at(N,ix,face)
 return unit(N)
def mat(H,W):return np.meshgrid(np.linspace(0,1,H),np.linspace(0,1,W),indexing='ij')
def vec(*v):return np.stack(np.broadcast_arrays(*v),-1)
def lerp(A,B,s):return mix(A,B,np.asarray(s)[...,None])
def patch(P,t,u):
 t,u=np.broadcast_arrays(t,u)
 return vec(*[map_coordinates(x,[t*(len(P)-1),u*(P.shape[1]-1)],order=3,mode='nearest') for x in P.transpose(2,0,1)])
def outline(n,P,w,r=.016,k='Gold',s=7):tube(n,k,P,r,w,S=s)
def course(n,P,w,r=.015,k='Gold'):
 for i in [0,-1]:outline(n,P[i],w,r,k)
def project(n,k,P,t,u,r,w,off=None):
 Q=patch(P,t,u)
 if off is not None:Q+=off
 outline(n,Q,w,r,k,5)
def bow(P,n,k,w,xy,width=.008,offset=None,count=29):
 q=spline(np.array(xy),count)
 project(n,k,P,q[:,1],q[:,0],width,w,offset)

a,bones=pickle.load(open(root.parent/'v17/work/look.dat','rb'))
assert a[220][0]=='05 Swim·Briefs' and a[1523][1]=='Jade'
# The face, hair, body, fur, hands, rig and morphs are passed through verbatim.
parts=[r for i,r in enumerate(a) if i<190 or i in (198,213,243,244,245,360) or 261<=i<=287 or 302<=i<=328 or 361<=i<512 or 779<=i<803 or 811<=i<1512 or i>=1529]
# Cross-section support function for the high hip. Keep the outer hull of the
# actual V17 skin. The symmetric envelope bridges between thighs under tension.
def hip_envelope():
 p,f=a[0][2:4];p=p.astype(float);q=p[f];q=q[(q[:,:,1].max(1)>10.78)&(q[:,:,1].min(1)<14)&(np.abs(q[:,:,0]).max(1)<2.74)]
 e=q.reshape(-1,3);g=np.roll(q,1,1).reshape(-1,3);ok=g[:,1]>e[:,1];e,g=e[ok],g[ok]
 ys=np.linspace(10.8,13.9,121);ang=np.linspace(-pi-.21,pi+.21,449);en=[]
 for y in ys:
  active=(e[:,1]<=y)&(g[:,1]>y);l=e[active];d=g[active]-l
  h=(l+d*((y-l[:,1])/d[:,1])[:,None])[:,[0,2]];h=(h-[0,.15])/[2.33,1.36];h=np.vstack((h,h*[-1,1]))
  eq=ConvexHull(h).equations
  r=1/np.max((eq[:,0,None]*np.sin(ang)-eq[:,1,None]*np.cos(ang))/(-eq[:,2,None]),axis=0)
  en.append(r)
 return RectBivariateSpline(ys,ang,gaussian_filter(np.array(en),(1.35,1.42)))
env=hip_envelope()
def hip(A,Y,D):
 A,Y,D=np.broadcast_arrays(A,Y,D);A=np.mod(A+pi,2*pi)-pi
 R=env.ev(Y,A);sa=np.sin(A);ca=np.cos(A)
 return vec((R*2.33+D)*sa,Y,.15-(R*1.36+D)*ca)
def hw(x,y,z):
 h=np.interp(y,[11.0,11.45,11.85,12.2,12.65,13.1],[1,.99,.81,.595,.23,0.])*sm(.015,.80,abs(x))**.57
 return [(17,1-h),(211 if x>0 else 207,h)]
def torso(x,y,z):
 f=sm(15.59,16.32,y);return [(20,1-f),(21,f)]
run('swim')
run('drape')
run('jewels')
run('seams')
for n,k,p,f,w,uv,N,K in parts:
 assert len(p)==len(w)==len(N)==len(uv) and np.all(np.isfinite(p)) and np.all(np.isfinite(N)),n
dump((parts,bones),'refined.dat');dump((parts,bones),'look.dat')
print('objects, vertices, triangles',len(parts),sum(len(r[2]) for r in parts),sum(len(r[3]) for r in parts))
