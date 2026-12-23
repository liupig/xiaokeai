"""Local conforming refinement and continuous cheek-to-chin fairing."""
from sections import s,np
from shape import sm
from scipy.spatial import cKDTree

def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-15)
def split(q,f,W,uv,n,K,limit):
 # Each shared edge receives one index. Split neighbouring faces as well,
 # including the one- and two-edge transition cases, leaving no T joints.
 e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=0)
 e,j=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True)
 v=s(q);a,b=v[e[:,0]],v[e[:,1]];x,y,d=(.5*(a+b)).T
 zone=(d>92)&(y>412)&(abs(x)<82)
 mouth=(y<447)&(abs(x)<36)
 keep=zone&(np.linalg.norm(a-b,axis=1)>limit*np.where(mouth,.62,1.))
 lookup=np.full(len(e),-1);lookup[keep]=len(v)+np.arange(keep.sum())
 mid=lookup[j].reshape(3,-1).T
 idx=(mid>=0).sum(axis=1)
 faces=[f[idx==0]]
 for h in range(3):
  t=(idx==1)&(mid[:,h]>=0)
  a,b,c=np.roll(f[t],-h,axis=1).T;u=mid[t,h]
  faces.extend([np.c_[a,u,c],np.c_[u,b,c]])
  t=(idx==2)&(mid[:,h]<0)
  a,b,c=np.roll(f[t],-h,axis=1).T;_,v1,w=np.roll(mid[t],-h,axis=1).T
  short=np.linalg.norm(v[a]-v[c],axis=1)>np.linalg.norm(v[b]-v[c],axis=1)
  faces.extend([np.c_[c,w,v1],np.c_[a[short],b[short],w[short]],np.c_[b[short],v1[short],w[short]],np.c_[a[~short],b[~short],v1[~short]],np.c_[v1[~short],w[~short],a[~short]]])
 a,b,c=f[idx==3].T;u,v1,w=mid[idx==3].T
 faces.extend([np.c_[a,u,w],np.c_[b,v1,u],np.c_[c,w,v1],np.c_[u,v1,w]])
 ends=e[keep];l,r=ends.T
 def extend(arr):return np.concatenate([arr,(arr[l]+arr[r])*.5])
 out={}
 for tag,(i,dp) in K.items():
  field=np.zeros_like(q);field[i]=dp
  new=(field[l]+field[r])*.5;added=np.flatnonzero(np.any(new!=0,axis=1))
  out[tag]=np.r_[i,added+len(q)],np.r_[dp,new[added]]
 assert all(W[a]==W[b] for a,b in ends)
 nn=extend(n);nn[len(q):]=unit(nn[len(q):])
 return extend(q),np.concatenate(faces),W+[W[a] for a in l],extend(uv),nn,out

def fair(q,f):
 # Weighted local polynomial fits on the actual surface, not in image space.
 # Evaluate in a tangent basis at every sample so the underside is included.
 v=s(q)
 x,y,d=v.T;a=abs(x)
 amount=sm(415,441,y)*sm(82,54,a)*sm(91,117,d)
 amount*=1.-sm(49,24,a)*sm(459,444,y)
 amount*=1.-.62*sm(37,16,a)*sm(473,458,y)
 sigma=4.2+2.4*sm(444,463,y)+.7*sm(28,57,a)
 mask=np.where(amount>1.e-6)[0]
 af,bf,cf=v[f].transpose(1,0,2)
 area=np.linalg.norm(np.cross(bf-af,cf-af),axis=1)
 weights=np.bincount(f.ravel(),weights=np.repeat(area,3),minlength=len(v))
 tree=cKDTree(v)
 shifted=v.copy()
 for i in mask:
  r=sigma[i];j=np.asarray(tree.query_ball_point(v[i],3.35*r))
  delta=(v[j]-v[i])/r
  w=np.exp(-np.sum(delta**2,axis=1)*.5)*weights[j]
  w/=max(w.sum(),1.e-16)
  ev,V=np.linalg.eigh((delta*w[:,None]).T@delta)
  if ev[1]<1e-6:continue
  z,u,b=(delta@V).T
  A=np.array([np.ones(len(b)),u,b,u*u,b*b,u*b])
  C=(A*w)@A.T+np.eye(6)*1.e-8;target=A@(z*w)
  quad=np.linalg.solve(C,target)[0];plane=np.linalg.solve(C[:3,:3],target[:3])[0]
  # Blend back the broad curvature, especially around the point of the chin.
  t=(.71*quad+.29*plane)*r*amount[i]
  diff=t*V[:,0]
  rounded=sm(466,485,y[i])
  # Lock the front of the lips and the cheek silhouette above the lower chin.
  shift=diff.copy()
  shift[:2]*=rounded
  shift[2]*=1.+(1.-rounded)*(1.-V[2,0]**2)*1.25
  shifted[i]+=shift
 # Tiny taper under the jaw to soften the flattened centre and its two corners.
 X,Y,D=shifted.T
 Y+=(.47*np.exp(-(a/10)**2)-.42*np.exp(-((a-12)/7.6)**2))*sm(479,492,y)*sm(99,132,d)
 # Ease the short shelf where the outer cheek turns into the chin in three-quarter view.
 D+=(-.94*np.exp(-((a-49)/10)**2-((y-447)/6.6)**2)
     +.73*np.exp(-((a-34)/10)**2-((y-458)/6.9)**2)
     +.61*np.exp(-((a-43)/9)**2-((y-454.4)/4.65)**2)
     -.49*np.exp(-((a-55)/8)**2-((y-447)/5.6)**2))*sm(100,128,d)*sm(409,429,y)*sm(79,58,a)
 return q+(shifted-v)*np.array([1,-1,-1])/130
