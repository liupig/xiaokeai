# diffusion along connected edges at the deltoid, preserving the armpit gap
from scipy.sparse import coo_matrix
_,_,x,f,W,_,_,_=parts[0]
E=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
A=coo_matrix((np.ones(len(E)),E.T),shape=(len(x),len(x))).tocsr()
A=A+A.T;N=np.maximum(A.sum(1).A,1)
mask=(x[:,1]>16.14)&(abs(x[:,0])>1.046)&(x[:,1]<18.84)
for s,j in [(1,78),(-1,42)]:
 h=(mask&(x[:,0]*s>0))
 v=np.array([sum(w for k,w in row if k==j) for row in W])
 for i in range(44): v[h]=.32*v[h]+.68*(A@v)[h]/N[h,0]
 for i in np.where(h)[0]:W[i]=[(j,v[i]),(21,1-v[i])]
hairchains={}
for s in (-1,1):
 hairchains[s]=chain('银发'+('左' if s==1 else '右')+'-',23,[(s*.79,20.16,.928),(s*.85,19.053,1.238),(s*.96,17.918,1.56),(s*1.05,16.79,1.634),(s*1.153,15.65,1.592),(s*1.21,14.61,1.42)])
for name,k,p,f,W,uv,n,K in parts:
 if name.startswith(('03 Hair·Cascade','03 Hair·Nape wave')):
  ids=[23]+hairchains[1 if p[:,0].mean()>0 else -1]
  for j,v in enumerate((20.37-p[:,1])/4.72):W[j]=bind(v,ids)
 if name=='Torso':
  # retain soft anatomical gradients at the upper leg junction
  nn=calc_normal(p,f);w=(sm(9.52,10.22,p[:,1])*sm(11.57,11.02,p[:,1])*(abs(p[:,0])<2.26))[:,None]
  n[:]=unit(mix(nn,n,w))
 if name.startswith('07 Veil·Vine') or name.startswith('07 Veil·Hem') or name.startswith('07 Veil·Embroidery'):
  pass
# Bind all embroidery to exact incident silk vertices
from scipy.spatial import cKDTree
for name,k,p,f,W,uv,n,K in parts:
 if name=='07 Veil·Fall':tree=cKDTree(p);ww=W
 if name in ('07 Veil·Vine','07 Veil·Hem','07 Veil·Embroidery'):
  W[:]=[ww[i] for i in tree.query(p)[1]]
def rigid(name,bone,p,moving,size):
 r=pmx.Rigid();r.name=r.name_e=name;r.bone=bone;r.location=list(p);r.rotation=[0.]*3;r.type=0;r.size=[size,0.,0.];r.mode=int(moving);r.collision_group_number=14;r.collision_group_mask=0;r.mass=.115 if moving else 0.;r.velocity_attenuation=.94;r.rotation_attenuation=.966;r.friction=.31;r.bounce=0.;m.rigids.append(r);return len(m.rigids)-1
for i,b in enumerate(m.bones):
 if not b.name.startswith(('银发','水绡')):continue
 a=np.array(b.location);end=a+np.array(b.displayConnection)
 if b.parent in [17,23]:prev=rigid(b.name+' base',b.parent,a,False,.071)
 cur=rigid(b.name,i,(a+end)/2,True,.12)
 j=pmx.Joint();j.name=j.name_e=b.name;j.src_rigid=prev;j.dest_rigid=cur;j.location=a.tolist();j.minimum_location=j.maximum_location=j.rotation=j.spring_constant=[0.]*3
 lim=.013 if b.name.startswith('水绡') else .073
 j.minimum_rotation=[-lim]*3;j.maximum_rotation=[lim]*3;j.spring_rotation_constant=[2.23]*3;m.joints.append(j);prev=cur
