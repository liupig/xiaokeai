def bind(t,ids):
 t=np.clip(t,0,.99999)*(len(ids)-1);i=int(t)
 return [(ids[i],1-t+i),(ids[i+1],t-i)] if len(ids)>1 else [(ids[0],1)]
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-10)
def grid(n,m):
 a=(np.arange(n-1)[:,None]*m+np.arange(m-1)[None,:]).ravel()
 return np.vstack([np.stack([a,a+m,a+1],1),np.stack([a+1,a+m,a+m+1],1)])
def surface(name,mat,P,W,uv=None,orient=None,loop=False):
 n,l=P.shape[:2];f=grid(n,l);p=P.reshape(-1,3)
 if uv is None:uv=np.stack(np.meshgrid(np.linspace(0,1,l),np.linspace(0,1,n)),2)
 N=calc_normal(p,f).reshape(n,l,3)
 if loop:N[:,0]=N[:,-1]=unit(N[:,0]+N[:,-1])
 if orient is not None and np.sum(N*orient)<0:N*=-1;f=f[:,::-1]
 if isinstance(W,int):W=[[(W,1.)]]*len(p)
 elif callable(W):W=[W(*q) for q in p]
 elif len(W)==n:W=[r for r in W for j in range(l)]
 parts.append((name,mat,p,f,W,uv.reshape(-1,2),N.reshape(-1,3),{}))
def spline(P,n):
 P=np.asarray(P);t=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1),1e-5))]
 return CS(t/t[-1],P)(np.linspace(0,1,n))
def sample(r,t):
 if np.isscalar(r):return np.full(len(t),r)
 return PC(np.linspace(0,1,len(r)),r)(t)
def tube(n,k,P,r,w,depth=None,axis=None,S=8,L=None,twist=0,texture=(0,1),flute=0):
 P=np.asarray(P,dtype=float);P=spline(P,L) if L else P;T=unit(np.gradient(P,axis=0));t=np.linspace(0,1,len(P));R=sample(r,t);D=R if depth is None else sample(depth,t)
 if axis is None:axis=np.eye(3)[abs(T[0]).argmin()]
 U=[unit(np.cross(T[0],axis))]
 for i in range(1,len(P)):U.append(unit(U[-1]-T[i]*np.dot(U[-1],T[i])))
 U=np.array(U);V=np.cross(T,U)
 A=np.linspace(0,2*pi,S+1)[None,:]+t[:,None]*twist
 ds=(np.cos(A)*R[:,None])[...,None]*U[:,None]+(np.sin(A)*D[:,None])[...,None]*V[:,None]
 if flute:ds*=1+flute*np.sin(A*5)[:,:,None]
 uv=np.stack(np.meshgrid(np.linspace(0,1,S+1),mix(*texture,t)),2)
 surface(n,k,P[:,None]+ds,w,uv,ds,True)
 return P,U,V,R,D
def gem(n,k,c,r,w,rot=0,S=12,H=9,pear=0,tilt=0):
 if np.isscalar(r):r=(r,r,r)
 a,b=np.meshgrid(np.linspace(0,2*pi,S+1),np.linspace(-pi/2+.002,pi/2-.002,H))
 x=np.cos(a)*np.cos(b)*r[0]*(1-pear*np.sin(b));y=np.sin(b)*r[1];z=np.sin(a)*np.cos(b)*r[2]*(1-pear*np.sin(b))
 x,y=x*cos(rot)-y*sin(rot),x*sin(rot)+y*cos(rot)
 d=np.stack([x*cos(tilt)+z*sin(tilt),y,z*cos(tilt)-x*sin(tilt)],2)
 surface(n,k,d+c,w,orient=d,loop=True)
def line(n,k,P,r,w,L=24,S=7):return tube(n,k,P,r,w,L=L,S=S)
def oval(c,r,plane='xy',N=33):
 a=np.linspace(0,2*pi,N);v=np.zeros((N,3));v[:,'xyz'.index(plane[0])]=r[0]*np.sin(a);v[:,'xyz'.index(plane[1])]=r[1]*np.cos(a);return v+c
def ring(n,k,c,r,s,w,plane='xy'):tube(n,k,oval(c,r,plane),s,w)
