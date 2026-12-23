# Front / back bias wraps and waterfall edges
anchor=np.array([-1.379,13.218,-1.194])
for s in [1,-1]:
 u,t=np.meshgrid(np.linspace(0,1,74),np.linspace(0,1,23))
 a=-1.019+u*2.609 if s==1 else -1.019-u*3.721
 y=13.213-.529*np.sin(u*pi)+.041*u
 q=wrap(a,y,.16);q+=((anchor-q[0,0])[None,None,:])*sm(.174,0,u)[:,:,None]
 q[:,:,1]-=.24*u+t*(.971+.221*np.sin(u*pi))*u
 q[:,:,0]+=(.46*t*u+.079*np.sin(4*pi*t)*u)*np.sin(a)
 q[:,:,2]+=(.787*t*u+.082*np.sin(4*pi*t+u)*u+.192*u)*(-np.cos(a))
 if s==-1:q[:,:,2]+=.217*t*np.sin(u*pi)
 band('07 Veil·Bias','Chiffon',q,17,True,.012)
 tube('07 Veil·Bias glint','Thread',q[3],.008,17,S=5)
for s in [-1,1]:
 for j in [0,1]:
  u,t=np.meshgrid(np.linspace(0,1,33),np.linspace(0,1,62));ang=(u-.5)*2.74
  h=13.162 if s<0 else 12.983
  stretch=(3.8+6.498*u+.69*np.sin(3*pi*u+j*.88))*(.79 if j==1 else 1)
  Y=h-t*stretch-.21*j*t
  X=(2.255+.317*t+.224*np.sin(9*t+j+.51)+.268*ang**2*t+.157*np.sin(4*pi*u+t*4)-.459*(1-u)*t)*s
  Z=ang*(1.037-.139*t)+.51*t+.24*np.cos(t*7+u*9)+.59*j
  if s<0:
   f=sm(0,.219,t)
   X=mix(anchor[0]-.19*u,X,f);Z=mix(anchor[2]+.087*u,Z,f)
  else:
   X=mix(1.99+.087*u,X,sm(0,.18,t));Z=mix(ang*.476,Z,sm(0,.22,t))
  Q=np.stack([X,Y,Z],2)
  R=chain('水绡'+('左' if s>0 else '右')+str(j)+'-',17,Q[::12,26])
  weights=[bind(max(0,(v-.081))*1.14,[17]+R) for v in t[:,0]]
  panel('07 Veil·Fall','Chiffon',Q,weights)
  for i in (0,-1):tube('07 Veil·Edge','Gold',Q[:,i],.013,weights,S=6)
  tube('07 Veil·Hem','Gold',Q[-1],.013,R[-1])
  tube('07 Veil·Embroidery','Thread',Q[-3],.01,weights[-3][0][0])
  for v in range(5,31,5):
   a=np.linspace(0,2*pi,20)
   U=np.rint(v+2*np.sin(a)).astype(int);V=np.rint(56+3*np.cos(a)).astype(int)
   tube('07 Veil·Vine','Thread',Q[V,U],.012,R[-1],S=5)
flower(anchor-[0,0,.165],.27,17,'Hip',5)
drop(anchor-[0,.343,.208],.081,17)
for i in range(2):
 chainline([anchor-[.107,.062,.131],[-1.851,12.849-i*.23,-1.421],[-2.172,12.668-.28*i,-1.073],[-2.31,12.739-.185*i,-.286],[-2.15,12.951,.401]],23,.052,17)
t,u=np.meshgrid(np.linspace(0,1,31),np.linspace(-1,1,11),indexing='ij')
Q=np.stack([anchor[0]-.528*t+.164*u,anchor[1]-t*(1.124+.151*u),-1.324-.173*np.sin(t*2.5)-.041*np.cos(u*pi)],2)
panel('07 Veil·Tab','Satin',Q,17)
for i in (0,-1):tube('07 Veil·Tab border','Gold',Q[:,i],.016,17)
