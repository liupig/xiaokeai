from common import *
def prior(n='refined.dat'):return pickle.load(open(root.parent/'v11/work'/n,'rb'))
def s(p):return np.c_[p[:,0]*130,344+(20.46-p[:,1])*130,-p[:,2]*130]
def front(P):
 rows=[r for r in P if r[0] in ('Face_','02 Face·Mandible')]
 T=np.concatenate([s(r[2])[r[3]] for r in rows])
 return T[T[:,:,2].max(1)>0]
def section(tris,y):
 tri=tris[(tris[:,:,1].min(1)<=y)&(tris[:,:,1].max(1)>=y)]
 a=tri.reshape(-1,3);b=np.roll(tri,1,axis=1).reshape(-1,3)
 m=(a[:,1]-y)*(b[:,1]-y)<0
 return a[m]+((y-a[m,1])/(b[m,1]-a[m,1]))[:,None]*(b[m]-a[m])
def sample(T,y,us=(0,5,10,15,20,30,40,50,60,75,90,100)):
 a=section(T,y+.003)
 a=a.reshape(-1,2,3)
 result=[]
 for x in us:
  p=a[(a[:,:,0].min(1)<=x)&(a[:,:,0].max(1)>=x)]
  if len(p):
   t=(x-p[:,0,0])/(p[:,1,0]-p[:,0,0]+1.e-9)
   result.append(np.max(p[:,0,2]+t*(p[:,1,2]-p[:,0,2])))
  else:result.append(0.)
 return np.array(result)
if __name__=='__main__':
 P,B=prior()
 for nm,k,p,f,w,uv,n,K in P:
  v=s(p); print(nm,k,len(p),v.min(0).round(1),v.max(0).round(1))
 T=front(P)
 print('  y  |  0   5  10  15  20  30  40  50  60  75  90 100')
 for y in [278,300,315,325,335,343,350,358,365,372,378,383,388,391,394,397,400,403,406,409,412,415,418,421,424,427,430,433,436,439,442,445,448,451,455,460,466,472,478,484,490,494]:
  print('%3d |'%y,' '.join('%3.0f'%x for x in sample(T,y)))
