"""Seat the two ear shells in the skull and loft the pinnae into the mandible."""
from contact import *
import json,shutil
from scipy.interpolate import CubicSpline
def smooth(a):
 a=np.clip(a,0,1);return a*a*(3.-2.*a)
def unit(p):return p/np.maximum(1.e-12,np.linalg.norm(p,axis=-1,keepdims=True))
def warp(p):
 x,y,z=p.T;u=abs(x)
 # The outer lip of the cut slopes down. Recess it more than the inner lip.
 d=y+.205*(u-.83)+.135*z
 a=1-smooth((d-21.325)/1.11)
 return np.column_stack((x-np.sign(x)*a*(.385+.475*(u-1.15)),y-.095*a,z-(.081+.143*z)*a))
def deform(p,N,func):
 q=func(p)
 J=np.stack([(func(p+.00001*axis)-func(p-.00001*axis))/.00002 for axis in np.eye(3)],axis=2)
 assert np.min(np.linalg.det(J))>.19
 n=unit(np.linalg.solve(J.transpose(0,2,1),N[:,:,None])[:,:,0])
 n[np.all(q==p,1)]=N[np.all(q==p,1)]
 return q,n
def shell(r):
 name,mat,p,f,w,uv,N,K=r
 q,n=deform(p,N,warp)
 # No ear simulation in the socket, and identical weights on the two shared edges.
 fac=smooth((p[:,1]-21.665)/.205)
 W=[]
 for t,row in zip(fac,w):
  if t>=1:W.append(row);continue
  ww=[(i,v*t) for i,v in row if i!=23 and v*t>1.e-6]
  W.append([(23,1-sum(v for _,v in ww))]+ww)
 assert max(map(len,W))<=4
 return (name,mat,q,f,W,uv,n,K)
def pinna(r,s):
 # Smooth elliptical sections. The medial wall passes behind the temple surface
 # and the shallow concha opens towards the face. The lobule is free at the bottom.
 h=41;m=49
 t=np.linspace(0,1,h);a=np.linspace(0,np.pi*2,m)
 b=t[:,None];c=np.cos(a)[None,:];d=np.sin(a)[None,:]
 k=np.array([[0,19.957,.785,.785,-.066,.0],[.09,19.976,.704,.847,-.063,.049],
 [.18,20.011,.606,.895,-.060,.080],[.305,20.077,.535,.950,-.046,.107],
 [.45,20.167,.514,.992,-.030,.119],[.60,20.282,.54,1.026,-.017,.126],
 [.74,20.410,.598,1.037,-.022,.118],[.86,20.498,.676,1.008,-.039,.088],
 [.943,20.542,.771,.954,-.05,.045],[1,20.552,.869,.869,-.056,0.]])
 y,inside,outside,z,radius=CubicSpline(k[:,0],k[:,1:],bc_type='natural')(b).transpose(2,0,1)
 x=inside+(outside-inside)*(.5+.5*c)
 z=z+radius*d-(1-c)*.061*np.sin(np.pi*b)+.036*np.exp(-((x-.868)/.091)**2-((y-20.313)/.140)**2)*np.minimum(d,0)**2
 y=CubicSpline(k[:,0],k[:,1],bc_type='clamped')(b)
 y=y-.013*np.sin(np.pi*b)**2*c+.036*smooth((.77-x)/.20)*(1-smooth((b-.16)/.38))
 grid=np.stack([s*x,y,z],axis=-1)
 tang=np.gradient(grid,axis=0)
 edge=grid[:,:-1];n=unit(np.cross(tang[:,:-1],np.roll(edge,-1,1)-np.roll(edge,1,1)))*s
 n[0]=[0,-1,0];n[-1]=[0,1,0];n=np.concatenate([n,n[:,:1]],1)
 u,v=np.meshgrid(a/(np.pi*2),t);uv=np.stack([u,v],-1)
 ids=np.arange(h*m).reshape(h,m)
 ids[:,-1]=ids[:,0];ids[0,:]=0;ids[-1,:]=(h-1)*m
 l=ids[:-1,:-1].ravel();a=ids[1:,:-1].ravel();b=ids[:-1,1:].ravel();c=ids[1:,1:].ravel()
 f=np.stack([l,a,b,a,c,b],1).reshape(-1,3)
 f=f[(f[:,0]!=f[:,2])&(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])]
 ids,f=np.unique(f,return_inverse=True);f=f.reshape(-1,3).astype('i')
 if s<0:f=f[:,::-1]
 p=grid.reshape(-1,3)[ids];n=n.reshape(-1,3)[ids]
 assert ((np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])*n[f].mean(1)).sum(1)>0).all()
 return (r[0],r[1],p,f,[[(23,1.)] for _ in p],uv.reshape(-1,2)[ids],n,{})
def fold(r,s,pinna):
 name,mat,p,f,w,uv,N,K=r
 dx,dz={'Helix':(-.035,-.064),'Antihelix':(-.038,-.002),'Tragus':(-.030,-.033)}[name.split('·')[-1]]
 q=p+[s*dx,0,dz]
 if not name.endswith('Tragus'):
  # Each cartilage ring follows the new surface. Part of each cross-section is
  # embedded rather than suspending a second outline in front of the pinna.
  isrim=name.endswith('Helix')
  ring=9 if isrim else 8
  shell=list(pinna);shell[2]=shell[2][:,[2,1,0]]
  v=q.reshape(-1,ring,3);c=v.mean(1)
  front=-outer([shell],c[:,[1,0]],-1)
  assert np.all(front<0)
  depth=front+(.004 if isrim else .003)
  if not isrim:depth[[0,-1]]+=.006
  v[:,:,2]+=(depth-c[:,2])[:,None]
  axis=np.gradient(c,axis=0);g=np.gradient(depth-c[:,2])
  if isrim:
   axis[0]=axis[-1]=(c[1]-c[-2])*.5
   g[0]=g[-1]=(depth[1]-c[1,2]-depth[-2]+c[-2,2])*.5
  grad=axis[:,:2]*(g/np.sum(axis[:,:2]**2,axis=1))[:,None]
  N=N.copy()
  N[:,:2]-=np.repeat(grad,ring,axis=0)*N[:,2,None]
  N=unit(N)
  if isrim:
   # Both ends of the original helix meet with different one-sided tangents.
   v[0]=v[-1]=.5*(v[0]+v[-1])
   n=N.reshape(-1,ring,3)
   n[0]=n[-1]=unit(n[0]+n[-1])
 else:
  scale=np.array([.87,.91,.9])
  q=(q-q.mean(0))*scale+q.mean(0)+[-s*.011,.003,0]
  N=unit(N/scale)
 return (name,mat,q,f,w,uv,N,K)
if __name__=='__main__':
 A,B=load('../../v26/work/look.dat')
 fixed=[]
 for j,r in enumerate(A):
  s=1 if r[2][0,0]>0 else -1
  if r[0].startswith('04 Ears·'):A[j]=shell(r)
  elif r[1]=='EarSkin':A[j]=pinna(r,s) if r[0].endswith('·Ear') else fold(r,s,A[12 if s<0 else 14])
  else:continue
  fixed.append(j)
 for j in fixed:
  r=A[j]
  if '耳底' in r[0]:
   p=r[2];s=np.sign(p[0,0]);dist=outer([A[11]],p[:,1:],s)-abs(p[:,0])
   print(r[0],'depth',np.round([min(dist),max(dist)],4))
   assert np.min(dist)>.033
  if r[0].endswith('·Ear'):
   p=r[2];s=np.sign(p[0,0])
   yz=p[1:-1].reshape(-1,48,3)[:,24,:]
   d=outer([A[819],A[11]],yz[:,1:],s)-abs(yz[:,0])
   print(r[0],s,d.round(3))
 for key in ('arm-basis.json','finalrig.pkl'):shutil.copyfile(root.parent/'v26/work'/key,work/key)
 dump((A,B),'refined.dat');dump((A,B),'look.dat')
 print('ear groups',len(fixed))
