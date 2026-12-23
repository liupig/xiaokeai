"""Project the unretouched PMX basis triangles, no hair and no painted edges."""
from measure import *
from outline import reference,bottom
import json
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
def traces(P,final=False):
 T=profiles(P)
 # A horizontal sweep to the front of the chin, then a vertical sweep along
 # the inferior contour. The change of axis avoids losing the throat recess.
 y=np.arange(296.,688.01,.25)
 nose=np.c_[profile(T,y),y]
 floor=T[:,:,[1,0,2]].copy();floor[:,:,0]*=-1
 x=np.arange(nose[-1,0]+.25,509,.25)
 inf=np.c_[x,-profile(floor,x)]
 return np.vstack((nose,inf))
def reference_trace():
 y=np.arange(296.,694.99,.25)
 x=np.arange(reference(y[-1])+.25,499,.25)
 return np.vstack((np.c_[reference(y),y],np.c_[x,bottom(x)]))
def read():
 R=reference_trace()
 A=traces(prior('refined.dat')[0]);B=traces(load('refined.dat')[0])
 # Actual face coordinates in the full PMX and untextured head must agree.
 if 'pmx' in sys.argv:
  from collections import defaultdict
  path=Path((work/'asset.txt').read_text('utf8'))
  m=pmx.load(str(path));Q,C=load('look.dat')
  by=defaultdict(list)
  for r in Q:by[r[1]].append(r)
  off=0;rows=[]
  for mat in sorted(by,key=lambda z:z=='Chiffon'):
   for r in by[mat]:
    if r[0] in ['Face_','02 Face·Mandible','Torso','Face_Mouthline','Face_Mouthin','Face_Mouthtooth','Face_Mouthtongue']:
     rows.append((r[0],mat,np.array([v.co for v in m.vertices[off:off+len(r[2])]]),r[3]))
    off+=len(r[2])
  O=traces(rows)
  assert cKDTree(O).query(B)[0].max()<.3
  B=O
 out={'source':'Reimported PMX' if 'pmx' in sys.argv else 'Clay','projection':'918 x 783, orthographic, side view, no hair, ornaments or lashes; the traced illustration is translated straight up 8 px as a whole. No scale or per-part alignment.','samples':{}}
 for tag,a in [('V15',A),('V16',B)]:
  d=cKDTree(a).query(R)[0]
  cuts=[0,*[int(np.argmin(abs(R[:1550,1]-y))) for y in (449,536,587)],int(np.argmin(abs(R[1580:,0]-340)))+1580,len(R)]
  out['samples'][tag]={}
  for name,i,j in zip(['nose','upperLip','lowerLip','chin','jawAndNeck','all'],cuts[:-1]+[0],cuts[1:]+[len(R)]):
   out['samples'][tag][name]={'meanDistancePx':round(float(d[i:j].mean()),3),'p95DistancePx':round(float(np.percentile(d[i:j],95)),3),'maxDistancePx':round(float(max(d[i:j])),3)}
 (rev/'contour.json').write_text(json.dumps(out,indent=2),'utf8')
 print(out['samples'])
 for k,t in [('art',R),('v15',A),('v16',B)]:np.savetxt(work/'temp'/('line-'+k+'.csv'),t,delimiter=',',fmt='%.4f')
if __name__=='__main__':read()
