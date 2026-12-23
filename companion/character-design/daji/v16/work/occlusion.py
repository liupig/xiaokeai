from features import *
def scan(P,pose,points):
 hits=[[] for _ in points]
 for r in P:
  n,k,p,f,w,uv,N,K=r
  if p[:,1].max()<20 or p[:,1].min()>21.45:continue
  p=p.copy()
  for key,fac in pose.items():
   if key in K:
    i,d=K[key];p[i]+=fac*d
  v=pix(p);tris=v[f];a=tris[:,0];b=tris[:,1]-a;c=tris[:,2]-a
  det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
  for jj,(x,y) in enumerate(points):
   dx=x-a[:,0];dy=y-a[:,1]
   u=(dx*c[:,1]-dy*c[:,0])/(det+1e-19)
   t=(dy*b[:,0]-dx*b[:,1])/(det+1e-19)
   mask=(u>=0)&(t>=0)&(t+u<=1)&(abs(det)>1e-12)
   if mask.any():
    z=a[mask,2]+b[mask,2]*u[mask]+c[mask,2]*t[mask]
    hits[jj].extend([(round(float(l),2),n) for l in z])
 return [sorted(h)[:4] for h in hits]
if __name__=='__main__':
 P,_=load('look.dat')
 for key in [{},{'まばたき':1},{'笑い':1,'にこり':.65},{'ウィンク':1,'にこり':.34}]:
  print(key,scan(P,key,[(127,192),(134,193),(-130,196)]))
