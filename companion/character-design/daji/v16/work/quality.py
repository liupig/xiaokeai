"""Check the delivered sculpt at the original face and mandibular seams."""
from sections import *
from scipy.spatial import cKDTree
import json
P,B=prior();Q,C=load('look.dat');G,D=load('refined.dat')
new={r[0]:r for r in Q}
assert len(P)==len(Q)
assert pickle.dumps(B,4)==pickle.dumps(C,4)
names={g[0] for g in G}
A=[r for r in Q if r[0] in names]
assert len(A)==len(G) and all(a[0]==g[0] and np.array_equal(a[2],g[2]) for a,g in zip(A,G))
changed=0;inversions=0;skin=0;maxmove=0
for r,t in zip(P,Q):
 assert r[:2]==t[:2]
 for j in [3,4,5]:assert pickle.dumps(r[j],4)==pickle.dumps(t[j],4),(r[0],j)
 assert r[7].keys()<=t[7].keys()
 assert all(np.isin(a[0],t[7][k][0]).all() for k,a in r[7].items())
 assert all(len(ix)==len(np.unique(ix)) and np.isfinite(d).all() for ix,d in t[7].values())
 move=np.linalg.norm((r[2]-t[2]),axis=1)
 if move.max()<1.e-8:continue
 changed+=int((move>1.e-8).sum())
 if r[0] in ['Face_','02 Face·Mandible']:skin+=int((move>1.e-8).sum())
 maxmove=max(maxmove,float(move.max()))
 def area(r):
  a,b,c=r[2][r[3]].transpose(1,0,2)
  return np.cross(b-a,c-a)
 a=area(r);b=area(t)
 inversions+=int(((np.einsum('ij,ij->i',a,b)<=0)&(np.linalg.norm(a,axis=1)>1.e-14)).sum())
assert not inversions
# Pair the UV islands by the established vertex indices, before displacement.
R,_=pickle.load(open(root.parent/'v12/work/look.dat','rb'))
src=next(r for r in R if r[0]=='Face_')
under=(src[5][:,1]<.23)&(src[2][:,1]<20.4)
d,j=cKDTree(src[2][~under]).query(src[2][under])
i0=np.flatnonzero(under)[d<1.e-6];i1=np.flatnonzero(~under)[j[d<1.e-6]]
assert len(i0)==102
F=new['Face_'];M=new['02 Face·Mandible']
d,j=cKDTree(F[2]).query(M[2][:29])
def monitor(a,b,u,v):
 return {'pairs':len(u),'maxGap':float(np.linalg.norm(a[2][u]-b[2][v],axis=1).max()),'maxNormalDelta':float(np.linalg.norm(a[6][u]-b[6][v],axis=1).max())}
seams={'chin':monitor(F,F,i0,i1),'mandible':monitor(F,M,j,np.arange(29))}
for stats in seams.values():assert stats['maxGap']<1.e-6 and stats['maxNormalDelta']<1.e-5,stats
def shape(P):
 T=front(P);lines=[]
 for y,w in [(410,90.4),(420,88.6),(430,83.65),(443.3,75.5),(453.3,66.2),(463.3,55),(473.3,42),(483.3,27.3),(488.3,19.75),(493.3,11.6)]:
  a=section(T,y+.003)
  lines.append({'y':y,'halfWidthReference':w,'halfWidthModel':round(float(np.ptp(a[:,0])/2),2),'maxDepth':round(float(a[:,2].max()),2)})
 return lines
report=dict(source='V15',preserved=['triangle indices','UV coordinates','skin weights','bones','original morph vertex sets included'],grayAndFinalMatch=True,changedVertices=changed,changedFacialSkinVertices=skin,largestMoveInModelUnits=maxmove,neutralTriangleReversals=inversions,seams=seams,scale='Manually sampled frontal silhouette in design units, 3 pixels per unit at 918 x 783. No face identity score.',V15=shape(P),V16=shape(Q))
(rev/'geometry.json').write_text(json.dumps(report,indent=2),'utf8')
print(skin,'skin vertices',seams)
for k in ('V15','V16'):
 print(k,[r['halfWidthModel'] for r in report[k]])
