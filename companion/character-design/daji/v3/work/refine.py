# Sculpt face in rest coordinates and propagate the same map through mouth and eyelid blend shapes
def sculpt(p):
 x,y,z=p.T;a=abs(x);h=sm(20.432,19.501,y);front=sm(-.31,-1.065,z)
 v=np.exp(-((y-19.898)/.114)**2-(a/.314)**4)*front
 cheek=np.exp(-((y-20.242)/.31)**2-((a-.522)/.243)**2)*front
 jaw=sm(20.331,19.829,y)*sm(19.484,19.69,y)
 return np.stack([x*(1.+.217*v-.032*jaw+.021*cheek),y-.203*h+.046*v-.012*cheek,z-.047*cheek-.076*v-.099*np.exp(-((y-20.11)/.113)**2-(a/.096)**2)*front],1)
for name,k,p,f,W,uv,n,K in parts:
 if name.startswith(('Face_','Eye_','02 Face·','QingyiScalp')):
  Q=sculpt(p)
  for label,(ids,D) in K.items():D[:]=sculpt(p[ids]+D)-Q[ids]
  p[:]=Q
 if name=='Face_':
  nn=calc_normal(p,f)
  if np.mean((nn*n).sum(1))>0:n[:]=unit(.78*n+.22*nn)
 if name.startswith('04 Ears·'):
  x,y,z=p.T;u=sm(21.21,23.14,y);y-=.219*u;x+=np.sign(x)*.053*u
 if name.startswith('03 Hair·Fringe'):
  x,y,z=p.T
  x+=.192*sm(21.533,20.304,y)*np.exp(-(x/.49)**2)
  y+=.092*sm(21.05,20.42,y)
 if name.startswith(('03 Hair·Knot','03 Hair·Chignon')):
  p[:,1]+=.069;p[:,0]*=1.072
 if name.startswith('03 Hair·Cascade'):
  x,y,z=p.T;t=sm(20.4,14.9,y)
  x+=.266*t*np.sin(2.41*y+z*2.12);z+=.09*t*np.sin(2*y+1.7*x)
 if name=='Torso':
  # remove the center crease from rim lighting at the hips
  x,y,z=p.T;u=sm(11.42,11.92,y)*sm(13.73,12.56,y)*sm(.97,1.8,abs(x))
  x+=.058*np.sign(x)*u
  z+=.105*sm(.675,.09,abs(x))*sm(11.04,11.4,y)*sm(12.14,11.68,y)*sm(0,-.61,z)
 if name.startswith('08 Tail·'):
  x,y,z=p.T;t=sm(12.77,9.644,y)
  x+=.134*t*np.sin(1.8*y)
