import numpy as np
from shape import calc_normal
def bridge(parts):
 face=next(r for r in parts if r[0]=='Face_')
 p=face[2];w=face[4];uv=face[5];n=face[6]
 # Use the inner rim of the v37 jaw and the outer rim from the temple up.
 right=[483,484,485,497,496,480,473,500,1035,477,478,469,532,391,47]
 left=[]
 for i in right:
  v=p[i]*[-1,1,1]
  j=np.argmin(np.linalg.norm(p-v,axis=1))
  assert np.linalg.norm(p[j]-v)<.003
  left.append(int(j))
 ids=np.array(left[::-1][:-1]+right)
 def build(P):
  t=np.linspace(0,1,19)[:,None];x,y,z=P.T
  a=np.abs(x);s=np.sign(x);h=(y-19.45)/1.21
  # Retract the inner edge into the neck volume. The arch passes under the ear.
  X=x[None,:]*(1-.59*t**2+.025*np.sin(t*np.pi))
  Y=y[None,:]+(.132+.063*h)*t-.042*np.sin(t*np.pi)
  Z=z[None,:]+(.326-z[None,:])*t
  return np.stack((X,Y,Z),2)
 a=build(p[ids]);rows,cols,_=a.shape
 i,j=np.indices((rows-1,cols-1));v=(i*cols+j).ravel()
 f=np.vstack([np.stack([v,v+1,v+cols],1),np.stack([v+cols,v+1,v+cols+1],1)])
 q=a.reshape(-1,3);norm=calc_normal(q,f)
 if norm[cols//2,1]>0:f=f[:,::-1];norm=-norm
 norm[:cols]=.52*norm[:cols]+.48*n[ids]
 norm/=np.maximum(1e-9,np.linalg.norm(norm,axis=1)[:,None])
 W=[];U=[]
 for r in range(rows):
  t=r/(rows-1)
  for j in ids:
   weights={}
   for bone,weight in w[j]:weights[bone]=weights.get(bone,0)+weight*(1-t)
   md=.22*t*max(0,min(1,(20.22-p[j,1])/.73))
   weights[23]=weights.get(23,0)+t-md
   weights[22]=weights.get(22,0)+md
   W.append([(k,v) for k,v in weights.items() if v>1e-6])
   U.append(uv[j]*(1-t)+np.array([.224 if p[j,0]<0 else .776,.477])*t)
 K={}
 for key,(vertices,delta) in face[-1].items():
  offset=np.zeros_like(p);offset[vertices]=delta
  d=build(p[ids]+offset[ids])-a
  d*=1-np.linspace(0,1,rows)[:,None,None];d=d.reshape(-1,3);ix=np.where(np.linalg.norm(d,axis=1)>1e-8)[0]
  if len(ix):K[key]=(ix,d[ix])
 parts.append(('02 Face·Mandible','Face',q,f,W,np.array(U),norm,K))
