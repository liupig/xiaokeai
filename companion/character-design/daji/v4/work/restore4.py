"""V4. Keep the V3 fitted body, recover native v37 hands and facial phonemes."""
from shape import *
import json,collections
from PIL import Image
v3=root.parent/'v3'
native=load('core.pkl')
P0=np.array([v.co for v in native.vertices])
def part_indices(i):
 a=sum(x.vertex_count for x in native.materials[:i])//3
 return np.asarray(native.faces)[a:a+native.materials[i].vertex_count//3,::-1]
def norm(v):return v/np.maximum(1.e-12,np.linalg.norm(v,axis=-1,keepdims=True))
def basis(v,d):
 u=norm(np.asarray(v));z=norm(np.cross(u,d));return np.stack((u,np.cross(z,u),z),1)
def position(n):return np.array(native.bones[n].location)
def mapper(s,bones):
 i=88 if s>0 else 52
 frm=basis(position(i)-position(i-5),[s*.578,.816,0.])
 to=basis([s*.217,-.967,-.139],[s*.623,.238,-.785])
 R=to@frm.T;origin=np.array(bones[i][2])
 assert abs(np.linalg.det(R)-1)<1.e-6
 return lambda p:(p-position(i))@R.T+origin,R,origin
def weights(v):
 w=v.weight
 a=1 if w.type==0 else w.weights[0]
 return [(int(i),float(j)) for i,j in zip(w.bones,w.weights if w.type==2 else [a,1-a]) if j>1e-6 and i>=0]
def update_bones(bones,m):
 for s in (-1,1):
  b=88 if s>0 else 52; fn,R,O=mapper(s,bones)
  for i in range(b,b+23):
   p=fn(position(i)).tolist();bones[i]=(*bones[i][:2],p)
   if m:
    bone=m.bones[i];bone.location=p;src=native.bones[i]
    if src.localCoordinate:
     bone.localCoordinate.x_axis=(R@src.localCoordinate.x_axis).tolist()
     bone.localCoordinate.z_axis=(R@src.localCoordinate.z_axis).tolist()
    if not isinstance(src.displayConnection,int):bone.displayConnection=(R@src.displayConnection).tolist()
  if m:
   for i in (b-9,b-4):
    m.bones[i].axis=norm(np.subtract(bones[i+4][2],bones[i-1][2])).tolist()
def edges(f):
 E=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));e,i,c=np.unique(np.sort(E,axis=1),axis=0,return_index=True,return_counts=True)
 return E[i[c==1]]
def ring(e,p,O,L,H,V):
 D=collections.defaultdict(list)
 for a,b in e:D[a].append(b);D[b].append(a)
 assert D and all(len(v)==2 for v in D.values()),'open wrist'
 seq=[next(iter(D))]
 while len(seq)<len(D):
  nxt=next((j for j in D[seq[-1]] if j not in seq),None)
  if nxt is None:raise ValueError('split loop')
  seq.append(nxt)
 seq=np.array(seq);q=p[seq]-O
 phi=np.unwrap(np.arctan2(q@V,q@H))
 if phi[-1]<phi[0]:seq=seq[::-1];phi=phi[::-1]
 start=np.argmin(phi%(2*pi))
 seq=np.roll(seq,-start);phi=np.unwrap(np.roll(phi,-start));phi-=round(phi[0]/(2*pi))*2*pi
 phi=.45*phi+.55*np.arange(len(seq))*2*pi/len(seq)
 return seq,phi
def restore_hands(parts,bones,m):
 update_bones(bones,m)
 torso=parts[0];_,_,p,f,W,uv,n,K=torso
 # Cut away the overlapping, closed forearm cap. Bridge by indexed triangles.
 axis=norm(np.array([.402,-.888,-.224]));drop=np.zeros(len(p),bool)
 for s in (-1,1):
  fn,R,O=mapper(s,bones);L=axis*[s,1,1]
  drop|=(p[:,0]*s>2.82)&((p-O)@L>-.28)&(p[:,1]<14)
 ids,g=np.unique(f[~drop[f].any(1)],return_inverse=True)
 p=p[ids].copy();f=g.reshape(-1,3);W=[W[j] for j in ids];uv=uv[ids];n=n[ids];Et=edges(f)
 report={}
 for i in (13,14):
  q=part_indices(i);name=native.materials[i].name;parts[:]=[a for a in parts if a[0]!=name]
  for s in (-1,1):
   b=88 if s>0 else 52; fn,R,O=mapper(s,bones);L=axis*[s,1,1]
   H=norm(np.cross([0,0,1],L));V=np.cross(L,H)
   srcaxis=norm(position(b)-position(b-5));t=(P0-position(b))@srcaxis
   mask=(P0[:,0]*s>5.53)&(t>-.19)
   ids,g=np.unique(q[mask[q].all(1)],return_inverse=True);F=g.reshape(-1,3)
   orig=P0[ids];a=fn(orig);w=[weights(native.vertices[j]) for j in ids]
   tex=np.array([native.vertices[j].uv for j in ids])
   if i==14:
    parts.append((name+(' L' if s>0 else ' R'),'Nail',a,F,w,tex,calc_normal(a,F),{}));continue
   # Original PMX splits UVs. Weld identical wrist coordinates before stitching.
   _,unique,remap=np.unique(np.round(orig,6),axis=0,return_index=True,return_inverse=True)
   a=a[unique];orig=orig[unique];w=[w[j] for j in unique];tex=tex[unique];F=remap[F]
   F=F[(np.diff(np.sort(F,axis=1),axis=1)>0).all(1)]
   T=t[ids][unique]
   E=edges(F);E=E[(T[E]<.10).all(1)]
   A=Et[(p[Et[:,0],0]*s>2.95)&(p[Et[:,0],1]<13.7)]
   J,aj=ring(A,p,O,L,H,V);I,ai=ring(E,a,O,L,H,V)
   # Attach at a pair of coaxial wrist rings, preserving the palm and all fingers.
   p[J]=O-.311*L+.224*np.cos(aj)[:,None]*H+.245*np.sin(aj)[:,None]*V
   a[I]=O-.132*L+.195*np.cos(ai)[:,None]*H+.232*np.sin(ai)[:,None]*V
   t0=(a-O)@L
   for k in np.where(T<.19)[0]:
    u=sm(-.258,.188,t0[k]);w[k]=[(b-5,1-u),(b,u)]
   for k in np.where((p[:,0]*s>3)&(p[:,1]>12.62)&(p[:,1]<13.61))[0]:
    if (p[k]-O)@L<-.256:W[k]=[(b-5,1.)]
   I=I+len(p);offset=len(p);p=np.vstack([p,a]);W+=w;uv=np.vstack([uv,tex]);n=np.vstack([n,calc_normal(a,F)])
   # Walk both loops once. Face winding is set from the radial direction.
   jj=ii=0;bridge=[]
   while jj<len(J) or ii<len(I):
    j=J[jj%len(J)];k=I[ii%len(I)]
    if ii==len(I) or (jj<len(J) and aj[(jj+1)%len(J)]+2*pi*((jj+1)//len(J))<ai[(ii+1)%len(I)]+2*pi*((ii+1)//len(I))):
     jj+=1;l=J[jj%len(J)]
    else:ii+=1;l=I[ii%len(I)]
    d=p[j]-O;rad=d-L*(L@d)
    bridge.append([j,k,l] if np.dot(np.cross(p[k]-p[j],p[l]-p[j]),rad)>0 else [j,l,k])
   f=np.vstack((f,F+offset,np.asarray(bridge)))
   # Laplacian relaxation confined to the joining edge only.
   adj=collections.defaultdict(set)
   for row in np.vstack([f[np.isin(f,J).any(1)],f[np.isin(f,I).any(1)]]):
    for j in row:adj[j].update(row)
   for _ in range(3):
    loc=np.r_[I,J];p[loc]=.69*p[loc]+.31*np.array([p[list(adj[k])].mean(0) for k in loc])
   finger=T>.20
   error=float(np.linalg.norm(p[offset:][finger]-fn(orig[finger]),axis=1).max())
   assert error<1e-6
   B=edges(f);assert not np.isin(B,np.r_[I,J]).any()
   report['left' if s>0 else 'right']=dict(rigidDeviation=error,unchangedPalmAndFingerVertices=int(finger.sum()),stitchTriangles=len(bridge),openWristEdges=0)
   nn=calc_normal(p,f);use=(p[:,0]*s>2.985)&(p[:,1]<13.47)
   n[use]=nn[use]
 parts[0]=('Torso','Skin',p,f,W,uv,n,K)
 return report
def restore_mouth(parts):
 report={}
 for i in (0,2,7,8,9):
  name=native.materials[i].name
  _,_,p,f,w,uv,n,K=next(a for a in parts if a[0]==name)
  ids=np.unique(part_indices(i));raw=P0[ids];assert len(p)==len(ids)
  assert np.max(abs(uv-np.array([native.vertices[j].uv for j in ids])))<1.e-6
  x,y,z=raw.T
  fade=(sm(.398,.198,abs(x))*sm(.233,.087,abs(y-20.172))*sm(-.033,-.222,z)) if i==0 else np.ones(len(x))
  if i==7:fade*=sm(20.54,20.35,y)
  fade=fade[:,None]
  scale=1.16
  def fit(a):return (a-[0,20.166,-.4])*scale+[0,19.789,-1.365]
  # Apply the original PMX speech deltas in the very same local frame as the lip line.
  mp={int(v):j for j,v in enumerate(ids)}
  for mo in native.morphs:
   if mo.name not in K:continue
   key,D=K[mo.name];d=np.zeros_like(raw)
   for v in mo.offsets:
    if v.index in mp:d[mp[v.index]]=v.offset
   D[:]=mix(D,d[key]*scale,fade[key])
  p[:]=mix(p,fit(raw),fade)
  nn=calc_normal(p,f)
  if (n*nn).sum()<0:nn*=-1
  n[:]=norm(mix(n,nn,fade*.74))
  if i==2:
   # Preserve the opening rim. The four separate internal oral surfaces must
   # clear the narrower chin and nasal base, including during vowel articulation.
   from scipy.sparse import coo_matrix
   from scipy.sparse.csgraph import connected_components
   E=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
   count,labels=connected_components(coo_matrix((np.ones(len(E)),E.T),shape=(len(p),len(p))),directed=False)
   assert count==5
   p[labels!=labels[0],2]+=.107
  if i==8:report=dict(nativeWidth=float(np.ptp(x)),width=float(np.ptp(p[:,0])),uniformScale=scale,maxError=float(np.linalg.norm(p-fit(raw),axis=1).max()),morphs=list(K))
 return report
def build(which):
 parts,bones=pickle.load(open(v3/'work'/which,'rb'));m=pickle.load(open(v3/'work/finalrig.pkl','rb')) if which=='look.dat' else None
 stats=restore_hands(parts,bones,m);stats['mouth']=restore_mouth(parts)
 if m:
  dump(m,'finalrig.pkl');(work/'v4-bones.json').write_text(json.dumps(bones,ensure_ascii=False),'utf8')
  (rev/'geometry.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),'utf8')
 dump((parts,bones),'restored.dat' if m else which)
 print(stats)
if __name__=='__main__':
 for which in ['refined.dat','look.dat']:build(which)
