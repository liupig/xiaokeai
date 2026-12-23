from survey import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def groups(r):
 f=r[3];e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
 n=len(r[2]);a=coo_matrix((np.ones(len(e)),e.T),shape=(n,n))
 _,c=connected_components(a,directed=False)
 return [np.flatnonzero(c==j) for j in range(c.max()+1)]
if __name__=='__main__':
 for label in ['Face_Eyelash','02 Face·V5 Crease','02 Face·V6 Upper fans','02 Face·V6 Lower fans']:
  r=next(r for r in P if r[0]==label)
  for k in ['','まばたき','笑い']:
   q=posed(r,k);q[:,0]-=459
   if 'fans' in label:
    a=q.reshape(-1,10,6,3).mean(2);print(label,k,' '.join('%d,%d,%d>%d,%d,%d'%tuple(np.r_[x[0],x[-1]]) for x in a if x[0,0]>0)[::1][:410]);continue
   for i in groups(r):
    a=q[i]
    if np.mean(a[:,0])<0 or len(i)<21:continue
    print(label,k,len(i),' '.join('%d/%d/%d'%tuple(x) for x in a[a[:,0].argsort()[::max(1,len(a)//14)]]))
 print('frontal edge')
 T=front(P)
 for y in range(415,710,10):
  a=section(T,260+y/3+.00001);print(y,round(a[:,0].max()*3,1),round(a[a[:,0].argmax(),2]*3,1),end='  ')
 print()
