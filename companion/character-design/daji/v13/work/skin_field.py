"""Generate shading data only. All positions, triangles, skinning and expressions stay at V12."""
import pickle,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
root=Path(__file__).resolve().parents[1]
work=root/'work'
Q,B=pickle.load(open(root.parent/'v12/work/look.dat','rb'))
sk,fa,ma=[next(r for r in Q if r[0]==s) for s in ['Torso','Face_','02 Face·Mandible']]
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-10)
def ease(a,b,u):
 t=np.clip((u-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(a,b,t):return a+(b-a)*t[:,None]
def bell(u,c,w):return np.exp(-((u-c)/w)**2)
p=fa[2];q=ma[2]
under=(fa[5][:,1]<.23)&(p[:,1]<20.4)
assert under.sum()==1230 and not np.ptp(under[fa[3]].astype(int),1).any()
# Continuous chin and mandibular patch. Use an empty part of the Face atlas.
def chart(t):
 return np.c_[.5+.52*t[:,0],.708+.184*(t[:,2]+1.07)]
oldUV=fa[5].copy()
fa[5][under]=chart(p[under]);ma[5][:]=chart(q)
for r,mask in [(ma,np.ones(len(q),bool)),(fa,under)]:
 faces=r[3][mask[r[3]].all(1)]
 tri=r[5][faces]
 assert (np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])>0).all()
 assert tri.min()>0 and tri.max()<1
# The split of the main face and the old jaw island is kept in the same place.
d,j=cKDTree(p[~under]).query(p[under])
i0=np.flatnonzero(under)[d<1e-6];i1=np.flatnonzero(~under)[j[d<1e-6]]
assert len(i0)==102
d,j=cKDTree(p).query(q[:29]);assert d.max()<1e-6
assert np.max(abs(fa[5][j[5:24]]-ma[5][5:24]))<1.e-5
seam=np.r_[p[i1],q[:5],q[24:29]]
def dist_contour(t):
 # Distance to the actual seam, including in-between points on the longer edges.
 pts=seam[np.argsort(seam[:,0])]
 interp=np.linspace(0,1,12)[:,None,None]
 return cKDTree((pts[:-1]+interp*(pts[1:]-pts[:-1])).reshape(-1,3)).query(t)[0]
# Local shading normals. Combine smooth chin normals with a single continuous
# field cross-faded into both intersecting surfaces at the top of the throat.
head=np.r_[p,q];neck=sk[2][sk[2][:,1]>18.7]
base=np.r_[fa[6],ma[6]].copy()
def bridge(r,other):
 pos=r[2];H=(pos[:,1]>18.84)&(pos[:,1]<20.58)
 v=pos[H];n=r[6][H];x,y,z=v.T
 if r is not sk:
  # Broaden highlights only on the skin, excluding lips, nose and eyes.
  D,I=cKDTree(head).query(v,k=60,distance_upper_bound=.157)
  W=np.exp(-(D/.070)**2);Ns=unit(np.einsum('ij,ijk->ik',W,base[I.clip(max=len(base)-1)]))
  strength=.79*ease(19.74,19.49,y)+.46*ease(.28,.54,abs(x))*ease(20.27,20.,y)*ease(19.49,19.74,y)
  n=unit(mix(n,Ns,strength))
  # Soft bounce below the chin; avoid a dark edge-on strip during a nod.
  g=ease(19.62,19.33,y)*ease(-.56,-.92,z)
  n=unit(n+np.c_[x*(-.26)*g,.115*g,-.315*g])
 d=cKDTree(other).query(v)[0]
 t=ease(.258,.065,d)*ease(.32,.08,z)
 seamN=unit(np.c_[x*2.55,-.72+.34*(z+.66),np.clip((z-.015)*1.14,-.81,.25)])
 r[6][H]=unit(mix(n,seamN,t))
for r in [fa,ma]:bridge(r,neck)
bridge(sk,head)
fa[6][i0]=fa[6][i1]
ma[6][:29]=fa[6][j]
# Bake material control attributes in object space, so UV splits cannot form a
# gray stripe. Pigment is expressed in display sRGB, then linearized for Cycles.
def controls(t,full):
 x,y,z=t.T;X=abs(x)
 fade=ease(.235,.032,dist_contour(t)) if full else np.ones(len(t))
 if full:fade[under]=1
 # Warm porcelain by the face, muted rose where the jaw and throat meet.
 near=ease(-.62,-1.14,z)
 rgb=mix(np.broadcast_to([249.,205.,202.],(len(t),3)),np.array([255.,222.,218.]),near)
 depth=ease(-1.0,-.59,z)*ease(20.13,19.46,y)
 rgb-=depth[:,None]*np.array([7.,15.,13.])
 edge=bell(z,-1.017,.178)*bell(y,19.35,.21)
 rgb+=edge[:,None]*np.array([0.,2.,3.])
 # V12 painted makeup is retained. Scatter is limited to specific zones.
 apron=bell(y,19.425,.165)*bell(X,0,.24)*ease(-.92,-1.15,z)
 crease=bell(y,19.606,.05)*bell(X,0,.158)*ease(-1.,-1.14,z)
 rose=bell(X,.46,.244)*bell(y,20.115,.192)*ease(-.49,-.90,z)
 bridgeLight=bell(X,0,.238)*bell(y,20.098,.32)*ease(-1.04,-1.29,z)
 upper=bell(y,20.83,.365)*bell(X,.25,.65)
 # Soft light on outer cheeks. Do not bleach eyeliner, mouth seam or nostrils.
 weight=np.clip(.22*apron+.435*crease+.15*rose+.052*upper,0,1)
 target=np.broadcast_to(np.array([255.,223.,219.]),rgb.shape).copy()
 target+=rose[:,None]*np.array([0.,-50.,-36.])
 flush=bell(X,.466,.302)*bell(y,20.11,.215)*ease(-.53,-.95,z)
 lipWarm=bell(y,19.69,.102)*bell(X,.0,.198)*ease(-1.03,-1.22,z)
 lift=np.c_[.048+.10*flush+.027*bridgeLight+.032*lipWarm,.014-.063*flush-.055*lipWarm,.023-.019*flush+.029*bridgeLight-.015*lipWarm]
 # Linear skin detail map for the native host. R thin-skin rim, G microfacet
 # roughness, B restrained moving highlights on nose, lips and cheekbone.
 cheek=bell(X,.419,.275)*bell(y,20.153,.118)
 lip=bell(y,19.716,.080)*bell(X,.0,.197)*ease(-1.03,-1.22,z)
 shine=bridgeLight*.86+lip*.97+cheek*.24+apron*.11
 detail=np.c_[.43+.21*rose+.12*apron,.911-.243*shine,.055+.57*shine]
 detail=mix(detail,np.array([.43,.911,.055]),fade)
 linear=lambda c:((np.clip(c,0,255)/255+.055)/1.055)**2.4
 return {'tint':linear(rgb),'wash':linear(target),'weights':np.c_[fade,weight,np.zeros_like(fade)],'gain':lift+1,'detail':detail}
A=controls(p,True);D=controls(q,False)
atlas={'verts':head,'faces':np.r_[fa[3],ma[3]+len(p)],'uv':np.r_[fa[5],ma[5]],'source':np.r_[oldUV,ma[5]]}
for k in A:atlas[k]=np.r_[A[k],D[k]]
np.savez(work/'temp/surface.npz',**atlas)
pickle.dump((Q,B),open(work/'look.dat','wb'),protocol=4)
C,R=pickle.load(open(root.parent/'v12/work/look.dat','rb'))
for r,s in zip(Q,C):
 assert r[0:2]==s[0:2]
 for k in (2,3,4,7):
  assert pickle.dumps(r[k],4)==pickle.dumps(s[k],4),r[0]
assert pickle.dumps(B,4)==pickle.dumps(R,4)
report={'unchanged':['vertices','triangles','weights','morphs','bones'],'totalVertices':sum(len(r[2]) for r in Q),'shadingNormalsChanged':sum(int(np.any(r[6]!=s[6],axis=1).sum()) for r,s in zip(Q,C)),'chinUVs':int(under.sum()+len(q)),'chinSeam':len(i0),'mandibleSeam':len(j),'maxNormalDifferenceAtSplit':float(np.max(abs(fa[6][i0]-fa[6][i1]))),'maxNormalDifferenceAtMandible':float(np.max(abs(ma[6][:29]-fa[6][j])))}
print(report)
(root/'review/geometry.json').write_text(json.dumps(report,indent=2),'utf8')
