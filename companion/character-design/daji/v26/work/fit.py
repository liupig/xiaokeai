"""Paired, bone-local arm cross sections and redistribution of deltoid support."""
from localarms import *
from surface import heat,smooth_normals,ramp
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix,diags
import shutil
DRAFT='--draft' in sys.argv
if not (work/'temp/v25.dat').exists():
 p0,B0=source('v25');dump(([p0[0]],B0),'temp/v25.dat')
if not (work/'temp/v22.dat').exists():
 p0,B0=source('v22');dump(([p0[0]],B0),'temp/v22.dat')
A,B=load('temp/v25.dat') if DRAFT else source('v25')
A22,_=load('temp/v22.dat')
name,mat,P,F,W0,uv,N,K=A[0]
assert name=='Torso' and not K
p=P.copy();w=list(W0);n=N.copy()
x,y,z=P.T
vmod=np.zeros(len(p));shade=np.zeros(len(p))
def bell(t,c,h):return np.exp(-((t-c)/h)**2)
def curve(t,data):
 a=np.asarray(data)
 return CubicSpline(a[:,0],a[:,1:],bc_type='clamped')(np.clip(t,a[0,0],a[-1,0])).T
# distance from elbow, transverse and sagittal scale, then lateral and posterior offset
profile=[(-3.4,1,1,0,0),(-2.92,.995,.986,0.,0.),(-2.51,.992,.997,-.004,.004),
 (-2.11,.932,.947,-.009,.010),(-1.76,.879,.835,-.018,.016),
 (-1.42,.861,.807,-.015,.006),(-1.06,.872,.816,-.006,-.012),
 (-.76,.862,.792,-.002,-.011),(-.45,.85,.751,-.003,.003),
 (-.24,.851,.735,-.005,.012),(-.05,.881,.754,-.006,.019),
 (.122,.898,.756,.001,.011),(.35,.942,.802,.014,-.003),
 (.70,.988,.853,.018,-.014),(.96,.973,.851,.012,-.014),
 (1.32,.937,.841,-.003,-.013),(1.69,.930,.866,-.009,-.003),
 (1.97,.967,.928,-.008,.002),(2.24,.972,.946,-.005,0),(2.39,.983,.977,-.003,0),(3.,1.,1.,0,0)]
for s,k,scap in [(1,36,266),(-1,0,265)]:
 hum=k+42;cl=k+40
 mirror=np.array([s,1,1])
 t,u,v,U,V=local(P*mirror,B)
 support=np.array([sum(a for j,a in row if hum<=j<=k+52 or j==scap) for row in W0])
 side=(x*s>1.25)&(y>12.97)&(y<18.75)
 # Work only on connected arm skin. The near wall of the armpit stays on the ribcage.
 mask=ramp(support,.10,.86)*ramp(t,-3.31,-2.4)*ramp(t,2.52,2.20)*side
 mask*=ramp(np.linalg.norm(P-np.asarray(B[k+52][2]),axis=1),.295,.51)
 sx,sz,dx,dz=curve(t,profile)
 # Separate the triceps sweep from the shorter biceps belly. Retain a small bony tip and a
 # quiet crease instead of making a perfectly circular hinge. Roll the outer forearm forward.
 a=np.arctan2(v,u);ca=np.cos(a);sa=np.sin(a)
 ext=bell(t,.58,.60)*np.maximum(0.,.89*ca-.46*sa)**4
 brach=bell(t,-.94,.58)*np.maximum(0.,-sa)**4
 medial=bell(t,-.025,.177)*np.maximum(0.,-ca)**6
 lateral=bell(t,.09,.21)*np.maximum(0.,ca)**6
 point=bell(t,-.035,.183)*np.maximum(0.,sa)**7
 pit=bell(t,.02,.21)*np.maximum(0.,-sa)**4
 sweep=bell(t,-1.85,.60)*np.maximum(0.,.83*ca+.56*sa)**3
 radius=.017*ext+.009*brach+.016*medial+.009*lateral+.014*point-.006*pit+.014*sweep
 delta=U*((sx-1)*u+dx+radius*ca)[:,None]+V*((sz-1)*v+dz+radius*sa)[:,None]
 p+=mirror*delta*mask[:,None];vmod=np.maximum(vmod,mask)
 # Blend only the mobile shoulder with the old upper-arm support. Diffuse along surface
 # paths, not between the two close surfaces of the axillary fold.
 sel=(s*x>.6)&(s*x<3.1)&(y>15.52)&(y<19.24)&(z>-.99)&(z<1.32)
 idx,ff=np.unique(F[sel[F].all(1)],return_inverse=True);ff=ff.reshape(-1,3)
 assert np.max(np.abs(A22[0][2][idx]-P[idx]))<.25
 bns=[21,cl,hum,scap]
 cur=np.asarray([[dict(w[i]).get(j,0) for j in bns] for i in idx])
 orig=np.asarray([[dict(A22[0][4][i]).get(j,0) for j in bns] for i in idx])
 H=heat(P[idx],ff,.146)
 raw=H(H(orig))
 raw=np.maximum(raw,0)
 raw/=np.maximum(1.e-10,raw.sum(1)[:,None])
 a0=x[idx]*s;b0=y[idx];c0=z[idx]
 zone=ramp(a0,1.10,1.69)*ramp(a0,2.76,2.4)*ramp(b0,16.33,17.32)*ramp(b0,18.77,18.23)*ramp(c0,-.73,-.36)*ramp(c0,1.13,.84)
 zone*=np.where((abs(cur.sum(1)-1)<1.e-7)&(abs(orig.sum(1)-1)<1.e-7),1.,0.)
 alpha=zone*(.30+.21*ramp(c0,.15,.76))*(.13+.87*ramp(a0,1.54,2.02))*(1.-.85*ramp(b0,17.84,18.41)*ramp(-c0,-.45,.115))
 tmp=cur+(raw-cur)*alpha[:,None]
 # The cap almost disappears when the arm is vertical. Put more of its front on the
 # humerus and use the auxiliary arc on the opposite side, where it helps retain volume.
 front=bell(a0,1.966,.365)*bell(b0,17.44,.56)*ramp(c0,.19,-.214)*zone
 amount=front*.29
 tmp*=(1-amount[:,None]);tmp[:,2]+=amount
 rear=bell(a0,2.046,.368)*bell(b0,17.37,.51)*ramp(c0,.42,.744)*zone
 amount=rear*.079
 tmp*=(1-amount[:,None]);tmp[:,3]+=amount
 tmp=cur+(tmp-cur)*.47+H(tmp-cur)*.53
 for ii in np.where(zone>.0001)[0]:
  weights=np.maximum(cur[ii]+(tmp[ii]-cur[ii])*ramp(zone[ii],.0,.36),0)
  weights[weights<.00001]=0
  weights/=weights.sum()
  w[idx[ii]]=[(bns[j],float(weights[j])) for j in np.argsort(-weights) if weights[j]>0]
 shade=np.maximum(shade,ramp(support,.06,.75)*ramp(t,-3.1,-2.15)*ramp(t,2.38,2.00)*side)
# Nonshrinking surface fit, with the original seam rings locked.
sel=(abs(x)>1.17)&(y>12.54)&(y<18.96)&(z>-1.03)&(z<1.41)
idx,ff=np.unique(F[sel[F].all(1)],return_inverse=True);ff=ff.reshape(-1,3)
H=heat(p[idx],ff,.069)
u0=p[idx];v0=H(u0);corr=v0+.86*(v0-H(v0))-u0
p[idx]+=corr*vmod[idx,None]*.82
q=smooth_normals(p,F)
G=heat(p[idx],ff,.061)
v0=G(q[idx]);v1=unit(v0+.53*(v0-G(v0)))
n[idx]=unit(n[idx]+shade[idx,None]*(v1-n[idx]))
assert np.isfinite(p).all() and np.isfinite(n).all()
from support import optimize
optimize(p,F,w,n,B,250)
from guard import guard
from complexion import arm_coordinates
guard(p,F,w,n,B)
n[shade==0]=N[shade==0]
uv=arm_coordinates(P,uv,W0,B)
A[0]=(name,mat,p,F,w,uv,n,K)
dump(([A[0]],B),'temp/v26.dat')
if not DRAFT:
 dump((A,B),'look.dat');dump((A,B),'refined.dat')
 for key in ('arm-basis.json','finalrig.pkl'):shutil.copyfile(root.parent/'v25/work'/key,work/key)
print('sculpt',np.count_nonzero(vmod),'weights',sum(a!=b for a,b in zip(w,W0)),'max vertex shift',np.max(np.linalg.norm(p-P,axis=1)))
