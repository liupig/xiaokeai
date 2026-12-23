# A two-ended wrap. Both branches use the same hip hull as the sewn briefs.
v='07 Veil·'
def wrap(t,u,back=False):
 # t=0 upper rolled edge, t=1 hem; u=0 knot, u=1 right hip
 A=(-.701+u*2.2718) if not back else (-.701-u*(1.5*pi-.701))
 y=13.165-.23*u-.303*np.sin(pi*u)
 if back:y=13.165-.23*u-.196*np.sin(pi*u)-.154*np.sin(2*pi*u)
 width=.103+.765*sm(-.03,.856,u)
 if back:width=.103+.765*sm(-.04,.44,u)
 y-=width*t
 r=.153+.057*np.sin(pi*t)+.048*np.cos(5*pi*t+.94*np.sin(u*5))*np.sin(pi*t)
 r+=.045*np.cos(9*pi*t-2.06*u)*np.sin(t*pi)*sm(.96,.26,u)
 r+=.038*np.sin(u*pi)
 P=hip(A,y,r)
 return lerp(P,np.array([-1.525,13.175,-1.377]),sm(.147,0,u)*.95)
for back in [False,True]:
 t,u=mat(35,147 if back else 99);Q=wrap(t,u,back)
 surface(v+'Cross wrap','Chiffon',Q,hw,uv=vec(t,u*.53),orient=Q*[1,0,1])
 for j in [0,-1]:outline(v+'Rolled edge',Q[j],hw,.0125)
 outline(v+'Hairline',Q[-3],hw,.0048,'Silk',5)
 for frac in [.19,.39,.70]:
  u1=np.linspace(.004,.942,83)
  outline(v+'Crest',wrap(frac+.057*np.sin(pi*u1*2),u1,back),hw,[.001,.009,.006,.004,.001],'Silk',5)
# Chain motion is continuous at the support. The top edge follows the weight of
# the sarong. Lower panels move with the original four five-link silk chains.
def chainW(bid,t,pt):
 bw=dict(hw(*pt))
 amount=sm(.038,.227,t)
 D={i:weight*(1-amount) for i,weight in bw.items()}
 for i,weight in bind(t*1.216,[bid+j for j in range(5)]):D[i]=D.get(i,0)+weight*amount
 return [(i,w) for i,w in D.items() if w>1e-6]
def cascade(s,rear):
 # top edge across the relevant arc of the wrap
 t,u=mat(105,43);left=s==-1
 if not rear and left:top=wrap(1,u[0]*.2168,True)
 if rear and left:top=wrap(1,.2168+u[0]*.214,True)
 if not rear and not left:top=wrap(1,.64+.36*u[0])
 if rear and not left:top=wrap(1,1-.219*u[0],True)
 # diagonal tips, return folds and bias-cut curves
 ph=1.23 if rear else 0.;lag=.087 if left else -.045
 d=t*2*pi;free=sm(0,.28,t)
 f=d*1.715+ph+.98*u+lag
 width=.14+.92*np.sin(t*pi)**.48
 fall=7.385 if rear else 9.685
 end=2.775 if not rear else 5.205
 end+=.39*(1 if left else 0)+.14*np.sin(3.2*u)
 y=top[None,:,1]*(1-t)+(end+1.74*(1-u)**1.46)*t
 y+=.265*np.sin(f+u*2.6)*np.sin(pi*t)
 sway=.302*np.sin(f-.78)+.127*np.sin(2*f-.14)
 ruffle=.174*np.sin(3.8*pi*u-.92*f)+.063*np.sin(6.4*pi*u-f)
 center=2.789+.642*t+.091*(1 if not rear else -1)
 x=center+width*((u-.47)*1.62+ruffle)+sway
 z=.04+.838*t+.384*np.cos(f+.38)+width*(1.67*(u-.4)+.208*np.cos(u*3.8*pi-.85*f))
 if rear:z+=1.037;x-=.065
 z+=.259*np.sin(pi*t)
 # unwrap along a locally expanded envelope while still near the thigh
 theta=np.arctan2(top[:,0]/2.33,-(top[:,2]-.15)/1.36)
 start=hip(theta[None,:],np.maximum(y,10.98),.236+.335*sm(0,.24,t)+.081*np.sin(u*8)*sm(0,.18,t))
 start+=((top-start[0])[None])*(1-sm(0,.145,t))[...,None]
 Q=lerp(start,vec(s*x,y,z),sm(.022,.326,t))
 Q[:,:,1]=y
 # prevent the forward fold passing through the near leg
 Z=Q[:,:,2]
 clearance=2.47-.37*sm(11.4,8.15,y)-.28*sm(7.9,5.,y)-.579*(Z-.11)**2
 add=sm(.018,.137,t)*np.maximum(clearance+.068-abs(Q[:,:,0]),0)
 Q[:,:,0]+=s*gaussian_filter(add,(1.25,.85))
 Q[0]=top
 return Q,t,u
for s in [-1,1]:
 for rear in [False,True]:
  Q,t,u=cascade(s,rear)
  start=(217 if s==-1 else 227)+(5 if rear else 0)
  def weights(ts,L):return [chainW(start,r,p) for r,p in zip(ts.ravel(),L.reshape(-1,3))]
  surface(v+'Tide fall','Chiffon',Q,weights(t,Q),uv=vec(u,t),orient=[s,0,-.38])
  def embroidery(ty,ux,r=.007,mat='Thread',name='Serif',S=5):
   ty,ux=np.broadcast_arrays(ty,ux);L=patch(Q,ty,ux)
   tube(v+name,mat,L,r,weights(ty,L),S=S)
  ts=np.linspace(0,1,154);uu=np.linspace(0,1,63)
  for edge in [0,1]:
   embroidery(ts,edge,.0123,'Gold','Rolled train',7)
   embroidery(ts,.033 if edge==0 else .967,[.003,.005,.006,.004],'Silk','Bound chiffon')
  embroidery(1,uu,.013,'Gold','Point')
  # A narrow vine border; open negative space between curling leaves.
  for edge in [0,1]:
   if rear and edge==0:continue
   shift=.019*edge+.035*rear
   for j in range(4):
    base=.122+j*.199+shift
    def folio(points,rad,material='Thread'):
     p=spline(np.array(points),29)
     embroidery(base+.191*p[:,1],(1-p[:,0]) if edge else p[:,0],rad,material,'Wave brocade')
    folio([(.045,.016),(.083,.19),(.184,.41),(.152,.66),(.076,.776),(.048,.98)],[.002,.009,.009,.004])
    folio([(.078,.177),(.108,.345),(.082,.461),(.054,.53),(.057,.351),(.078,.177)],[.002,.009,.007,.005,.001])
    folio([(.176,.422),(.228,.51),(.239,.651),(.195,.572),(.18,.47)],[.002,.008,.007,.004])
    folio([(.092,.744),(.174,.703),(.198,.801),(.138,.825),(.134,.775)],[.002,.01,.009,.003],'Gold')
    # A four-point pearl glint between scrolls.
    x=.109 if not edge else .891;y=base+.112
    for dx,dy in ((.033,0),(0,.013)):
     embroidery(np.linspace(y-dy,y+dy,9),np.linspace(x-dx,x+dx,9),[.001,.013,.001],'Silk','Inlaid star')
  for k in [.245,.637]:
   tx=np.linspace(.12,.936,110)
   embroidery(tx,k+.045*np.sin(tx*11),[.001,.006,.004,.001],'Silk','Fold glint')
# Double silk streamer pinned under the knot, with a mitred point.
t,u=mat(48,15)
for side in [-1,1]:
 X=-1.524-(.55+.192*side)*t+.28*(u-.5)*sm(.0,.18,t)
 Y=13.19-t*(1.275-.294*side)+.161*(u-.5)*t
 Z=-1.413-.045*np.sin(t*pi*.85)+.082*side+.079*np.cos(u*pi)*t+.185*t*t
 Q=vec(X,Y,Z)
 surface(v+'Ribbon','Satin',Q,17,orient=[0,0,-1])
 for j in [0,-1]:outline(v+'Gold ribbon edge',Q[:,j],17,.011)
 outline(v+'Gold ribbon edge',Q[-1],17,.012)
 for row in [.21,.49]:
  for sign in [-1,1]:
   h=np.linspace(0,1,39);project(v+'Stitched petal','Gold',Q,row+h*.338,.5+sign*.293*np.sin(pi*h),[.002,.009,.004],17,[0,0,-.006])
