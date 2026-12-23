# Neaten the nape: the uppers follow the same cervical joint as the collar.
for index,r in enumerate(parts):
 n,k,p,f,W,uv,N,K=r
 if n=='05 Swim·Moon halter':
  E=p.reshape(24,8,3).copy()
  t=np.linspace(0,1,24)
  center=E.mean(1)
  d=unit((center-[0,0,.005])*[1,0,1])
  E+=d[:,None]*sm(.35,.64,t)[:,None,None]*.109
  W=[[(21,1-t0),(22,t0)] for t0 in sm(.32,.77,t) for j in range(8)]
  parts[index]=n,k,E.reshape(-1,3),f,W,uv,N,K
# Share the shading normal across UV islands. No smoothing across piping or
# across the embroidered trims. At the lower turn a round-over spans both rows.
labels={'Midnight blue','Ivory hip','Seated lining','Lapis facing','Scallop silk'}
fabrics=[r for r in parts if r[0].removeprefix('05 Swim·') in labels]
seampos=np.concatenate([r[2] for r in fabrics]);norm=np.concatenate([r[6] for r in fabrics])
_,ids=np.unique(np.round(seampos,5),axis=0,return_inverse=True)
avg=np.zeros_like(norm);np.add.at(avg,ids.ravel(),norm)
align=unit(avg[ids.ravel()]);idx=0
for n,k,p,f,W,uv,N,K in fabrics:
 N[:]=align[idx:idx+len(N)];idx+=len(N)
 if n.endswith('Midnight blue'):
  B=N.reshape(49,-1,3);B[:7]=unit(gaussian_filter1d(B[:7],1.55,axis=0,mode='nearest'))
  B[:,0,0]=0;N[:]=unit(N)
 if n.endswith('Seated lining'):
  B=N.reshape(39,-1,3);B[:]=unit(gaussian_filter1d(B,1.05,axis=0,mode='nearest'))
