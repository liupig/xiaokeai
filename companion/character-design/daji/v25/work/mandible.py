"""Refine the jaw strip without splitting the shared edge around the face."""
from measure import *
from scipy.interpolate import RectBivariateSpline
from collections import Counter
def refine(r):
 name,m,p,f,w,uv,n,k=r
 assert not k and len(p)==19*29
 pts=np.array(np.unravel_index(np.arange(len(p)),(19,29))).T.astype(float)
 J=pts.copy()
 W=list(w);tex=list(uv);N=list(n)
 for _ in range(2):
  edge={};new=[]
  def mid(i,j):
   a,b=sorted((i,j))
   if (a,b) in edge:return edge[(a,b)]
   if np.any((J[a]==J[b])&((J[a]==0)|(J[a]==[18,28]))):return None
   idx=len(W);edge[(a,b)]=idx
   new.append((J[a]+J[b])/2)
   tex.append((tex[a]+tex[b])/2);N.append((N[a]+N[b])/2)
   mix=Counter()
   for h,t in W[a]+W[b]:mix[h]+=.5*t
   W.append(list(mix.items()))
   return idx
  tri=[]
  for i,j,k0 in f:
   a,b,c=mid(i,j),mid(j,k0),mid(k0,i)
   if a!=None and b!=None and c!=None:tri.extend([(i,a,c),(a,j,b),(b,k0,c),(a,b,c)])
   elif a==None and b==None:tri.extend([(i,j,c),(c,j,k0)])
   elif b==None and c==None:tri.extend([(j,k0,a),(a,k0,i)])
   elif c==None and a==None:tri.extend([(k0,i,b),(b,i,j)])
   elif a==None:tri.extend([(i,j,b),(b,k0,c),(b,c,i)])
   elif b==None:tri.extend([(j,k0,c),(c,i,a),(c,a,j)])
   elif c==None:tri.extend([(k0,i,a),(a,j,b),(a,b,k0)])
  J=np.vstack([J,new]);f=np.array(tri)
 q=np.stack([RectBivariateSpline(np.arange(19),np.arange(29),v.reshape(19,29)).ev(*J.T) for v in p.T],1)
 q[:len(p)]=p
 nn=np.asarray(N);nn=nn/np.linalg.norm(nn,axis=1)[:,None]
 return name,m,q,f,W,np.asarray(tex),nn,k
