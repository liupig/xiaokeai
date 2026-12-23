from common import *
def outer(rows,yz,side=1):
 tri=np.concatenate([r[2][r[3]] for r in rows])
 q=tri[tri[:,:,0].mean(1)*side>0];p=q[:,0]
 a=q[:,1]-p;b=q[:,2]-p
 det=a[:,1]*b[:,2]-a[:,2]*b[:,1]
 take=abs(det)>1e-12
 p,a,b,det=[v[take] for v in (p,a,b,det)]
 result=[]
 for chunk in np.array_split(np.atleast_2d(yz),max(1,len(yz)//35)):
  y,z=(chunk[:,None,:]-p[None,:,1:]).transpose(2,0,1)
  r=(y*b[:,2]-z*b[:,1])/det
  t=(-y*a[:,2]+z*a[:,1])/det
  h=(p[:,0]+r*a[:,0]+t*b[:,0])*side
  result.extend(np.where((r>=-1.e-9)&(t>=-1.e-9)&(r+t<1+1e-9),h,-1000).max(1))
 return np.array(result)
