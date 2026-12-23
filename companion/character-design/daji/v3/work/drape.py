# Piecewise Catmull-Rom in the art camera's world units. Geometry is bound to the mannequin.
def atelier():
 collection=bpy.data.collections.new('09 Sunset | silks and wisps');sc.collection.children.link(collection)
 def path(P,count=72):
  a=np.array(P,float);a=np.vstack([2*a[0]-a[1],a,2*a[-1]-a[-2]])
  u=np.linspace(0,len(P)-1-.000001,count);i=np.floor(u).astype(int);t=(u-i)[:,None]
  p,q,r,s=[a[i+j] for j in range(4)]
  return q+.5*t*((r-p)+t*((2*p-5*q+4*r-s)+t*(3*q-3*r+s-p)))
 def muslin(name,m,P,index):
  a,b,_=P.shape;verts=P.reshape(-1,3)
  mesh=bpy.data.meshes.new(name)
  ob=obj(name,mesh,collection);ob.parent=rig
  inv=bone(index).bone.matrix_local@bone(index).matrix.inverted()
  coords=[inv@xyz(fromPixel(*v)) for v in verts]
  f=[(i,i+b,i+b+1,i+1) for i in range((a-1)*b) if (i+1)%b!=0]
  mesh.from_pydata(coords,[],f);mesh.update();mesh.materials.append(mats[m])
  mesh.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
  uv=mesh.uv_layers.new();U,V=np.meshgrid(np.linspace(0,1,b),np.linspace(1,0,a));tex=np.dstack([U,V]).reshape(-1,2)[np.array(f)]
  uv.data.foreach_set('uv',np.ascontiguousarray(tex,'f').ravel())
  g=ob.vertex_groups.new(name=bones[index][0]);g.add(list(range(len(verts))),1.,'REPLACE')
  ob.modifiers.new('Daji','ARMATURE').object=rig
  return ob
 def line3(name,P,rad,k,j=23):
  c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=.08/63;c.bevel_resolution=2;c.use_fill_caps=True
  ob=obj(name,c,collection);s=c.splines.new('POLY');s.points.add(len(P)-1)
  radii=np.broadcast_to(rad,(len(P),))
  for v,p,r in zip(s.points,P,radii):v.co=(*xyz(fromPixel(*p)),1);v.radius=float(r)
  c.materials.append(mats[k]);ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bones[j][0]
  ob.matrix_parent_inverse=(bone(j).matrix@Matrix.Translation((0,bone(j).length,0))).inverted()
 def sweep(P,w,mat,seed):
  C=path(P);x,y,z=C.T;t=np.linspace(0,1,len(C));r=np.sin(np.pi*t)**.72
  U=np.gradient(C[:,:2],axis=0);U/=np.linalg.norm(U,axis=1)[:,None];X,Y=U.T
  v=np.linspace(-1,1,13)[None,:];f=np.sin(t*5+seed)
  A=np.zeros((len(t),v.size,3))
  d=w*r[:,None]*v*(.592+.11*f[:,None])
  A[:,:,0]=x[:,None]-Y[:,None]*d;A[:,:,1]=y[:,None]+X[:,None]*d
  A[:,:,2]=z[:,None]+.013*(w*r[:,None])*(.48*v*v+.39*f[:,None]*v+.059*np.cos(10*v+t[:,None]*3))
  muslin('Loose lock',mat,A,23)
  for i in range(3):
   offset=(.48*(i-2)*w+np.sin(9*t+i+seed)*(.57+i*.21)+((3-i)*6.95*t**2))*r**.65
   Q=C.copy();Q[:,0]-=Y*offset;Q[:,1]+=X*offset;Q[:,2]-=.018
   line3('Gleam',Q,(.21+.188*(i%2))*r+.009,'Silk' if i%2 else 'Silver')
 locks=[
 ([(339,157,-.31),(316,227,-.27),(270,262,.47),(213,277,.55),(155,255,.84),(138,282,.99),(167,313,.81),(211,334,.67)],3.3,'Silver'),
 ([(334,200,-.28),(304,248,.19),(246,285,.64),(181,316,.92),(116,359,1),(112,407,1.07),(149,455,1.07),(208,477,.92),(270,454,1.)],10,'Hair'),
 ([(323,215,.24),(277,280,.43),(216,322,.46),(148,348,.23),(93,388,.71),(90,427,.92),(127,418,1.13)],3.7,'Hair'),
 ([(330,209,.22),(302,253,.4),(240,291,.74),(164,309,.85),(111,305,.98),(97,336,1.14),(124,360,1.05)],3.1,'Silver'),
 ([(333,183,-.93),(301,230,-1.2),(293,259,-1.33),(315,278,-1.52),(354,283,-1.66),(375,309,-1.95),(344,336,-2.17),(311,358,-2.08),(319,407,-2.01),(346,445,-1.92)],5.5,'Hair'),
 ([(347,193,-1.29),(350,247,-1.65),(372,282,-1.87),(364,315,-2.12),(326,346,-2.32),(289,389,-2.33),(299,430,-2.25)],3.3,'Silver'),
 ([(363,90,-1.48),(345,105,-1.53),(322,157,-1.4),(300,189,-1.4),(274,202,-1.08),(259,195,-.84),(262,182,-.8)],1.32,'Silver'),
 ([(372,84,-1.43),(381,112,-1.52),(380,140,-1.61),(394,166,-1.75),(410,176,-1.7)],2.4,'Silver'),
 ([(366,85,-1.51),(331,106,-1.55),(314,159,-1.54),(285,215,-1.45),(292,244,-1.39),(321,248,-1.3)],1.35,'Silver'),
 ([(388,86,-1.47),(422,99,-1.43),(456,136,-1.42),(478,150,-1.33),(499,143,-1.27)],2,'Silver'),
 ([(455,187,-.76),(464,229,-.71),(453,251,-.88),(464,286,-1.16),(493,314,-1.42)],2.65,'Silver')]
 locks.extend([
 ([(324,199,.52),(285,254,.59),(236,293,.55),(196,345,.63),(186,397,.49),(206,451,.58),(251,496,.756),(301,513,.897)],9.2,'Hair'),
 ([(328,184,.34),(269,254,.21),(224,307,.18),(164,348,.122),(142,403,.221),(168,468,.251),(216,492,.344),(243,478,.528)],5.8,'Hair'),
 ([(309,225,.35),(242,293,.45),(178,318,.294),(137,360,.189),(139,402,.213),(170,438,.134),(240,465,.325),(278,446,.54)],3.8,'Hair'),
 ([(310,244,.344),(255,290,.58),(182,333,.142),(118,354,.064),(86,387,.395),(93,423,.45),(130,431,.78)],1.4,'Silver'),
 ([(320,173,-.701),(304,230,-.65),(279,260,-.48),(236,269,-.742),(183,242,-.315),(157,248,-.155),(145,272,-.153),(161,298,-.172)],1.33,'Silver'),
 ([(321,173,-.637),(309,208,-.68),(288,248,-.784),(247,244,-.823),(212,216,-.945),(225,201,-.879)],.88,'Silver'),
 ([(319,167,-.821),(314,196,-.913),(341,238,-1.428),(369,267,-1.531),(367,304,-1.94),(337,334,-2.24),(308,351,-2.284),(311,381,-2.11)],2.4,'Silver')])
 for i,(p,w,k) in enumerate(locks):sweep(p,w,k,i)
 def shawl(j,A,B,amp):
  L=path(A,114);R=path(B,114);t=np.linspace(0,1,len(L))[:,None];u=np.linspace(0,1,36)[None,:]
  Q=L[:,None,:]*(1-u[:,:,None])+R[:,None,:]*u[:,:,None]
  waves=np.sin(16*u+6*t)*.54+np.sin(9*u-5*t)*.61
  Q[:,:,2]+=amp*(waves-.32)*t**.63;Q[:,:,1]+=6*np.cos(12*u-7*t)*t**.8
  muslin('Gauze | wind','Chiffon',Q,j)
  for h in (0,2,-1,-3):
   q=Q[:,h].copy();q[:,2]-=.019
   line3('Border',q,.56 if h in (0,-1) else .29,'Thread' if h in (-3,2) else 'Gold',j)
  for i in range(29,107,8):
   a=np.linspace(0,2*math.pi,26);U=31-1.61*(1-np.cos(a))+.94*np.sin(a);T=i+2.86*np.sin(a)-1.36*(1-np.cos(a))
   x=T.astype(int);y=U.astype(int);v=(T-x)[:,None];u1=(U-y)[:,None]
   q=(Q[x,y]*(1-v)+Q[x+1,y]*v)*(1-u1)+(Q[x,y+1]*(1-v)+Q[x+1,y+1]*v)*u1
   q[:,2]-=.025;line3('Petal',q,.46,'Thread',j)
 shawl(17,[(379,609,-2.04),(435,616,-2.08),(539,640,-1.84),(639,695,-1.41),(721,713,-1.1),(813,708,-.62)],[(379,611,-2.05),(452,659,-2.12),(539,708,-1.94),(641,742,-1.67),(731,779,-1.44),(818,794,-1.1)],.515)
 shawl(17,[(378,611,-2.11),(461,640,-2.12),(503,681,-1.78),(587,737,-1.06),(686,812,-.71),(828,841,-.63)],[(378,611,-2.12),(447,677,-2.2),(503,752,-1.83),(562,889,-1.28),(626,993,-.83),(772,1131,-.61)],.666)
 shawl(52,[(201,830,-2.21),(238,861,-2.12),(306,910,-2.21),(335,958,-2.24),(363,1043,-2.24),(405,1118,-2.03)],[(195,832,-2.13),(215,896,-2.17),(202,956,-2.17),(249,1010,-2.19),(287,1073,-2.14),(367,1145,-2.11)],.43)
