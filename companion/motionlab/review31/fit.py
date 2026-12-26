"""Measurements in millimetres on the PMX stage, using all four skin weights."""
import numpy as np,json
from pathlib import Path
from scipy.spatial.transform import Rotation as R
from scipy.optimize import least_squares
base=Path(__file__).resolve().parent.parent/'out/v31'
def read(n):return json.loads((base/(n+'.json')).read_bytes())
rig=read('rig')
def arr(a):return np.array(a)
norm=lambda x:np.linalg.norm(x,axis=-1)
unit=lambda x:x/np.maximum(1e-9,norm(x))[...,None]
def mat(a):
 m=arr(a[-16:]).reshape(4,4).T.copy()
 m[:3,3]*=1000
 return m
def rot(a):
 m=mat(a)[:3,:3]
 return R.from_matrix(m/np.linalg.norm(m,axis=0))
def pos(a):return mat(a)[:3,3]
rest={k:pos(v) for k,v in rig['rest'].items()}
parents=rig['parents']
def origin(k):
 if k not in rig['rest']:return np.zeros(3)
 return origin(parents[k])+arr(rig['rest'][k][:3])*80
rest={k:origin(k) for k in rig['rest']}
def frames(id,tag='before'):return read(tag+str(id))
def relative(id,f,data):
 s='右' if id==91 else '左'
 a=data[f];p=a['pose'];c=pos(a['cup']);r=rot(a['cup'])
 def point(n):return r.inv().apply(pos(p[s+n])-c)
 print(id,f,'cup',np.round(c,1),'wrist',np.round(point('手首'),1),'elbow',np.round(point('ひじ'),1))
 print('wrist rot cup',np.round((r.inv()*rot(p[s+'手首'])).as_rotvec(),2),'wrist local',np.round(R.from_quat(p[s+'手首'][3:7]).as_rotvec(),2))
 for d in '親人中薬小':
  print(d,*(np.round(point(d+'指'+j)).astype(int).tolist() for j in ('０１２先' if d=='親' else '１２３先')))
def mouth():
 m=arr([x[1:4] for x in rig['mesh'] if x[0]=='Face_Mouthline'])*80-rest['頭']
 return np.median(m,axis=0)
def lips(p):return pos(p['頭'])+rot(p['頭']).apply(mouth())
def basis(u,v):
 x=unit(arr(u));z=unit(np.cross(x,v));return R.from_matrix(arr([x,np.cross(z,x),z]).T)
def align(u,v):
 x,y=unit(arr(u)),unit(arr(v));return R.from_rotvec(unit(np.cross(x,y))*np.arccos(np.clip(x@y,-1,1)))
def hand(s):
 return [s+'手首']+[s+d+'指'+j for d in '親人中薬小' for j in ('０１２' if d=='親' else '１２３')]
class Skin:
 def __init__(self,s):
  self.b=hand(s);self.side=s
  data=[x for x in rig['mesh'] if x[4][0] in self.b]
  self.orig=arr([rest[k] for k in self.b])
  self.parent=[0]+[self.b.index(parents[k]) for k in self.b[1:]]
  self.offset=self.orig-self.orig[self.parent]
  self.d=arr([x[1:4] for x in data])*80
  self.labels=arr([self.b.index(x[4][0]) for x in data])
  self.idx=arr([[self.b.index(k) if k in self.b else 0 for k in x[4]] for x in data])
  self.w=arr([x[5] for x in data]);self.w/=np.maximum(self.w.sum(axis=1,keepdims=True),.001)
  # Group weighted vertices by bone. Dense array keeps the numerical Jacobian cheap.
  self.X=np.zeros((len(data),16,4))
  for i in range(4):
   ix=self.idx[:,i]
   self.X[np.arange(len(data)),ix]+=np.c_[self.d-self.orig[ix],np.ones(len(data))]*self.w[:,i:i+1]
  self.X=self.X.reshape(len(data),-1)
 def calc(self,t,w,q):
  M=np.zeros((16,3,4));M[0,:,:3]=w.as_matrix();M[0,:,3]=t
  for j in range(1,16):
   p=M[self.parent[j]]
   M[j,:,:3]=p[:,:3]@q[j-1]
   M[j,:,3]=p[:,:3]@self.offset[j]+p[:,3]
  return self.X@M.transpose(0,2,1).reshape(-1,3),M
 def measured(self,a):
  c=pos(a['cup']);r=rot(a['cup']).inv()
  return self.calc(r.apply(pos(a['pose'][self.b[0]])-c),r*rot(a['pose'][self.b[0]]),R.from_quat([a['pose'][k][3:7] for k in self.b[1:]]).as_matrix())
 def gaps(self,d):
  return arr([d[self.labels==i].min() for i in range(16)])
def gap(v):
 x,y,z=v.T
 return np.hypot(x,z)-np.interp(y,[-60,-58,-54,-48,-29,-4,24,51,60,63,65],[31,34,36,37,39,41,43,46,46,46.5,46.7])
def grip(x):
 # palm, thumb opposition, then MCP spread, proximal, middle and distal flexion
 finger=x[15:].reshape(4,4)
 axis=unit(arr([-.816,-.578,0]))
 edge=unit(np.cross(axis,[0,0,1]))
 spread=R.from_rotvec(finger[:,0:1]*edge)
 r=R.from_euler('z',finger[:,1:].flatten()).as_matrix()
 r[::3]=spread.as_matrix()@r[::3]
 return x[:3],R.from_rotvec(x[3:6]),np.concatenate([R.from_rotvec(x[6:15].reshape(3,3)).as_matrix(),r])
def seed():
 w=basis([.55,.19,.82],[-.08,1,-.35])*basis([-.816,-.578,0],[0,0,1]).inv()
 ang=[]
 for j,target in zip('１２先',[[20,18,-36],[21,-2,-8],[29,-3,4]]):
  k='右親指'+j
  a=align(rest[k]-rest[parents[k]],w.inv().apply(target))
  ang.extend(a.as_rotvec());w=w*a
 w=basis([.55,.19,.82],[-.08,1,-.35])*basis([-.816,-.578,0],[0,0,1]).inv()
 return np.r_[[-70,-19,-13],w.as_rotvec(),ang,np.radians([[1,20,32,20],[0,19,33,22],[-1,22,34,21],[-3,25,37,24]]).flatten()]
def display(h,x):
 v,M=h.calc(*grip(x));dist=gap(v)
 print('start',x[:6].round(3),'thumb',np.degrees(x[6:15]).round(1),'fingers',np.degrees(x[15:]).round(1))
 print('min',h.gaps(dist).round(2))
 for j in range(5):
  end='右'+'親人中薬小'[j]+'指先'
  pts=M[1+j*3:4+j*3,:,3];tip=M[3+j*3,:,:3]@(rest[end]-rest[parents[end]])+pts[-1]
  print('親人中薬小'[j],np.round(np.vstack([pts,tip])).astype(int).tolist())

def solve():
 h=Skin('右');x0=seed()
 finger=np.radians([[-2,32,32,20],[0,34,34,22],[1,31,35,20],[2,29,33,20]])
 x0[15:]=finger.ravel()
 wt=np.r_[12,14,12,.23,.23,.23,.28,.28,.28,.23,.23,.23,.23,.23,.23,np.tile([.080,.3,.235,.14],4)]
 def residual(x):
  v,M=h.calc(*grip(x));d=gap(v);targets=h.gaps(d)
  tips=M[[3,6,9,12,15],:,3]
  weight=arr([2,3,1,1,2.2,1.3,1,2,1.5,1,2,1.3,1,2,1.3,1])
  fingertip=arr([d[(h.labels==i)&(norm(h.d-h.orig[i])>12)].min() for i in [3,6,9,12,15]])
  # Contact through soft tissue. Leave a fraction of a millimetre for the triangles between vertices.
  return np.r_[(x-x0)/wt,(targets-1.)/weight, np.minimum(0,d-.58)*2,
         (fingertip-1.25)/1.25,(tips[:,1]-[6,23,7,-9,-26])/6,
         (tips[:,0]-[1,29,36,26,15])/14,(np.diff(x[15:].reshape(4,4),axis=0)/[.069,.155,.132,.14]).ravel()]
 result=least_squares(residual,x0,max_nfev=100,ftol=1e-6)
 print('solved',result.cost,result.nfev)
 return result.x
def export(x):
 t,w,j=grip(x)
 bones=[n[1:] for n in hand('右')[1:]]
 fields=dict(offset=(t/1000).round(8).tolist(),palm=w.as_quat().round(8).tolist(),fingers=dict(zip(bones,R.from_matrix(j).as_quat().round(8).tolist())))
 out=Path(__file__).resolve().parents[2]/'frontend/src/engine/cupGripPose.json'
 out.write_text('{\n  "offset": '+json.dumps(fields['offset'])+',\n  "palm": '+json.dumps(fields['palm'])+',\n  "fingers": {\n'+',\n'.join('    "' + k+'": '+json.dumps(v) for k,v in fields['fingers'].items())+'\n  }\n}\n',encoding='utf8')
if __name__=='__main__':
 x=solve()
 display(Skin('右'),x)
 export(x)
