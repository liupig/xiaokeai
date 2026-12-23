"""A small redistribution between existing influences at the thumb web and posterior fold."""
from localarms import *
from scipy.optimize import minimize
from scipy.sparse import coo_matrix,diags
def guard(p,F,w,n,B):
 C=info('v25')['clips']
 for s,k in ((-1,0),(1,36)):
  for thumb in (True,False):
   center=[3.525*s,12.398,-.336] if thumb else [1.722*s,17.11,.198]
   b1,b2=(52+k,55+k) if thumb else (21,42+k)
   mask=np.linalg.norm(p-center,axis=1)<(.49 if thumb else .55)
   ix,tri=np.unique(F[mask[F].all(1)],return_inverse=True);a,b,c=tri.reshape(-1,3).T
   q=p[ix];edge=np.unique(np.sort(np.stack([np.r_[a,b,c],np.r_[b,c,a]],1),1),axis=0);i,j=edge.T
   G=coo_matrix((np.ones(len(i)*2),(np.r_[i,j],np.r_[j,i])),shape=(len(q),len(q))).tocsr()
   H=diags(G.sum(1).A1)-G
   amount=np.array([[dict(w[v]).get(t,0.) for t in (b1,b2)] for v in ix])
   if thumb:
    joint=np.array([dict(w[v]).get(b2+1,0.) for v in ix])
    amount[:,1]+=joint
    mix=joint/np.maximum(amount[:,1],1.e-9)
   can=(amount.min(1)>.0001)&(np.linalg.norm(q-center,axis=1)<(.355 if thumb else .43))
   shots=[('clap',0),('clap',6),('heart',4),('cross',0),('wave',5),('idle',0),('idle',212),('idle',281),('raise',28)] if thumb else [('wave',t) for t in [1,3,6,8,10,12,14]]+[('raise',24),('raise',31),('hello',40),('idle',212)]
   sm,D,R=skin(p,w,B,[C[u]['frames'][i] for u,i in shots]);init=sm(ix)
   Y=np.diag([1,1,-1]);R=Y@R@Y
   def rigid(h):return (q-B[h][2])@R[:,h].transpose(0,2,1)+D[:,h,None,:]
   dir=rigid(b2)-rigid(b1)
   if thumb:dir+=(rigid(b2+1)-rigid(b2))*mix[None,:,None]
   base=np.stack([sum(t*(R[:,j]@n[m]) for j,t in w[m]) for m in ix],axis=1)
   normal=unit(base[:,a]+base[:,b]+base[:,c])
   if thumb:
    def turn(h):return n[ix]@R[:,h].transpose(0,2,1)
    nd=turn(b2)-turn(b1)+(turn(b2+1)-turn(b2))*mix[None,:,None]
    lengths=np.linalg.norm(q[i]-q[j],axis=1)
   norm=np.maximum(1.e-6,np.linalg.norm(np.cross(q[b]-q[a],q[c]-q[a]),axis=1))
   need=.09 if thumb else .043
   def cost(X):
    nonlocal normal
    pos=init+X[None,:,None]*dir
    if thumb:
     normals=base+nd*X[None,:,None]
     normal=unit(normals[:,a]+normals[:,b]+normals[:,c])
    ab=pos[:,b]-pos[:,a];ac=pos[:,c]-pos[:,a]
    gap=(np.cross(ab,ac)*normal).sum(2)/norm-need
    r,k0=np.where(gap<0)
    if len(r)==0 and np.max(abs(X))==0:return 0.,np.zeros_like(X)
    G=gap[r,k0];t=(G/norm[k0])[:,None];v=normal[r,k0]
    db=np.cross(ac[r,k0],v)*t;dc=np.cross(v,ab[r,k0])*t
    it=np.r_[r,r,r];iv=np.r_[a[k0],b[k0],c[k0]];change=np.vstack((-db-dc,db,dc))
    grad=np.bincount(iv,weights=(dir[it,iv]*change).sum(1),minlength=len(q))
    strain=0.
    if thumb:
     edges=pos[:,i]-pos[:,j]
     le=np.linalg.norm(edges,axis=2)
     ratio=le/np.maximum(lengths,.007)
     l0,l1=np.where(((ratio>1.67)|(ratio<.24))&(lengths[None,:]>.007))
     dl=ratio[l0,l1]-np.clip(ratio[l0,l1],.24,1.67)
     strength=.158
     strain=strength*(dl@dl)
     wgt=unit(edges[l0,l1])*(strength*dl/lengths[l1])[:,None]
     for sign,idx in [(1,i[l1]),(-1,j[l1])]:
      grad+=sign*np.bincount(idx,weights=np.sum(dir[l0,idx]*wgt,1),minlength=len(X))
    reg=.024*X+.075*(H@X)
    return .5*(G@G+X@reg+strain),grad+reg
   X=np.zeros(len(ix));val=cost(X)[0]
   if val<1.e-10:continue
   bounds=[(-min(.18,u[1]*.93),min(.18,u[0]*.93)) if valid else (0.,0.) for u,valid in zip(amount,can)]
   r=minimize(cost,X,method='L-BFGS-B',bounds=bounds,options=dict(maxiter=260,ftol=1e-14,gtol=1e-9),jac=True)
   X=r.x
   for h in np.where(abs(X)>1.e-6)[0]:
    j0=ix[h]
    def transfer(j):
     if j==b1:return -1.
     if j==b2:return 1.-mix[h] if thumb else 1.
     if thumb and j==b2+1:return mix[h]
     return 0.
    w[j0]=[(j,float(t+X[h]*transfer(j))) for j,t in w[j0]]
   print(s,'thumb' if thumb else 'axilla',val,r.fun,'adjusted',np.sum(abs(X)>1.e-6),'max',max(abs(X)),flush=True)
