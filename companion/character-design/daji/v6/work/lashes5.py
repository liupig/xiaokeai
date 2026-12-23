from face5 import *
def subset(row,mask,name,key):
 _,_,p,f,w,uv,n,K=row
 ids=np.flatnonzero(mask);im=np.full(len(p),-1);im[ids]=np.arange(len(ids))
 keys={}
 for label,(i,d) in K.items():
  k=mask[i]
  if k.any():keys[label]=(im[i[k]],d[k])
 return (name,key,p[ids],im[f[mask[f].all(axis=1)]],[w[i] for i in ids],uv[ids],n[ids],keys)
def finish(parts):
 j=next(i for i,r in enumerate(parts) if r[0]=='Face_Eyelash')
 row=parts[j];name,k,p,f,w,uv,n,K=row
 c=components(p,f);size=np.bincount(c)[c];x,y,z=screen(p).T;u=abs(x)
 crease=size==42
 y[crease]-=1.7+3.7*G(u[crease]-63,26)
 # Lift the last few millimetres of the eyeliner, keeping the root on the lid.
 wing=sm(86,108,u)*sm(345,339,y)
 y-=wing*4.76;x+=np.sign(x)*wing*1.05
 z[crease]-=.046+.012*G(u[crease]-73,22)
 p[:]=xyz(x,y,z)
 tiny=(y>345.5)&(u>50)&(size<=19)
 discard=np.isin(c,c[tiny])
 parts[j]=subset(row,~(crease|discard),name,k)
 parts.append(subset(row,crease,'02 Face·V5 Crease','Line'))
 pos=[];tris=[];keys={t:[] for t in K};ds={}
 for t,(i,d) in K.items():
  ds[t]=np.zeros_like(p);ds[t][i]=d
 for side in [-1,1]:
  for low in [False,True]:
   pool=np.where(((size==34) if low else (size==88))&(x*side>0))[0]
   samples=[(43,3.3,-1),(47,4.1,-1),(51,5.1,-.8),(55,3.2,-.2),(58,5.8,.5),(61,3.8,1),(64,4.2,1.4),(68,6.2,1.9),(70,4.2,1.6),(73,4.6,2.5),(76,6.2,3.2),(78,4.6,3.2),(81,5.6,4.6),(83,4,4),(85,4.1,6),(87,3,5),(88,2.2,6)] if low else [(41,3.9,.5),(46,4.1,1.5),(50,5.8,2.1),(54,4.7,2.0),(56,7.2,2.1),(60,5.4,2.3),(63,7.5,3.6),(67,6.2,3.4),(69,10.3,4.1),(71,7,3.4),(74,6.8,4.3),(76,9.7,6.8),(78,7.6,5.9),(81,12.4,7.8),(83,7.8,6.1),(85,10.6,8.8),(87,6.1,6.1),(89,9.8,11),(91,6.2,10),(93,9.3,10.5),(94,6.6,11.3),(97,6.7,11.6),(99,4.1,10)]
   for i,(u0,h,dx) in enumerate(samples):
    if low:
     h*=.87+.23*np.cos(i*4.22);dx+=.7*np.sin(i*4.67)
    else:
     h*=.88+.16*np.sin(i*4.11);dx+=1.06*np.sin(i*3.82)
    rootY=smooth(u0,[(35,350.7),(60,350.8),(70,350.2),(80,348.6),(85,346.6),(90,344.6)]) if low else smooth(u0,[(31,344),(42,339.9),(58,334.9),(70,333.37),(80,333.21),(89,334.0),(95,334.8),(101,335)])
    D=(x[pool]*side-u0)**2+2*(y[pool]-rootY)**2
    rank=np.argsort(D)[:3];inds=pool[rank]
    wgt=1/(D[rank]+.24);wgt/=sum(wgt)
    z0=np.dot(z[inds],wgt)-(.037 if low else .057)
    start=len(pos);radius=(.44 if low else .92)*(.72+.25*np.sin(i*3.5)+.18*G(u0-81,14))
    rt=np.linspace(0,1,7)
    for l,t in enumerate(rt):
     xx=side*(u0+dx*(1.76*t-.76*t*t))
     yy=rootY+(h*t if low else -h*(.57*t+.43*t*t))
     zz=z0-(.027 if low else .061)*t*(2.-t)
     rad=radius*(1.-.985*t)**.88
     for m in range(4):
      a=m*pi/2;pos.append([(xx+rad*cos(a))/130,20.46+(344-yy+rad*cos(a)*side*dx/h*(-1 if low else 1))/130,zz+.41*rad*sin(a)/130])
      if l:
       i0=start+(l-1)*4+m;i1=start+(l-1)*4+(m+1)%4
       tris.extend([(i0,i1,i1+4),(i0,i1+4,i0+4)])
      for label in keys:
       d=wgt@ds[label][inds]
       if not low:d[1]-=1.21*h*t*sm(.02,.085,-d[1])/130
       keys[label].append(d)
 pos=np.array(pos);tris=np.array(tris)
 outK={}
 for nm,d in keys.items():
  d=np.array(d);ids=np.where(np.linalg.norm(d,axis=1)>1.e-8)[0];outK[nm]=ids,d[ids]
 parts.append(('02 Face·V5 Filaments','Lash',pos,tris,[[(23,1.)]]*len(pos),np.zeros((len(pos),2)),np.tile([0.,0.,-1.],(len(pos),1)),outK))
