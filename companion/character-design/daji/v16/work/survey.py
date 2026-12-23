from sections import *
P,B=prior('refined.dat')
def pix(p):
 a=s(p);return np.c_[459+a[:,0]*3,(a[:,1]-260)*3,717-a[:,2]*3]
def posed(r,k):
 q=r[2].copy()
 if k in r[7]:
  i,d=r[7][k];q[i]+=d
 return pix(q)
if __name__=='__main__':
 for r in P:
  name,mat,p,f,w,uv,n,K=r
  if name=='Torso':continue
  a=pix(p);print(name,mat,len(p),a.min(0).round(1),a.max(0).round(1),','.join(k+':'+str(len(i)) for k,(i,d) in K.items()))
 for k in ['','にこり','笑い','あ']:
  q=posed(next(r for r in P if r[0]=='Face_Mouthline'),k)[:-32]
  print(k, q.min(0).round(1),q.max(0).round(1))
  print(' '.join(str(int(q[a,0]))+':'+str(round(float(q[a,1]),1)) for a in range(0,len(q),6)))
 for r in P:
  if 'にこり' in r[7]:
   a=pix(r[2]);b=posed(r,'にこり');u,t=r[7]['にこり'];print('smile',r[0],(b-a).min(0).round(2),(b-a).max(0).round(2),a[u].min(0).round(2),a[u].max(0).round(2))
