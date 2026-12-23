from localarms import *
def section(tag,frame=28,full=False):
 A,B=load('temp/'+tag+'.dat');p,f,w,uv,n=A[0][2:7]
 cl=info(tag if full else 'v25')['clips']
 sm,D,R=skin(p,w,B,[cl['raise']['frames'][frame]])
 u,e,h=D[0,[78,83,88]]
 axis=unit(h-u);lat=unit(np.cross(axis,[0,0,-1]));back=np.cross(axis,lat)
 ix,tri=np.unique(f[((p[:,0]>1.05)&(p[:,1]>12.4))[f].all(1)],return_inverse=True);tri=tri.reshape(-1,3)
 P=sm(ix)[0]-e
 coord=P@np.stack((lat,back),1)
 t=P@axis
 def cut(s):
  d=t-s
  sel=tri[(d[tri].min(1)<0)&(d[tri].max(1)>=0)];l=sel.ravel();r=sel[:,[1,2,0]].ravel()
  m=(d[l]<0)!=(d[r]<0);l=l[m];r=r[m]
  q=coord[l]+(coord[r]-coord[l])*(d[l]/(d[l]-d[r]))[:,None]
  q=q[np.linalg.norm(q,axis=1)<.85]
  return np.ptp(q,axis=0).round(4).tolist()
 return {str(t):cut(t) for t in [-2.6,-2.45,-2.2,-2,-1.75,-1.5,-1,-.5,-.25,0,.35,.55,.8,1,1.5,2,2.2]}
if __name__=='__main__':
 for k in ['v25','v26']:print(k,section(k))
