from measure import *
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-11)
def frame(B):
 s,e,w=[np.array(B[j][2]) for j in (78,83,88)]
 a,b=unit(e-s),unit(w-e)
 return e,a,b
def local(P,B):
 e,a,b=frame(B);h=unit(a+b);t=(P-e)@h
 for _ in range(4):
  frac=np.clip(.5+t/1.14,0,1);r=frac*frac*(3-2*frac)
  d=unit(a[None,:]+(b-a)[None,:]*r[:,None])
  t=((P-e)*d).sum(1)
 v=unit(np.cross([0,0,1],d));back=np.cross(d,v)
 return t,((P-e)*v).sum(1),((P-e)*back).sum(1),v,back
if __name__=='__main__':
 A,B=load('temp/v25.dat');p,f,w,uv,n=A[0][2:7]
 t,x,z,v,back=local(p,B)
 sel=np.array([sum(t for b,t in row if 78<=b<=88 or b==266) for row in w])>.3
 for r in np.arange(-2.80,2.62,.125):
  take=(abs(t-r)<.048)&sel
  if not take.any():continue
  u=np.stack([x[take],z[take]],1);lo=u.min(0);hi=u.max(0)
  print('%5.2f'%r,((lo+hi)/2).round(3),(hi-lo).round(3),len(u))
