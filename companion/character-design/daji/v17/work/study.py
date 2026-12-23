from common import *
from collections import Counter
parts,bones=pickle.load(open(root.parent/'v16/work/look.dat','rb'))
c=Counter(n for n,k,*_ in parts if 'Hair' in n or k in ['Hair','Silver','Silk'])
for nm,amount in c.items():
 ps=[p for n,k,p,*_ in parts if n==nm];P=np.vstack(ps)
 w=Counter(i for n,k,p,f,W,*_ in parts if n==nm for r in W for i,j in r)
 print(nm,amount,len(P),np.round(P.min(0),2),np.round(P.max(0),2),list(w)[:15])
for i,(n,pr,p) in enumerate(bones):
 if i>212 or i in range(16,25):print(i,n,pr,np.round(p,3))
print('hair materials',Counter(k for n,k,*_ in parts))
