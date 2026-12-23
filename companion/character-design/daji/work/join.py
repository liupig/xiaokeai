from scipy.sparse import coo_matrix
def joinlegs():
 A=parts[0];B=next(o for o in parts if o[0]=='Down_Skin');parts.remove(B)
 # weld coincident positions along the old UV seam before connecting
 def trim(part,up):
  name,k,p,f,W,uv,n,_=part
  take=p[f,1].min(1)>10.798 if up else p[f,1].max(1)<10.652
  ids,ix=np.unique(f[take].flatten(),return_inverse=True)
  _,keep,merge=np.unique(p[ids].round(5),axis=0,return_index=True,return_inverse=True)
  ids=ids[keep];f=merge[ix].reshape(-1,3);p=p[ids].astype(float)
  E=np.concatenate([f[:,[i,(i+1)%3]] for i in range(3)])
  e,c=np.unique(np.sort(E,1),axis=0,return_counts=True)
  e=e[(c==1)&(abs(p[e[:,0],1]-10.71)<.82)]
  rings=[]
  for s in (-1,1):
   edges=e[p[e[:,0],0]*s>0]
   D={}
   for a,b in edges:D.setdefault(a,[]).append(b);D.setdefault(b,[]).append(a)
   ring=[next(iter(D))]
   while True:
    cand=[v for v in D[ring[-1]] if v not in ring]
    if not cand:break
    ring.append(cand[0])
   print('ring',s,len(ring),len(edges))
   r=np.array(ring);p[r,1]=10.855 if up else 10.475
   phi=np.unwrap(np.arctan2(p[r,2]-.06,p[r,0]-s*1.066))
   if phi[-1]<phi[0]:r=r[::-1];phi=-phi[::-1]*-1
   r=np.roll(r,-np.argmin(phi%(2*pi)))
   rings.append(r)
  return p,f,[W[i] for i in ids],uv[ids],n[ids],rings
 p,f,W,uv,n,R=trim(A,True);q,g,U,v,h,S=trim(B,False)
 off=len(p);p=np.vstack((p,q));W+=U;uv=np.vstack((uv,v));n=np.vstack((n,h))
 F=[]
 for s,r,t in zip([-1,1],R,S):
  t+=off
  for a in (r,t):
   theta=np.unwrap(np.arctan2(p[a,2]-.06,p[a,0]-s*1.066))
   theta=.74*theta+.26*np.linspace(0,2*pi,len(a),endpoint=False)
   p[a,0]=s*1.066+np.cos(theta)*(.96+.094*(p[a,1]-10.65))
   p[a,2]=.055+np.sin(theta)*(1.075+.126*(p[a,1]-10.65))
   for j in a:W[j]=[(211 if s==1 else 207,1.)]
  i=j=0
  while i<len(r) or j<len(t):
   a=r[i%len(r)];b=t[j%len(t)]
   if j==len(t) or (i<len(r) and np.linalg.norm(p[r[(i+1)%len(r)]]-p[b])<np.linalg.norm(p[t[(j+1)%len(t)]]-p[a])):
    i+=1;c=r[i%len(r)]
   else:j+=1;c=t[j%len(t)]
   F.append((a,c,b))
 f=np.vstack((f,g+off,F));mask=(p[:,1]>9.75)&(p[:,1]<11.42)&(abs(p[:,0])<2.21)
 for s in (-1,1):
  j=np.where(mask&(p[:,0]*s>0))[0];x,y,z=p[j].T
  a=np.arctan2((z-.055)/1.075,(x-s*1.066)/.96)
  u=sm(9.75,10.4,y)*sm(11.42,10.98,y)
  p[j,0]=mix(x,s*1.066+np.cos(a)*(.96+.094*(y-10.65)),u)
  p[j,2]=mix(z,.055+np.sin(a)*(1.075+.126*(y-10.65)),u)
  n[j]=np.stack([np.cos(a),-.103*np.ones_like(a),np.sin(a)*.9],1)
  for i in j:W[i]=[(211 if s==1 else 207,1.)]
 parts[0]=('Torso','Skin',p,f,W,uv,n,{})
joinlegs()
for name,k,p,f,W,uv,n,K in parts:
 if name in ['Torso','Up_Skin']:
  for i in np.where((abs(p[:,0])>3.12)&(p[:,1]>12.31)&(p[:,1]<13.47))[0]:
   j=36 if p[i,0]>0 else 0;W[i]=blend(p[i,1],[(12.52,j+52),(13.12,j+47)])
