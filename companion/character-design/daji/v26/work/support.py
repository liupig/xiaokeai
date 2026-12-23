"""Constrain shared shoulder weights against folded faces and stretched edges in extreme poses."""
from localarms import *
from surface import ramp
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
def optimize(p,F,w,n,B,iterations=110):
 clips=info('v25')['clips']
 act=[('raise',24,1),('raise',31,1),('hello',40,-1),('wave',8,-1),('idle',212,1),('heart',4,-1),('cross',0,1)]
 # Reflect source matrices into a common right/left local convention; the mirrored
 # stress cases contribute to the same set of constant PMX vertex weights.
 _,D,R=skin(p,w,B,[clips[k]['frames'][i] for k,i,_ in act])
 Y=np.diag([1.,1.,-1.]);R=Y@R@Y
 for s,h,g in [(1,78,266),(-1,42,265)]:
  x,y,z=p.T;x=x*s
  mask=(x>1.08)&(x<2.8)&(y>16.20)&(y<18.83)&(z>-.69)&(z<1.08)
  idx,f=np.unique(F[mask[F].all(1)],return_inverse=True);f=f.reshape(-1,3)
  P=p[idx];N=n[idx];E=len(idx)
  w0=np.array([[dict(w[j]).get(i,0) for i in [21,h-2,h,g]] for j in idx])
  assert abs(w0.sum(1)-1).max()<1.e-6
  adjust=ramp(x[idx],1.16,1.44)*ramp(x[idx],2.73,2.48)*ramp(y[idx],16.27,16.70)*ramp(y[idx],18.76,18.46)*ramp(z[idx],-.62,-.39)*ramp(z[idx],1.03,.84)
  pos=[];norm=[]
  for l,(key,i,direction) in enumerate(act):
   flip=np.array([s*direction,1.,1.]);b=[21,76,78,266] if direction>0 else [21,40,42,265]
   X=np.array([(P*flip-np.array(B[j][2]))@R[l,j].T+D[l,j] for j in b])*flip
   no=np.array([(N*flip)@R[l,j].T for j in b])*flip
   pos.append(X.transpose(1,0,2));norm.append(no.transpose(1,0,2))
  pos=np.array(pos);norm=np.array(norm)
  T=len(pos)
  def mix(st,a):return np.einsum('tvkd,vk->tvd',st,a)
  a,b,c=f.T
  area=np.linalg.norm(np.cross(P[b]-P[a],P[c]-P[a]),axis=1)
  edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
  u,v=edges.T
  length=np.linalg.norm(P[u]-P[v],axis=1)
  keep=length>.006
  scale=np.clip(.048/np.maximum(.003,length),.4,5.)
  G=coo_matrix((np.r_[scale,scale],(np.r_[u,v],np.r_[v,u])),shape=(E,E)).tocsr()
  H=diags(G.sum(1).A1)-G
  smooth=splu((diags(np.ones(E))+.95*H).tocsc())
  # Region boundary and arm influence bounds are enforced on each iteration.
  W=w0.copy()
  overall=np.zeros((E,4))
  baseA=np.maximum(.00032,area)
  for step in range(iterations):
   q=mix(pos,W);nm=mix(norm,W)
   m=unit(nm[:,a]+nm[:,b]+nm[:,c])
   ab=q[:,b]-q[:,a];ac=q[:,c]-q[:,a];face=np.cross(ab,ac)
   dot=np.einsum('tnd,tnd->tn',face,m)/baseA
   edge=q[:,u]-q[:,v];dist=np.linalg.norm(edge,axis=-1);ratio=dist/np.maximum(.006,length)
   # Soft lower bound on projected area. Weight by rest area to limit the leverage
   # of the original very small triangles at the underarm.
   th=.138
   ii,jj=np.where(dot<th);ee,tt=np.where((ratio>1.93)&keep[None,:])
   if step in [0,39,99,199,iterations-1]:print('side',s,step,'fold',int((dot<0).sum()),'near',len(ii),'over',len(ee),'peak',ratio.max().round(3),flush=True)
   if len(ii)+len(ee)==0:break
   res=(th-dot[ii,jj])[:,None]
   db=np.cross(ac[ii,jj],m[ii,jj]);dc=np.cross(m[ii,jj],ab[ii,jj])
   aa=np.maximum(.001,area[jj])[:,None]
   db*=res;dc*=res
   dep=(ratio[ee,tt]-1.93)*length[tt]*-.58
   de=unit(edge[ee,tt])*dep[:,None]
   iv=np.r_[a[jj],b[jj],c[jj],u[tt],v[tt]]
   it=np.r_[ii,ii,ii,ee,ee]
   grad=np.vstack([-db-dc,db,dc,de,-de])
   d=np.einsum('nkd,nd->nk',pos[it,iv],grad)
   # Project the step onto the three independent directions of the weight simplex.
   g0=np.stack([np.bincount(iv,weights=d[:,k],minlength=E) for k in range(4)],1)
   g0-=g0.mean(1)[:,None]
   change=W-w0
   g0-=.009*(H@change)+.00067*change
   steplen=.079 if step<iterations*.75 else .044
   diff=smooth.solve(g0)*adjust[:,None]
   overall=overall*(.865 if step<iterations*.85 else .52)+steplen*diff
   adv=overall.copy()
   adv*=np.minimum(1,.009/np.maximum(1.e-12,np.max(abs(adv),axis=1)))[:,None]
   W=np.maximum(0,W+adv)
   W/=W.sum(1)[:,None]
  for i in np.where(adjust>.00001)[0]:
   ww=W[i].copy();ww[ww<1.e-6]=0;ww/=ww.sum()
   w[idx[i]]=[([21,h-2,h,g][j],float(ww[j])) for j in np.argsort(-ww) if ww[j]>0]
 return w
