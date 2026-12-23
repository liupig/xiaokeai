from common import *
P,B=load('restored.dat')
def ray(x,y,key):
 items=[]
 for nm,k,p,f,W,uv,n,K in P:
  if not nm.startswith('Face_'):continue
  q=p.copy()
  for v,r in ([(key,1)] if key else []):
   if v in K:
    ids,d=K[v];q[ids]+=r*d
  h=q[f];i=np.where(((h[:,:,0].min(1)<=x)&(h[:,:,0].max(1)>=x)&(h[:,:,1].min(1)<=y)&(h[:,:,1].max(1)>=y)))[0]
  for j in i:
   a=h[j,:,:2].T
   try:w=np.linalg.solve(np.vstack([a,np.ones(3)]),[x,y,1])
   except:continue
   if w.min()>=-1e-6:items.append((round(w@h[j,:,2],4),nm,f[j].tolist()))
 print(x,y,key,sorted(items)[:4])
for x,y in [(.147,19.672),(.156,19.672),(.17,19.96),(.13,19.966),(.144,19.963),(.001,19.793)]:
 for key in [None,'あ']:ray(x,y,key)
