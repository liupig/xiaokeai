from shape import *
m=load('core.pkl')
parts=[];m.bones=m.bones[:207]+m.bones[868:876]
def bi(i):return i-661 if i>=868 else i
def weights(v):
 w=v.weight;t=w.type
 a=1 if t==0 else w.weights.weight if t==3 else w.weights[0]
 return [(bi(i),float(j)) for i,j in zip(w.bones,w.weights if t==2 else [a,1-a]) if j>1e-5 and i>=0]
def movebone(i,b):
 p=np.array([b.location]);x,y,z=p[0];s=np.sign(x)
 if 23<=i<=38:return head(p)[0]
 if i in range(39,111):
  k=i-36 if i>=75 else i
  if k<=40:return (s*.41,18.59,.17)
  if k>=52:return hand(p)[0]
  a=np.interp(abs(x),[1.28,3.7,6.12],[1.86,2.519,3.56]);return (s*a,np.interp(abs(x),[1.28,3.7,6.12],[18.16,15.25,12.83]),np.interp(abs(x),[1.28,3.7,6.12],[.25,.45,-.125]))
 if 6<=i<=15 or 111<=i<=120 or 147<=i<=174 or i>=191 or i in (127,128,134,135):return feet(p)[0]
 if i==22:return (0,18.89,.18)
 return (x,y*.965,z-.14)
for i,b in enumerate(m.bones):
 b.location=list(movebone(i,b));b.parent=bi(b.parent)
 if isinstance(b.displayConnection,int):b.displayConnection=bi(b.displayConnection) if b.displayConnection<207 or 868<=b.displayConnection<876 else -1
 if b.additionalTransform:b.additionalTransform=(bi(b.additionalTransform[0]),b.additionalTransform[1])
for i in (6,11):m.bones[i].location[1]=0
for i in (7,12):m.bones[i].location=m.bones[114 if i==7 else 119].location
def blend(h,anchors):
 k=np.clip(np.searchsorted([v[0] for v in anchors],h)-1,0,len(anchors)-2)
 a,b=anchors[k:k+2];t=float(sm(a[0],b[0],h))
 return [(i,w) for i,w in [(a[1],1-t),(b[1],t)] if w>1e-6]
def bodyweights(p):
 W=[]
 for x,y,z in p:
  l=x>0;a=abs(x);j=36 if l else 0
  if a>1.611+.714*sm(16.37,13.67,y) and (z>-.373 or a>1.705 or y<16.12) and y>12.15:
   w=blend(y,[(12.52,j+52),(13.12,j+47),(14.83,j+47),(15.69,j+42),(18.7,j+42)])
   t=1.-sm(16.63,18.143,y)*(1.-sm(1.485,2.096,a))
   w=[(i,v*t) for i,v in w]+[(21,1-t)]
  else:
   w=blend(y,[(13.31,17),(14.45,19),(15.56,20),(16.35,21),(18.61,21),(19.25,22),(19.91,23)])
   if y<13.31:
    t=sm(13.25,11.35,y)*sm(0,.691,a)
    w=[(17,1-t),(211 if l else 207,t)]
  W.append([(i,v) for i,v in w if v>1e-6])
 return W
def add(name,mat,p,f,W,uv=None,n=None,K=None):
 if uv is None:uv=np.stack([p[:,0]*.2,p[:,1]*.2],1)
 if n is None:n=calc_normal(p,f)
 if isinstance(W,int):W=[[(W,1.)]]*len(p)
 parts.append((name,mat,p,f,W,uv,n,K or {}))
def core():
 p,f=load('iso.pkl')
 # soften wrist join and thigh seam
 x,y,z=p.T;a=abs(x)
 r=sm(11.24,10.28,y)
 p[:,0]=np.sign(x)*(1.072+(a-1.072)*(1-.19*r))
 p[:,2]=.06+(z-.06)*(1-.164*r)
 p[:,0]=np.where((a>3)&(y<13),np.sign(x)*((3.56+.4*(12.83-y))+(abs(p[:,0])-(3.56+.4*(12.83-y)))*(1-.56*sm(12.98,12.35,y))),p[:,0])
 p[:,2]=np.where((a>3)&(y<13),-.125+(z+.125)*(1-.42*sm(12.98,12.35,y)),p[:,2])
 add('Torso','Skin',p,f,bodyweights(p),np.stack([np.arctan2(x,-z)/6.283+.5,(20.19-y)/10],1))
 allp=np.array([v.co for v in m.vertices]);ff=np.array(m.faces);a=0
 for i,mat in enumerate(m.materials):
  b=a+mat.vertex_count//3;f=ff[a:b,::-1];a=b
  if i==17:continue
  fn=head if i<13 or i==18 else hand if i<15 else feet
  if i in [13,14]:f=f[(abs(allp[f,0])>5.69).all(1)]
  if i in [15,16]:f=f[(allp[f,1]<11.84).all(1)]
  ids,g=np.unique(f,return_inverse=True);g=g.reshape(-1,3)
  p=fn(allp[ids]);d={i:j for j,i in enumerate(ids)}
  W=[weights(m.vertices[j]) for j in ids]
  if i==13:
   x,y,z=p.T
   t=sm(12.744,13.19,y)
   p[:,0]=mix(x,np.sign(x)*(3.56-.391*(y-12.83)),.784*t)
   p[:,2]=mix(z,-.125+.245*(y-12.83),.78*t)
   for j,(x,y,z) in enumerate(p):
    if y>12.83:W[j]=blend(y,[(12.52,88 if x>0 else 52),(13.12,83 if x>0 else 47)])
  if i==15:
   x,y,z=p.T;r=sm(10.56,11.24,y)
   p[:,0]=np.sign(x)*(1.05+(abs(x)-1.05)*(1-.135*r));p[:,2]=.08+(z-.08)*(1-.18*r)
  uv=np.array([m.vertices[j].uv for j in ids]);K={}
  for mo in m.morphs:
   rows=[(d[q.index],q.index,q.offset) for q in mo.offsets if q.index in d]
   if rows:
    jj,ii,dd=zip(*rows);K[mo.name]=(np.array(jj),fn(allp[list(ii)]+dd)-p[list(jj)])
  n=calc_normal(p,g) if 13<=i<=16 else np.array([m.vertices[j].normal for j in ids])
  add(mat.name,['Face','Nose','Mouth','Brow','Lash','White','Line','Mouth','Lip','Teeth','Iris','Iris2','Glint','Skin','Nail','Skin','Nail','Skin','Scalp'][i],p,g,W,uv,n,K)
core()
exec((work/"join.py").read_text("utf8"))
for _,_,_,_,W,*_ in parts:
 for ii,row in enumerate(W):
  d={}
  for i,v in row:d[i]=d.get(i,0)+v
  W[ii]=list(d.items())
exec((work/'motion.py').read_text('utf8').split("hairchains={}")[0])
dump((parts,[(b.name,b.parent,b.location) for b in m.bones]),'gray.dat')
dump(m,'rig.pkl')
