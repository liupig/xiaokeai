"""V23: soften the acromion and skin the shoulder girdle through the real clavicle bones."""
from measure import *
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix,diags
from scipy.spatial import cKDTree
import shutil
parts,B=source('v22')
name,m,p0,f,W0,uv,n0,K=parts[0]
base=root.parent/'v22/work'
dump(([parts[0]],B),'temp/v22.dat')
p=p0.copy();n=n0.copy();W=list(W0)
def smooth(u):
 u=np.clip(u,0.,1.);return u*u*(3-2*u)
def ramp(x,a,b):return smooth((x-a)/(b-a))
def unit(x):return x/np.maximum(1.e-12,np.linalg.norm(x,axis=1,keepdims=True))
def normals(p,f):
 q=np.zeros_like(p);a,b,c=p[f[:,0]],p[f[:,1]],p[f[:,2]]
 F=np.cross(b-a,c-a)
 for j in range(3):np.add.at(q,f[:,j],F)
 return unit(q)
def edges(f):
 return np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
E=edges(f)
import copy
model=pickle.load(open(base/'finalrig.pkl','rb'))
B=list(B)
for s,src in ((-1,42),(1,78)):
 aux=copy.deepcopy(model.bones[44])
 aux.parent=src-1
 aux.name=aux.name_e='DajiScapula.'+('R' if s<0 else 'L')
 aux.location=[s*1.237,18.705,.245]
 aux.additionalTransform=(src,.405)
 aux.transform_order=1
 model.bones.append(aux)
 B.append((aux.name,aux.parent,aux.location))
allWeights=np.zeros((len(p),len(B)))
for i,row in enumerate(W0):
 for k,v in row:allWeights[i,k]=v
report={}
for s,cl,arm in [(-1,40,42),(1,76,78)]:
 X,Y,Z=p0.T;X=X*s
 ids=np.where((X>.38)&(X<3.0)&(Y>15.98)&(Y<19.27)&(Z>-.97)&(Z<1.22))[0]
 x,y,z=X[ids],Y[ids],Z[ids]
 J=np.full(len(p),-1);J[ids]=np.arange(len(ids))
 e=J[E];e=e[(e>=0).all(1)]
 l=np.linalg.norm(p0[ids[e[:,0]]]-p0[ids[e[:,1]]],axis=1)
 i,j=np.vstack([e,e[:,::-1]]).T
 G=coo_matrix((1/np.maximum(.008,np.r_[l,l])**1.18,(i,j)),shape=(len(ids),len(ids))).tocsr()
 M=diags(1/np.maximum(G.sum(1).A1,1.e-8))@G
 # The vertical reshape fades before the straps, neck, bust, or the free arm below the cap.
 nodes=[.5,.68,.83,1.,1.16,1.31,1.42,1.50,1.60,1.76,1.92,2.04,2.12,2.205,2.26,2.34,2.42,2.54,2.7]
 old=[19.025,18.887,18.786,18.688,18.613,18.566,18.57,18.587,18.568,18.537,18.490,18.437,18.378,18.27,18.175,17.98,17.72,17.27,16.65]
 new=[19.025,18.887,18.808,18.738,18.68,18.634,18.597,18.572,18.534,18.463,18.387,18.313,18.235,18.128,18.03,17.854,17.642,17.27,16.65]
 delta=CubicSpline(nodes,np.subtract(new,old),bc_type='clamped')(np.clip(x,nodes[0],nodes[-1]))
 rim=ramp(y,17.16,18.32)*ramp(x,.65,.95)*ramp(x,2.58,2.33)*ramp(z,-.58,-.125)*ramp(z,1.035,.52)
 q=p0[ids].copy();q[:,1]+=delta*rim
 # Surface fairing is restricted to the shoulder cap. No fingers, wrist, garment or neck changes.
 relax=ramp(y,17.05,18.29)*ramp(x,.63,1.15)*ramp(x,2.67,2.34)*ramp(z,-.62,-.27)*ramp(z,1.11,.75)
 for j in range(14):
  q+=.49*relax[:,None]*(M@q-q)
  q-=.22*relax[:,None]*(M@q-q)
 p[ids]=q
 # Blend from spine to clavicle before letting upper-arm rotation act on the deltoid.
 w=allWeights[ids];orig=w[:,arm]
 cap=ramp(y,17.05,18.47)*ramp(z,-.70,-.20)*ramp(z,1.12,.72)
 a=ramp(x,1.45,2.53)
 upper=orig+(a-orig)*cap
 collar=ramp(x,.475,1.365)*ramp(x,2.61,1.39)*ramp(y,17.27,18.48)*ramp(z,-.63,-.18)*ramp(z,1.06,.69)
 clav=.59*collar*(1.-upper)
 zone=ramp(x,.53,.85)*ramp(x,2.88,2.53)*ramp(y,16.02,16.48)*ramp(y,19.18,18.75)*ramp(z,-.87,-.53)*ramp(z,1.165,.92)
 available=w[:,21]+w[:,arm]
 zone*=ramp(available,.01,.58)
 a0=np.column_stack([np.minimum(upper,available),np.minimum(clav,np.maximum(0,available-upper))])
 # Use surface adjacency across the axillary fold so opposite sides of the arm never share weights by proximity.
 u=a0.copy()
 hollow=ramp(y,16.21,16.92)*ramp(y,18.2,17.55)*ramp(x,.92,1.43)*ramp(x,2.38,1.88)
 for j in range(165):
  u+=.63*zone[:,None]*(M@u-u)
  u+=(a0-u)*(.022+.037*cap-.0215*hollow)[:,None]
 local=np.column_stack([orig,np.zeros(len(orig))])
 u=local+(u-local)*zone[:,None]
 u=np.clip(u,0.,1.);u*=np.minimum(1.,available/np.maximum(1e-10,u.sum(1)))[:,None]
 # Limit excessive weight gradients over short edges inside the fold.
 i,j=e.T
 mask=(hollow[i]+hollow[j])>.08
 i,j=i[mask],j[mask]
 bounds=(l[mask]*(2.8-1.89*np.minimum(hollow[i],hollow[j])))[:,None]
 for step in range(105):
  delta=u[j]-u[i]
  flow=.195*delta*np.maximum(0.,1.-bounds/np.maximum(abs(delta),1.e-8))
  change=np.zeros_like(u)
  np.add.at(change,i,flow)
  np.add.at(change,j,-flow)
  u+=change*zone[:,None]
 u=np.clip(u,0.,1.);u*=np.minimum(1.,available/np.maximum(1e-10,u.sum(1)))[:,None]
 used=np.where(np.abs(u-local).max(1)>1.e-6)[0]
 # Share the cap across the clavicle, deltoid and a partial upper-arm rotation.
 guide=ramp(x,1.04,2.18)*ramp(x,2.80,2.04)*ramp(y,16.84,18.12)*ramp(z,-.66,-.21)*ramp(z,1.09,.65)
 guide*=.64*zone
 for k in used:
  b=w[k].copy()
  b[arm],b[cl]=u[k]
  b[21]=max(0.,available[k]-u[k].sum())
  h0=265 if s==-1 else 266
  b[h0]=guide[k]*(b[arm]+b[cl])
  for bone in [arm,cl]:b[bone]*=1.-guide[k]
  h=np.argsort(-b)[:4];h=h[b[h]>.000001]
  W[ids[k]]=[(int(i),float(b[i]/b[h].sum())) for i in h]
 report[str(s)]={'verticesReshaped':int((np.linalg.norm(q-p0[ids],axis=1)>1.e-8).sum()),'weightsChanged':len(used),'maxClavicle':round(float(u[:,1].max()),4)}
# Recompute normals across the affected neighborhood only.
changed=np.linalg.norm(p-p0,axis=1)>1.e-9
neighbors=np.unique(f[changed[f].any(1)])
n[neighbors]=normals(p,f)[neighbors]
assert np.all(np.linalg.norm(n[neighbors],axis=1)>.999)
parts[0]=name,m,p,f,W,uv,n,K
dump(([parts[0]],B),'temp/v23.dat')
if '--draft' not in sys.argv:
 dump((parts,B),'look.dat');dump((parts,B),'refined.dat')
 dump(model,'finalrig.pkl')
 shutil.copyfile(base/'arm-basis.json',work/'arm-basis.json')
(rev/'fit.json').write_text(json.dumps(report,indent=2),'utf8')
print(report)
