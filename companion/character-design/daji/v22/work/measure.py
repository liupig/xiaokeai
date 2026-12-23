from common import *
import json
from scipy.spatial.transform import Rotation as Rot
from collections import Counter
def source(tag):
 return pickle.load(open(root.parent/tag/'work/look.dat','rb'))
def info(tag):
 return json.loads((work/'temp'/(tag+'-clips.json')).read_text('utf8'))
def skin(P,W,B,frames):
 # Matrix palette in right-handed Three.js coordinates. Convert the final output to PMX.
 Y=np.array([1.,1.,-1.])
 q=np.array([b[2] for b in B])*Y
 L=len(B);r=np.tile(np.eye(3),(len(frames),L,1,1));d=np.zeros((len(frames),L,3))
 for j,frame in enumerate(frames):
  if not frame:continue
  ii=np.array(list(map(int,frame)));x=np.array(list(frame.values()))
  r[j,ii]=Rot.from_quat(x[:,:4]).as_matrix();d[j,ii]=x[:,4:7]
 done=set()
 def bone(i):
  if i in done:return
  pa=B[i][1]
  if pa<0:d[:,i]+=q[i]
  else:
   bone(pa)
   d[:,i]=d[:,pa]+np.einsum('nij,nj->ni',r[:,pa],d[:,i]+q[i]-q[pa])
   r[:,i]=r[:,pa]@r[:,i]
  done.add(i)
 for i in range(L):bone(i)
 def sample(ids):
  out=np.zeros((len(frames),len(ids),3))
  bybone={}
  for jj,j in enumerate(ids):
   for b,w in W[j]:
    if w>1e-6:bybone.setdefault(b,[]).append((jj,w))
  for b,entries in bybone.items():
   l,w=zip(*entries);loc=np.array(l)
   out[:,loc]+=(np.einsum('nij,kj->nki',r[:,b],P[ids[loc]]*Y-q[b])+d[:,b,None])*np.array(w)[None,:,None]
  return out*Y
 return sample,d*Y,r
def data(tag):
 parts,B=source(tag);name,_,p,f,W,uv,n,K=parts[0]
 cl=info(tag);names=[];frames=[]
 for name,v in cl['clips'].items():
  names.extend((name,i) for i in range(len(v['frames'])));frames.extend(v['frames'])
 return p,f,W,B,names,frames
def mark(p,B):
 x,y,z=p.T;a=abs(x)
 d=lambda b:np.linalg.norm(np.stack([a,y,z],-1)-B[b][2],axis=1)
 return {'forearm':(a>2.40)&(y>=13.33)&(y<14.96),'elbow':d(83)<.91,'wrist':d(88)<.49,'fingers':(y<12.57)&(a>2.86)&(d(88)>.49),'ankle':d(119)<.69,'toes':(y<.55)&(z<-.93),'knee':d(118)<.85,'armpit':(y>16)&(d(78)<1.64)}
def stats(tag):
 p,f,W,B,names,frames=data(tag)
 E=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
 bind=np.linalg.norm(p[E[:,0]]-p[E[:,1]],axis=1)
 keep=bind>.008;E=E[keep];bind=bind[keep]
 sample,d,r=skin(p,W,B,frames)
 idx={}
 for i,(name,frame) in enumerate(names):idx.setdefault(name,[]).append(i)
 report={}
 for name,mask in mark(p,B).items():
  sel=mask[E].all(1);edge=E[sel];lengths=bind[sel]
  ids,e=np.unique(edge,return_inverse=True);e=e.reshape(-1,2)
  T=sample(ids)
  ratio=np.linalg.norm(T[:,e[:,0]]-T[:,e[:,1]],axis=2)/lengths
  msg={}
  for key,ii in idx.items():
   a=ratio[ii]
   maxi=np.unravel_index(a.argmax(),a.shape);mini=np.unravel_index(a.argmin(),a.shape)
   msg[key]=[round(a.min(),3),round(a.max(),3),round(np.percentile(a,1),3),round(np.percentile(a,99),3),int(maxi[0]),int(mini[0])]
  report[name]=msg;ii,j=np.unravel_index(ratio.argmax(),ratio.shape)
  print(name,len(edge),names[ii],np.round(ratio[ii,j],2),edge[j],p[edge[j]].round(3).tolist(),[[(b,round(w,3)) for b,w in W[l]]for l in edge[j]])
  print(' '.join(k+':'+str(v) for k,v in msg.items()))
 (rev/(tag+'-motion.json')).write_text(json.dumps(report,indent=1),'utf8')
 for i in [42,47,48,52,55,59,60,61,78,83,84,88,112,113,114]:
  x=np.array([v.get(str(i),[0,0,0,1])[:4] for v in frames]);rot=Rot.from_quat(x).as_rotvec(degrees=True);an=np.linalg.norm(rot,axis=-1)
  print(i,B[i][0],*[k+':'+str(np.round(np.max(an[ids]))) for k,ids in idx.items()])
if __name__=='__main__':stats(sys.argv[1])
