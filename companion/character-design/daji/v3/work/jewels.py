N='06 Jewels·'
def flower(c,r,w,label='Plum',count=5):
 c=np.array(c)
 for j in range(count):
  a=j*2*pi/count
  x=np.array([sin(a),cos(a),0]);y=np.array([cos(a),-sin(a),0])
  p=c+x*r*.557
  gem(N+label,'Pearl',p,(r*.243,r*.437,r*.151),w,-a)
  t=np.linspace(0,2*pi,23)
  curve=p+r*(x[None]*.435*np.cos(t)[:,None]+y[None]*(.253*np.sin(t)*(1+.164*np.cos(t)))[:,None]);curve[:,2]-=.058*r
  tube(N+label,'Gold',curve,.058*r,w,S=6)
  gem(N+label,'Gold',c+x*r*.31-[0,0,r*.138],.078*r,w,S=8,H=6)
 gem(N+label,'Gold',c-[0,0,r*.112],.261*r,w);gem(N+label,'Pearl',c-[0,0,r*.288],.179*r,w)
def drop(c,r,w,k='Pearl'):
 x,y,z=c;gem(N+'Drop',k,c,(r,r*1.517,r*.817),w,pear=.37,S=16,H=13)
 ring(N+'Bail','Gold',(x,y+r*1.762,z),(r*.34,r*.43),r*.105,w)
 gem(N+'Cap','Gold',(x,y+r*1.279,z),(r*.457,.315*r,.385*r),w)
def chainline(P,count,r,w,gold=False):
 q=spline(P,count)
 tube(N+'Trace','Gold',q,r*.174,w,S=5)
 for j,p in enumerate(q):
  gem(N+'Link','Gold' if gold or j%4==0 else 'Pearl',p,r*(.78 if j%4==0 else 1),w,S=9,H=6)
for s in (-1,1):
 flower((s*.986,18.085,-1.371),.121,21,'Halter',4)
 c=[s*1.079,20.101,-.247]
 line(N+'Hook','Gold',[(s*.964,20.151,-.049),(s*1.035,20.19,-.177),c],.015,23)
 flower(c,.076,23,'Earring')
 ring(N+'Setting','Gold',[c[0],19.994,c[2]],(.061,.086),.011,23)
 gem(N+'Moonstone','Pearl',[c[0],19.993,c[2]],.057,23)
 chainline([[c[0],19.919,c[2]],[c[0],19.809,c[2]]],3,.034,23)
 drop([c[0],19.708,c[2]],.062,23)
flower((0,19.071,-.48),.078,22,'Collar',4)
# curved crescent rim and aquamarine
a=np.linspace(.936,5.39,51)
c=np.stack([.235*np.cos(a)+.013,16.414+.236*np.sin(a),-2.265-.119*np.sin(a)],1)
tube(N+'Crescent','Gold',c,[.003,.059,.084,.061,.003],21,depth=[.004,.057,.071,.06,.003],axis=(0,0,1),S=16)
tube(N+'Crescent filigree','Thread',c-[0,0,.065],[.002,.011,.015,.01,.001],21)
for j in range(11,40,4):gem(N+'Grain','Pearl',c[j]-[0,0,.069],.026,21)
for s in (-1,1):line(N+'Bridge','Gold',[(s*.21,16.374,-1.51),(s*.147,16.38,-1.879),(-.176,16.362,-2.145)],.033,21)
line(N+'Join','Gold',[(-.106,16.185,-2.177),(-.038,16.12,-2.051),(0,16.067,-1.994)],.024,21)
drop([0,15.841,-1.992],.116,21,'Jade')
a=np.linspace(0,2*pi,34);tube(N+'Drop rim','Gold',np.stack([.122*np.sin(a)*(1-.34*np.cos(a)),15.841+.182*np.cos(a),a*0-1.992],1),.017,21)
gem(N+'Back clasp','Gold',(0,16.462,1.118),(.142,.086,.05),21)
# hair pin and hanging pearls
first_pin=len(parts)
C=np.array([1.013,21.471,-1.196])
flower(C,.24,23,'Hairpin',6)
line(N+'Pin','Gold',[(.644,21.329,-.625),C,(1.93,21.706,-.665)],.021,23)
for s in [-1,1]:
 line(N+'Branch','Gold',[C,(1.379,21.47+s*.095,-.816),(1.57,21.61,-.737),(1.724,21.623+s*.131,-.704),(1.937,21.706,-.665)],.018,23)
for x,y,z,h in [(1.103,21.341,-1.189,.636),(1.26,21.43,-1.067,.847),(1.762,21.57,-.679,.441)]:
 line(N+'Suspension','Gold',[(x-.067,y+.101,z+.052),(x,y+.047,z),(x,y,z)],.012,23,L=8)
 chainline([(x,y,z),(x,y-h,z)],max(6,int(14*h)),.029,23,True)
 for u in [.36,.742]:gem(N+'Pin pearl','Pearl',(x,y-h*u,z),.04,23)
 drop((x,y-h-.087,z),.046,23)
for row in parts[first_pin:]:
 row[2][:]+=np.array([.258,-.082,.18])
# wrist and fitted cuff
A=np.linspace(0,2*pi,61);t=np.linspace(-1,1,9)[:,None]
def cuff(a,t):
 return np.stack(np.broadcast_arrays(3.491-.061*t+.272*np.sin(a),13.044+.162*t+.111*np.sin(a),-.072+.039*t+.33*np.cos(a)),axis=-1)
band(N+'Cuff','Gold',cuff(A,t),83)
surface(N+'Inlay','Satin',cuff(A,t*.681)+np.stack([.006*np.sin(A),A*0,.008*np.cos(A)],1),83,orient=cuff(A,t)-[3.491,13.044,-.072])
tube(N+'Chasing','Gold',cuff(A,np.sin(9*A)*.36)+np.stack([.01*np.sin(A),A*0,.02*np.cos(A)],1),.014,83)
flower((3.494,13.04,-.441),.128,83,'Wrist',6)
q=oval([1.404,1.401,.322],(.36,.492),'xz',43);q[:,1]+=.041*np.sin(np.linspace(0,4*pi,len(q)))
chainline(q,41,.037,213,True)
for j in [10,15,21,27,32]:drop(q[j]-[0,.124,0],.058,213)
