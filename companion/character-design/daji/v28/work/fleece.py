"""Fine silver locks follow the concave surface of each fox ear."""
import numpy as np
from scipy.ndimage import map_coordinates
def unit(p):return p/np.maximum(1e-9,np.linalg.norm(p,axis=-1,keepdims=True))
def feather(r,s):
 face=r[2].reshape(51,55,3)
 rng=np.random.default_rng(7488+s)
 t=np.linspace(0,1,21);theta=np.linspace(0,np.pi*2,8)
 side='左' if s>0 else '右'
 ids=[23,216,260,261,262] if s>0 else [23,215,255,256,257]
 for j in range(42):
  edge=j>=28;phase=rng.uniform(0,6.28)
  if not edge:
   a=(j%14)/13
   end=.522+.251*(1-a)+rng.uniform(-.061,.067)
   e0=.268+.124*rng.random()
   q=-.36+.847*a+rng.uniform(-.087,.087)
   v=q-.275*(1-t)+.068*np.sin(t*np.pi*1.1+phase)
   height=e0+(end-e0)*t
   lift=-.029+.056*t+.034*np.sin(np.pi*t)
   w=rng.uniform(.015,.034) if j<14 else rng.uniform(.004,.014)
  else:
   a=(j-28)/13
   e0=.328+.415*a
   height=e0+t*(.106+.102*rng.random())
   v=.875+.122*t+.008*np.sin(13*t+phase)
   lift=-.012+.025*t
   w=rng.uniform(.013,.028)
  uv=np.stack([(height-.004)*50/.996,27+np.arcsin(np.clip(v,-1,1))*54/np.pi])
  path=np.column_stack([map_coordinates(face[:,:,k],uv,order=3,mode='nearest') for k in range(3)])
  front=np.array([.54*s,0,-.842])
  path+=front*lift[:,None]
  if edge:
   path[:,0]+=s*t**2*rng.uniform(.032,.072)
  axis=unit(np.gradient(path,axis=0));U=unit(np.cross(front,axis));V=np.cross(axis,U)
  radius=(.001+np.sin(t*np.pi)**.72*(1.10-.44*t))*w
  radial=U[:,None,:]*np.cos(theta)[None,:,None]+V[:,None,:]*np.sin(theta)[None,:,None]*.455
  p=(path[:,None,:]+radial*radius[:,None,None]).reshape(-1,3)
  N=unit(U[:,None,:]*np.cos(theta)[None,:,None]*.455+V[:,None,:]*np.sin(theta)[None,:,None]).reshape(-1,3)
  a=np.arange(20)[:,None]*8+np.arange(7)
  f=np.stack((a,a+1,a+8,a+8,a+1,a+9),-1).reshape(-1,3).astype('i')
  u0=rng.uniform(.11,.89)
  rgbX=u0+.025*np.cos(theta)[None,:]+t[:,None]*.003
  rgbY=(1-height if edge else .73-.443*t)[:,None]+np.zeros((1,8))
  tex=np.stack([rgbX,rgbY],axis=2).reshape(-1,2)
  k=np.interp(p[:,1],[21.49,21.87,22.351,22.827,23.255],[0,1,2,3,4])
  W=[[(ids[i],float(w)) for i,w in enumerate(row) if w>1.e-6] for row in np.maximum(0,1-abs(k[:,None]-np.arange(5)))]
  yield ('04 Ears·'+('霜边' if edge else '银绒')+side,'FrostMantle' if edge else 'OpalFleece',p,f,W,tex,N,{})
