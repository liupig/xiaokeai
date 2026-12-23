j='06 Jewels·'
def floret(c,r,b,count=4,slant=0,tilt=0,heart='Pearl',tip=.077):
 # Set each petal into a shared backing. Local z is the ornament normal.
 c=np.array(c);ey=np.array([0,1,0]);ex=np.array([cos(tilt),0,sin(tilt)]);ez=np.cross(ex,ey)
 for i in range(count):
  alp=(i/count)*pi*2+slant
  d=cos(alp)*ey+sin(alp)*ex;w=cos(alp)*ex-sin(alp)*ey
  t,u=mat(17,11);a1=pi*(u-.5)
  A=(.084+.886*t);R=(.309 if count==4 else .247)*(np.sin(pi*t)**.55)*(.688+.593*t)
  x=R*np.sin(a1);z=-.154*np.cos(a1)*np.sin(t*pi)**.61-.073*t+.047*np.sin(2*t*pi)
  Q=c+r*(A[...,None]*d+x[...,None]*w+z[...,None]*ez)
  surface(j+'Nacre inlay','Pearl',Q,b,orient=-ez)
  tube(j+'Cloisonné','Gold',np.r_[Q[:,0],Q[-2::-1,-1]],r*tip,b,S=7)
  outline(j+'Vein',Q[2:13,4]-r*.018*ez,b,[.002,r*.028,.001],'Thread',5)
  gem(j+'Bead','Gold',c+.326*r*d-.22*r*ez,r*.071,b,S=8,H=6)
 gem(j+'Basket','Gold',c-ez*r*.158,(r*.286,r*.286,r*.14),b,tilt=-tilt)
 gem(j+'Heart',heart,c-ez*r*.267,(r*.207,r*.207,r*.142),b,tilt=-tilt)
def dew(C,h,b):
 C=np.asarray(C);p=np.linspace(0,2*pi,49);x=h*.63*np.sin(p)*(1-.316*np.cos(p))
 P=vec(x,h*np.cos(p),0)+C
 tube(j+'Drop bezel','Gold',P,h*.089,b,S=8)
 gem(j+'Blue topaz','Topaz',C+[0,0,-.001],(h*.574,h*.954,h*.447),b,S=20,H=14,pear=.315)
 for u,f in [(-.214,.31),(.306,-.36)]:
  gem(j+'Cabochon glint','Pearl',C+h*np.array([u,f,-.39]),(h*.047,h*(.15 if u<0 else .06),h*.029),b,-.28,S=8,H=6)
 ring(j+'Bail', 'Gold',C+[0,h*1.138,0],(h*.16,h*.225),h*.062,b)
 gem(j+'Seat','Gold',C+[0,h,0],(h*.136,h*.084,h*.126),b)
# Profile of two intersecting circles. A fluted bevel returns the tips to
# the backing, enclosing the hidden clasp and its recessed dark-blue inset.
def moon():
 t,u=mat(82,19)
 def profile(t,u,lift=0):
  a1=mix(.947,2*pi-.947,t)
  a2=mix(1.335,2*pi-1.335,t)
  x=mix(.316*np.cos(a1),.124+.264*np.cos(a2),u)+.036
  y=mix(.316*np.sin(a1),.264*np.sin(a2),u)
  z=-2.394-y*.36-.038*np.sin(pi*t)*np.sin(pi*u)-lift
  return vec(x,16.472+y,z)
 P=profile(t,u);F=P+[0,0,.087]
 surface(j+'Crescent','Gold',P,21,orient=[0,0,-1])
 surface(j+'Crescent back','Gold',F,21,orient=[0,0,1])
 for i in [0,-1]:
  surface(j+'Moon edge','Gold',np.stack([P[:,i],F[:,i]]),21,orient=[1 if i else -1,0,0])
  outline(j+'Bevel',P[:,i],21,[.004,.016,.018,.016,.004])
 q=np.linspace(.085,.915,79)
 outline(j+'Incised moon',profile(q,.485+.172*np.sin(q*6*pi),.005),21,[.002,.009,.008,.002],'Thread')
 for x in [.27,.405,.542,.681]:
  line(j+'Leaf','Thread',profile(np.linspace(x-.05,x+.044,9),np.linspace(.24,.73,9),.007),[.001,.011,.001],21,10,5)
 for q in [.223,.354,.498,.642,.775]:
  gem(j+'Moon pearl','Pearl',profile(q,.446,.009),.023 if q==.498 else .016,21,S=10,H=7)
 for s in [-1,1]:
  line(j+'Hook','Gold',[[-.19,16.373,-2.32],[-.147,16.303,-2.163],[s*.096,16.292,-1.841],[s*.16,16.356,-1.736]],.027,21)
 # A faceted star sits in the open part of the crescent.
 for axis in [[1,0,0],[0,1,-.31]]:
  q=np.array([.055,16.494,-2.402]);d=np.array(axis)
  line(j+'Venus','Gold',[q-.083*d,q,q+.083*d],[.002,.025,.002],21,13,6)
 line(j+'Star hanger','Gold',[[-.14,16.52,-2.354],[.047,16.49,-2.39]],[.012,.007],21,9,6)
 gem(j+'Venus stone','Pearl',[.055,16.494,-2.437],.025,21)
 line(j+'Pendant joint','Gold',[[.008,16.163,-2.278],[0,16.102,-2.237],[0,16.063,-2.167]],.019,21,12)
 dew([0,15.832,-2.167],.207,21)
moon()
for s in [-1,1]:
 floret([s*.998,18.08,-1.426],.141,21,4,.65,-s*.205)
# A mirrored scroll from the choker plaque to the nape, in the cloth's own UVs.
P=a[243][2].reshape(13,84,3);mid=P[6,41:43].mean(0)
for side in [-1,1]:
 for i in range(4):
  r=np.linspace(0,1,43);u=.5+side*(.025+i*.112+.112*r)
  z=.5+.201*np.sin(2*pi*r-1.4)
  project(j+'Collar wave','Gold',P,z,u,[.003,.0085,.0085,.003],22,[side*.004,0,-.003])
  for x0,vdir in [(0.,1),(.49,-1)]:
   f=np.linspace(0,1,25);u=.5+side*(.025+i*.112+.112*(x0+.42*f))
   z=.5+vdir*(-.191*np.cos(.84*pi*f)+.226*np.sin(pi*f))
   project(j+'Collar vine','Gold',P,z,u,[.001,.0055,.006,.001],22,[side*.004,0,-.003])
floret(mid+[0,.003,-.023],.104,22,4,.0,0,'Topaz')
for r in [.093]:
 P=vec([0,r*.83,0,-r*.83,0],[r,0,-r*1.41,0,r],0)+mid+[0,.0,-.03]
 outline(j+'Collar medallion',P,22,.0075)
# Filigree hairpin, bracelet, pearl settings and tail bell.
floret([1.534,21.411,-.496],.152,23,5,.31,-.37,'Pearl')
line(j+'Sprig','Gold',[[1.50,21.42,-.506],[1.72,21.61,-.38],[1.81,21.68,-.32],[1.965,21.624,-.208],[2.164,21.63,-.086]],[.019,.019,.014,.002],23,30,6)
for x,y,z,rot in [(1.657,21.549,-.427,-.81),(1.79,21.627,-.325,-1.57)]:
 gem(j+'Bud','Pearl',[x,y,z],(.043,.118,.042),23,rot,S=12,H=8,pear=.29)
for i in (394,412,425,280,321):
 pos=a[i][2].mean(0);gem(j+'Pinpoint','Topaz',pos+[0,0,-.033],.027,23,S=9,H=7)
for i in (285,326,396,414,427,497,500,503,506,509,1421):
 pos=a[i][2].mean(0);extent=np.ptp(a[i][2],axis=0)
 k=23 if i<497 else 213 if i<510 else 244
 if i==1421:
  line(j+'Bell hinge','Gold',[a[1420][2].mean(0),a[1422][2].mean(0)],.016,k,9)
 gem(j+'Pearl finial','Gold',pos-[0,.442*extent[1],0],.104*extent[1],k,S=9,H=7)
 ring(j+'Pearl mount','Gold',pos+[0,.265*extent[1],0],(.344*extent[0],.344*extent[2]),extent[1]*.036,k,'xz')
gem(j+'Bracelet stone','Topaz',[3.694,13.097,-.488],(.027,.037,.022),83,S=14,H=9)
for a1 in [460,466,472,478,484,490,496]:
 pos=a[a1][2].mean(0)
 gem(j+'Anklet nacre','Pearl',pos,.041,213,S=10,H=7)
# Two independently strung festoons return to the back of the belt.
for chain in [0,1]:
 u=np.linspace(0,1,86);theta=-.703-1.228*u
 y=13.17-.18*u-(.583+.345*chain)*np.sin(pi*u)**.826
 Q=hip(theta,y,.336+.067*chain+.096*np.sin(pi*u))
 Q=lerp(Q,[-1.53,13.178,-1.554],sm(.172,0,u))
 Q=lerp(Q,wrap(.107,np.array([1.228/(1.5*pi-.701)]),True)[0],sm(.822,1,u))
 Q=spline(Q,119)
 outline(j+'Pearl string',Q,17,.012)
 if chain==0:
  gem(j+'Belt stud','Gold',Q[-1],.073,17,S=13,H=9)
  ring(j+'Chain return','Gold',Q[-1]+[-.045,.002,0],(.073,.077),.015,17,'yz')
 for i,p in enumerate(spline(Q,25+4*chain)):
  gem(j+'Festoon','Gold' if i%4==0 else 'Pearl',p,.041 if i%4==0 else .056,17,S=10,H=7)
floret([-1.528,13.181,-1.553],.352,17,4,.615,.19,'Pearl',.083)
line(j+'Waist clasp','Gold',[[-1.525,13.179,-1.562],[-1.519,12.951,-1.624],[-1.515,12.836,-1.694]],.024,17)
dew([-1.515,12.628,-1.696],.174,17)
