from face6 import *
def buildLashes(P):
 nm,k,p,f,W,uv,n,K=next(r for r in P if r[0]=='Face_Eyelash')
 c=components(p,f);size=np.bincount(c)[c];x,y,z=plane(p)
 fields={}
 for t,(i,d) in K.items():
  fields[t]=np.zeros_like(p);fields[t][i]=d
 # Barycentric roots on the animated native eyelash margin, shared across all poses.
 def root(side,u,under=False):
  edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
  a,b=edges.T
  keep=(size[a]==(34 if under else 88))&((x[a]*side-u)*(x[b]*side-u)<=0)&(abs(x[a]-x[b])>.0001)
  a,b=a[keep],b[keep]
  if len(a)==0:
   pool=np.where((size==(34 if under else 88))&(side*x>0))[0]
   i=pool[np.argmin(abs(side*x[pool]-u))]
   return y[i],z[i],{t:d[i].copy() for t,d in fields.items()}
  l=(side*u-x[a])/(x[b]-x[a]);h=mix(y[a],y[b],l)
  pick=np.argmax(h) if under else np.argmin(h)
  i=a[pick];j=b[pick];t=l[pick]
  return h[pick],mix(z[i],z[j],t),{nm:mix(d[i],d[j],t) for nm,d in fields.items()}
 def save(tag,key):
  pos=np.array(V);tris=np.array(T);d={}
  for nm,D in Deltas.items():
   delta=np.array(D);ids=np.where(np.linalg.norm(delta,axis=1)>1e-8)[0];d[nm]=ids,delta[ids]
  P.append(('02 Face·V6 '+tag,key,pos,tris,[[(23,1.)]]*len(pos),np.zeros((len(pos),2)),np.tile([0.,0.,-1.],(len(pos),1)),d))
 def lash(side,u,dx,h,radius,low,curl=1.):
  y0,z0,keys=root(side,u,low)
  y0+=-1.45 if low else 3.35
  z0-=.033 if low else .033
  start=len(V);N=10;ring=6
  for j,t in enumerate(np.linspace(0,1,N)):
   hsign=1 if low else -1
   A=.48 if low else .65
   # The strand sweeps laterally before its lifted tip.
   xx=side*(u+dx*(t+A*t*(1-t))+curl*t*(1-t)*2.7)
   yy=y0+hsign*h*(t-.31*t*(1.-t))
   zz=z0-(.032 if low else .064)*(t*(2.-t))
   vx=side*(dx*(1+A*(1-2*t))+curl*(1-2*t)*2.7)
   vy=hsign*h*(.69+.62*t);length=max(.01,np.hypot(vx,vy))
   r=radius*(1-.996*t)**.836*(1+.18*np.sin(3.14159*t))
   for b in range(ring):
    a=2*np.pi*b/ring;rad=r*np.cos(a)
    X=xx+rad*vy/length;Y=yy-rad*vx/length
    V.append([X/390,20.46+(252-Y)/390,zz+.53*r*np.sin(a)/390])
    if j:
     m=start+(j-1)*ring+b;l=start+(j-1)*ring+(b+1)%ring
     T.extend([(m,l,l+ring),(m,l+ring,m+ring)])
    for nm,d in keys.items():
     ds=d.copy()
     if not low:
      # Roll the curled tips down as the upper lid closes.
      shut=sm(.018,.073,-d[1])
      ds[1]-=shut*1.24*h*t/390
      ds[0]-=shut*.13*dx*t*side/390
     Deltas[nm].append(ds)
 rng=np.random.default_rng(641)
 for low in (False,True):
  V=[];T=[];Deltas={t:[] for t in K}
  for side in (-1,1):
   if not low:
    # Individual fans rather than a regular row of spikes. Longest ones sit past the pupil.
    groups=[(120,3,8,.71),(133,5,10,1.),(148,4,13,.86),(163,5,14,.96),(175,4,15,1.19),(184,4,17,1.23),(196,6,22,1.68),(204,7,16,1.59),(211,5,25,1.98),(219,7,17,1.46),(229,13,26,1.91),(237,19,36,3.0),(245,14,23,1.66),(251,19,26,2.15),(260,23,19,2.33),(269,21,17,2.25),(277,24,15,1.83),(285,25,11,1.3),(288,29,12,1.81)]
    for i,(u,dx,h,r) in enumerate(groups):
     h*=rng.uniform(.84,1.08)*(.55+.45*sm(154,233,u))
     r*=.69+.31*sm(154,228,u)
     if u==237:h*=1.06
     if u==211:h*=1.19
     lash(side,u,dx,h,r,False,rng.uniform(-1.4,1.28))
     if i>1:
      lash(side,u-rng.uniform(2.2,4.7),dx+rng.uniform(-1.2,4.8),h*rng.uniform(.56,.92),r*.54,False,rng.uniform(-1.25,1.5))
     if i>9:
      lash(side,u+2.42,dx*.80+1.7,h*.59,.57,False,-.57)
   else:
    for i,(u,dx,h,r) in enumerate([(124,-4,7,.78),(132,-4,9,1.07),(143,-5,10,1.16),(152,-3,13,1.32),(161,-3,10,.93),(170,-1,16,1.42),(179,1,13,1.31),(187,3,15,1.36),(197,6,18,1.58),(205,4,13,1.26),(211,6,16,1.47),(220,7,21,1.79),(227,9,15,1.39),(234,12,20,1.86),(242,13,17,1.61),(248,16,17,1.8),(254,18,14,1.57),(260,18,9,1.78),(263,20,8,1.24)]):
     lash(side,u,dx+rng.uniform(-3.32,3.32),h*rng.uniform(.77,1.18),r*.93,True,rng.uniform(-.85,1.1))
     if i>2 and i%4!=0:lash(side,u+rng.uniform(1.63,5.48),dx+rng.uniform(-5,4),h*rng.uniform(.43,.81),r*.61,True,-.85)
  save('Lower fans' if low else 'Upper fans','Mink' if low else 'Lash')
