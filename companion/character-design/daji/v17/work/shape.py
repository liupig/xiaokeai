from common import *
from collections import Counter
parts,bones=pickle.load(open(root.parent/'v16/work/look.dat','rb'))
for i,(n,k,p,f,W,uv,N,K) in enumerate(parts):
 if n=='03 Hair·Temple curl' and p[0,0]>0:
  a=p.reshape(-1,21,3);q=a[:,:20].mean(1);print(i,n,k,np.round(np.c_[q,np.ptp(a,axis=1)][::4],2))
 if n=='03 Hair·Loose curl' and p[0,0]>0:
  print(i,n,k,np.round(p.reshape(-1,21,3).mean(1)[::5],2))
 if n=='03 Hair·Cascade' and p[0,0]>.02 and not globals().get('first'):
  first=True; print('old',i,k,uv[:23],[(np.round(p[j],1),W[j]) for j in range(0,len(p),84)])
 if k in ('Skin','Satin'): print(i,n,k, np.round(p.min(0),2),np.round(p.max(0),2))
P=np.vstack([p for n,k,p,*_ in parts if k in ['Skin','Satin','Indigo','Gold']]);P=P[P[:,0]>=0]
for y in np.arange(19.6,12.9,-.2):
 r=P[abs(P[:,1]-y)<.11]; print('%4.1f'%y, ' '.join('%3.1f/%3.1f'%(min(a),max(a)) if len(a) else '---/---' for x in np.arange(0,2.8,.25) for a in [r[abs(r[:,0]-x)<.139,2]]))
m=load('finalrig.pkl')
print(len(m.rigids),len(m.joints))
for r in m.rigids:
 if r.bone>=245:print(vars(r))
