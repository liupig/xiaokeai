"""Daji V24. Fair exposed skin in mesh space and smooth the shoulder's deformation fields."""
from measure import *
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
from collections import defaultdict
import shutil
parts,B=source('v23')
name,m,P,F,W0,UV,N,K=parts[0]
base=root.parent/'v23/work'
p=P.copy();f=F.copy();w=list(W0);n=N.copy();uv=UV.copy()
def ramp(x,a,b):
 u=np.clip((x-a)/(b-a),0.,1.)
 return u*u*(3.-2.*u)
def unit(x):return x/np.maximum(1.e-12,np.linalg.norm(x,axis=1,keepdims=True))
def edges(f):
 return np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
def smooth_normals(p,f):
 q=np.zeros_like(p);a,b,c=p[f[:,0]],p[f[:,1]],p[f[:,2]]
 face=unit(np.cross(b-a,c-a))
 for j in range(3):
  x,y,z=p[f[:,j]],p[f[:,(j+1)%3]],p[f[:,(j+2)%3]]
  angle=np.arccos(np.clip((unit(y-x)*unit(z-x)).sum(1),-1,1))
  np.add.at(q,f[:,j],face*angle[:,None])
 return unit(q)
def heat(p,f,radius):
 # Lumped-mass finite element diffusion. No Euclidean neighbors across an air gap.
 u,v,c=p[f[:,0]],p[f[:,1]],p[f[:,2]]
 twice=np.maximum(1e-9,np.linalg.norm(np.cross(v-u,c-u),axis=1))
 mass=np.maximum(np.bincount(f.ravel(),weights=np.repeat(twice/6.,3),minlength=len(p)),.000015)
 a,b,d=np.vstack([f[:,[0,1,2]],f[:,[1,2,0]],f[:,[2,0,1]]]).T
 coeff=((p[a]-p[d])*(p[b]-p[d])).sum(1)/np.tile(twice,3)*.5
 G=coo_matrix((np.r_[coeff,coeff],(np.r_[a,b],np.r_[b,a])),shape=(len(p),len(p))).tocsr()
 G.data=np.clip(G.data,0,4.5)
 D=diags(mass)
 H=splu((D+(radius**2)*(diags(G.sum(1).A1)-G)).tocsc())
 def solve(v):return H.solve(D@v)
 return solve
def reduce_w(row):
 h=np.argsort(-row)[:4];h=h[row[h]>1.e-6]
 return [(int(i),float(row[i]/row[h].sum())) for i in h]
def patch(mask):
 tri=mask[f].all(1)
 return np.unique(f[tri],return_inverse=True)
def filtered(A,v,retain):
 one=A(v);return one+retain*(one-A(one))
x,y,z=P.T;a=abs(x)
# The old transition ring between the dense hip and the long leg triangles contained
# collapsed slivers. Redistribute the ring tangentially before fairing the leg normals.
E=edges(F);i,j=np.vstack([E,E[:,::-1]]).T
G=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(P),len(P))).tocsr()
G=diags(1./np.maximum(G.sum(1).A1,1.))@G
seam=ramp(y,10.75,10.84)*ramp(y,11.16,10.9)*ramp(a,2.66,2.38)*ramp(a,.045,.22)
for _ in range(17):
 delta=G@p-p
 p+=seam[:,None]*.36*(delta-.94*N*(delta*N).sum(1)[:,None])
# Rebuild the long, sparse leg panels with cubic surface midpoints. Keep joint landmarks fixed.
pick=(y>1.72)&(y<10.68)
e=E[pick[E].all(1)];i,j=e.T
idx={tuple(map(int,k)):r+len(p) for r,k in enumerate(e)}
def mid(a,b):return idx.get((min(a,b),max(a,b)))
d=p[j]-p[i]
correction=((N[j]*d).sum(1)[:,None]*N[j]-(N[i]*d).sum(1)[:,None]*N[i])/8.
correction*=np.minimum(1.,.012/np.maximum(1.e-9,np.linalg.norm(correction,axis=1)))[:,None]
p=np.vstack([p,(p[i]+p[j])*.5+correction])
n=np.vstack([n,unit(N[i]+N[j])]);uv=np.vstack([uv,(uv[i]+uv[j])*.5])
for u,v in e:
 row=np.zeros(len(B))
 for bone,val in W0[u]+W0[v]:row[bone]+=.5*val
 w.append(reduce_w(row))
cut=pick[f].sum(1)>=2
new=[]
for u,v,t in f[cut]:
 i0,i1,i2=mid(u,v),mid(v,t),mid(t,u)
 if i0!=None and i1!=None and i2!=None:new.extend([(u,i0,i2),(i0,v,i1),(i2,i1,t),(i0,i1,i2)])
 elif i0!=None:new.extend([(u,i0,t),(i0,v,t)])
 elif i1!=None:new.extend([(v,i1,u),(i1,t,u)])
 else:new.extend([(t,i2,v),(i2,u,v)])
f=np.vstack([f[~cut],new])
x,y,z=p.copy().T;a=abs(x)
arm=ramp(a,.56,1.45)*ramp(y,15.68,16.97)*ramp(y,19.05,18.52)*ramp(z,-1.01,-.32)*ramp(z,1.25,.73)
fold=ramp(a,1.07,1.52)*ramp(a,2.27,1.84)*ramp(y,16.33,17.12)*ramp(y,17.97,17.48)*ramp(z,-.64,-.30)*ramp(z,1.1,.55)
sleeve=ramp(y,13.38,14.19)*ramp(y,18.23,17.43)*ramp(a,1.85,2.44)
body=ramp(y,11.48,12.38)*ramp(y,18.94,18.35)*ramp(a,2.53,1.9)
waist=body*(1.-.88*ramp(y,12.92,13.30)*ramp(y,13.89,13.51)*ramp(a,.42,.13)*ramp(z,-.21,-.60))
legs=ramp(y,1.84,2.54)*ramp(y,11.24,10.72)*ramp(a,2.59,2.28)
blend=np.maximum.reduce([arm,sleeve*.75,waist*.61,legs*.74])
U,t=patch(((y>1.45)&(y<10.99))|((y>=10.99)&(y<19.33)&((a<2.68)|(y>13.07))))
t=t.reshape(-1,3)
q=p[U];A=heat(q,t,.103)
target=filtered(A,q,.86)
# A second, broader pass follows the rounded deltoid while leaving the front of the top alone.
broad=heat(q,t,.184)
deeper=filtered(broad,q,.79)
target+=(deeper-target)*arm[U,None]*.76
delta=(target-q)*blend[U,None]*(1.-.87*fold[U,None])
limit=(.009+.044*arm+.008*sleeve+.004*legs)[U]
delta*=np.minimum(1.,limit/np.maximum(1.e-10,np.linalg.norm(delta,axis=1)))[:,None]
p[U]+=delta
# Filter all four influences jointly, including the scapular guide. Every pose uses these
# same gradients. Preserve the original weight sum on neck, spine and forearm bones.
for s,cl,hum,scap in [(-1,40,42,265),(1,76,78,266)]:
 ids,ix=patch((x*s>.24)&(y>15.43)&(y<19.35)&(z>-1.48)&(z<1.48))
 ix=ix.reshape(-1,3);bones=[21,cl,hum,scap]
 old=np.array([[dict(w[i]).get(b,0.) for b in bones] for i in ids])
 total=old.sum(1)
 H=heat(p[ids],ix,.129)
 dest=filtered(H,H(old),.32)
 dest=np.maximum(0.,dest)
 dest*=total[:,None]/np.maximum(1e-8,dest.sum(1))[:,None]
 mask=arm[ids]*(1.-.86*fold[ids])*ramp(total,.999,1.)*ramp(a[ids],3.,2.5)
 vals=old+(dest-old)*mask[:,None]
 for k in np.where(mask>1.e-6)[0]:
  j=ids[k]
  if total[k]<.999999:continue
  row=np.zeros(len(B));row[bones]=vals[k]
  w[j]=reduce_w(row)
# Soften the lighting field over the body without flattening the silhouette or the navel.
raw=smooth_normals(p,f)
normal_mask=np.maximum.reduce([arm,sleeve,waist,legs, np.r_[seam,np.zeros(len(e))]])
S=heat(p[U],t,.111)
shading=unit(filtered(S,S(raw[U]),.50))
nv=unit(raw[U]*.018+shading*.982)
n[U]=unit(n[U]+normal_mask[U,None]*(1.-.945*fold[U,None])*(nv-n[U]))
n[normal_mask==0]=np.vstack([N,unit(N[e[:,0]]+N[e[:,1]])])[normal_mask==0]
parts[0]=name,m,p,f,w,uv,n,K
assert np.isfinite(p).all() and np.isfinite(n).all() and (np.linalg.norm(n,axis=1)>.99).all()
assert all(len(row) in (1,2,3,4) for row in w)
dump(([parts[0]],B),'temp/v24.dat')
if '--draft' not in sys.argv:
 dump((parts,B),'look.dat');dump((parts,B),'refined.dat')
 for key in ('finalrig.pkl','arm-basis.json'):shutil.copyfile(base/key,work/key)
report=dict(baseVertices=len(P),refinedVertices=len(p),newLegVertices=len(e),editedNormals=int((normal_mask>0).sum()),maxShoulderShift=float(np.linalg.norm(p[:len(P)]-P,axis=1)[P[:,1]>16].max()))
(rev/'fit.json').write_text(json.dumps(report,indent=2),'utf8')
print(report)
