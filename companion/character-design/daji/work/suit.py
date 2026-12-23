def wrap(a,y,gap=.04):
 a,y=np.broadcast_arrays(a,y);si=np.sin(a);co=-np.cos(a);lo=np.zeros_like(a);hi=lo+2.76
 for i in range(15):
  r=(hi+lo)/2;l=field(si*r,y,co*r,True)<0
  lo=np.where(l,r,lo);hi=np.where(l,hi,r)
 r=hi+gap
 return np.stack([r*si,y,r*co],-1)
def band(name,k,P,w,trim=True,width=.016):
 surface(name,k,P,w,orient=P*np.array([1,0,1]))
 if trim:
  for i in (0,-1):tube(name+' trim','Gold',P[i],width,w)
def panel(n,k,P,w):
 surface(n,k,P,w,orient=P*np.array([1,0,1]))
for s in [-1,1]:
 t,u=np.meshgrid(np.linspace(0,1,42),np.linspace(0,1,49),indexing='ij')
 inner=.004+.537*t**1.664
 outer=1.677-1.096*t**1.746
 a=s*mix(inner,outer,u)
 y=16.041+2.035*t+.269*(1-u)**3*(1-t)**2+.15*u**2*(1-t)
 folds=.021*np.sin((6*u+1.2*t)*pi)*np.sin(pi*t)**.65+.009*np.sin((13*u-1.7*t)*pi)
 P=wrap(a,y,.062+folds)
 n='05 Swim·Moon'
 panel(n+' sapphire','Indigo',P[:,:6],21);panel(n+' shell','Satin',P[:,5:],21)
 for j in (0,5,-1):tube(n+' piping','Gold',P[:,j],.016,21)
 for j in (0,):tube(n+' seam','Gold',P[j],.018,21)
 for i in range(2):tube(n+' darts','Satin',P[:,14+i*5],.01,21,S=5)
 p=P[-1,24]
 line(n+' halter','Gold',[p,[s*.754,18.33,-1.193],[s*.563,18.671,-.73],[s*.432,18.928,-.304],[s*.436,19.036,.28],[s*.29,19.045,.577],[0,19.057,.654]],.035,21)
 # back closure
 a,y=np.meshgrid(s*np.linspace(1.275,pi,54),np.linspace(0,1,7))
 h=16.128+.047*y+.296*(a*s-1.29)/1.86+.32*y*sm(2.23,1.32,abs(a))
 band(n+' wing','Satin',wrap(a,h,.064),21)
 # doubled underbust
 a,t=np.meshgrid(s*np.linspace(0,1.47,52),np.linspace(0,1,9))
 y=15.824+.18*abs(a)+.404*t*(1-abs(a)*.39)
 band(n+' band','Satin',wrap(a,y,.042+.015*t),21,True,.012)
# bottom: bias cut arched front and back
def hipw(x,y,z):
 t=sm(12.971,11.4,y)*sm(0,.69,abs(x));return [(17,1-t),(211 if x>0 else 207,t)]
for side in [1,-1]:
 u,t=np.meshgrid(np.linspace(-1,1,105),np.linspace(0,1,33))
 a=np.sign(u)*abs(u)**1.35*pi/2
 h=12.682+.828*np.sin(abs(a))**1.81 if side==1 else 12.968+.542*np.sin(abs(a))**1.82
 l=11.321+1.742*np.sin(abs(a))**.86 if side==1 else 11.326+1.737*np.sin(abs(a))**1.47
 y=mix(l,h,t)
 if side<0:a=pi-a
 P=wrap(a,y,.071)
 # tension spans the central seam
 from scipy.ndimage import gaussian_filter1d
 z=P[:,:,2]
 for i in range(2):z[:]=side*np.minimum(z*side,gaussian_filter1d(z*side,4,axis=1))
 band('05 Swim·Briefs','Indigo',P,hipw)
 for j in (1,-1):
  u,t=np.meshgrid(np.linspace(0,1,40),np.linspace(0,1,11))
  a=.663+u*.911
  h=12.682+.828*np.sin(a)**1.81 if side==1 else 12.968+.542*np.sin(a)**1.82
  l=11.321+1.742*np.sin(a)**.86 if side==1 else 11.326+1.737*np.sin(a)**1.47
  y=mix(h-.023,mix(h,l,sm(0,.66,u)),t)
  if side<0:a=pi-a
  band('05 Swim·Side silk','Satin',wrap(j*a,y,.096),hipw)
  line('05 Swim·Waist ties','Gold',wrap(j*a[0],h[0]+.019+.084*np.sin(u[0]*pi),.074),.021,17,36)
# bridge
t,u=np.meshgrid(np.linspace(0,1,38),np.linspace(-1,1,15),indexing='ij')
P=np.stack((u*(.169+.16*(2*t-1)**2),11.157+.53*(2*t-1)**2+.055*u*u,(2*t-1)*.791),2);surface('05 Swim·Gusset','Indigo',P,hipw,orient=[0,-1,0])
# fitted choker
a,t=np.meshgrid(np.linspace(-pi,pi,84),np.linspace(0,1,13))
y=19.085+.197*t-.093*np.exp(-(a/.54)**2)
collar=wrap(a,y,.037);band('06 Jewels·Choker','Satin',collar,22,True,.013)
tube('06 Jewels·Embroidery','Thread',wrap(a[0],y[6]+.039*np.sin(14*a[0]),.048),.009,22)
