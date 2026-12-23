# Radial pleats and curved lapis facing. The two colours and the lower band
# share border samples, including the otherwise hidden underarm turn.
c='05 Swim·'
for side,j in [(-1,190),(1,205)]:
 old=np.concatenate((a[j][2].reshape(42,5,3),a[j+1][2].reshape(42,45,3)[:,1:]),axis=1)
 t,u=mat(65,81)
 # Reparameterize along the seam; the satin gathers into the halter.
 bound=.082+.066*np.sin(pi*t)**.94-.022*t
 cols=np.where(u<=.2,bound*u/.2,bound+(1-bound)*(u-.2)/.8)
 Q=patch(gaussian_filter(old,(.65,.62,0)),t,cols)
 Q[:,:,0]*=side
 d=unit(np.cross(np.gradient(Q,axis=0),np.gradient(Q,axis=1)))
 if np.mean(d[:20,5,2])>0:d=-d
 d=unit(gaussian_filter(d,(1.4,2.1,0)))
 z=u-.2
 drift=z-.28*t+.081*np.sin(t*pi*1.5+z*5)
 folds=(.029*np.sin(20*drift+1.6)+.014*np.sin(45*drift+1.1))*sm(.0,.16,z)*sm(.87,.34,z)*sm(1,.76,t)*sm(0,.084,t)
 folds+=.019*np.cos(27*t-10*z)*sm(.03,.14,z)*sm(.58,.17,t)*sm(.0,.12,t)
 folds+=.019*np.sin(44*u+3*t)*sm(.22,.88,t)*sm(1,.956,t)*sm(0,.26,u)
 Q+=d*(.027+folds)[...,None]
 Q[:,:,0]*=side;d[:,:,0]*=side
 Q[:,0,0]*=sm(-.012,.063,t[:,0]);Q[0,0,0]=0
 # More satin than binding; a fine topstitch on the inside of the facing.
 for matname,sl,name in [('Indigo',slice(0,17),'Lapis facing'),('Satin',slice(16,None),'Scallop silk')]:
  P=Q[:,sl];surface(c+name,matname,P,21,orient=d[:,sl])
 for index,w,k in [(0,.019,'Gold'),(16,.019,'Gold'),(19,.006,'Thread'),(-1,.015,'Gold')]:
  outline(c+'Rolled neckline',Q[:,index]+d[:,index]*.006,21,w,k)
 for ind in (3,14):
  outline(c+'Saddle stitch',Q[:,ind]+d[:,ind]*.005,21,[.001,.004,.004,.001],'Thread',5)
 # Sculpted fan fold lines run into the clasp without crossing the neckline.
 for i in range(2):
  ts=np.linspace(.031,.98,57);us=.214+(.165+.21*i)*np.sin(ts*pi)**.73+.088*ts
  project(c+'Pearl soutache','Silk',Q,ts,us,[.001,.011,.014,.006,.001],21,.006*patch(d,ts,us))
 # Close the underside as one swept sheet and return it into the back strap.
 low=a[j+12][2].reshape(9,52,3)[0];b=np.linspace(0,1,81);t0,u0=mat(15,81)
 L=CS(np.linspace(0,1,52),low,axis=0)(b)
 L[:,1]+=.195*np.sin(b*pi/2)**1.44+.064*np.sin(b*pi)
 L[:,2]-=.035*(1-b)
 seam=Q[0].copy()
 # Match stretch by azimuth, not the old uneven point spacing.
 ang=np.arctan2(abs(seam[:,0]),-seam[:,2]);ll=np.arctan2(abs(L[:,0]),-L[:,2])
 L=np.stack([np.interp(ang,ll,ax) for ax in L.T],1)
 L+=sm(1.02,1.63,ang)[:,None]*(seam[-1]-L[-1]-[0,.032,0])
 L=gaussian_filter1d(L,2.75,axis=0,mode='nearest');L[0,0]=0
 L[:,1]+=sm(.64,1.34,abs(L[:,0]))*.041+.067*sm(.628,.0,abs(L[:,0]))
 L[:,2]-=.085*sm(1.5,.98,abs(L[:,0]))
 L[:,0]+=side*.069*sm(.45,1.12,abs(L[:,0]))*sm(1.52,1.27,abs(L[:,0]))
 L[:,0]+=side*.044*sm(.37,1.26,abs(L[:,0]))*sm(1.555,1.438,abs(L[:,0]))
 L[:,2]-=.057*sm(1.47,.76,abs(L[:,0]))
 G=lerp(L[None],seam[None],t0);G[:,:,2]-=.072*np.sin(t0*pi)*np.cos(u0*pi/2)
 G[:,:,1]-=.07*np.sin(t0*pi)*np.sin(pi*u0)
 surface(c+'Folded basque','Satin',G,torso,orient=[0,-1,-.1])
 ridge=np.array([[0,16.339,-1.74],[.4,16.23,-1.907],[.763,16.178,-1.972],[1.02,16.135,-1.62],[1.22,16.112,-1.01],[1.442,16.12,-.511],[1.53,16.161,-.094],[1.536,16.19,.124]])*[side,1,1]
 lip=spline(ridge,81)
 lip=patch(lip[:,None,:],np.clip(np.interp(ang,np.arctan2(abs(lip[:,0]),-lip[:,2]),np.linspace(0,1,len(lip))),0,1),np.zeros(81))
 surface(c+'Satin return','Satin',lerp(seam,lip,np.linspace(0,1,8)[:,None]),21,orient=[side,-1,-.2])
 outline(c+'Underbust welt',lip,21,.022)
 outline(c+'Bias hem',G[0],torso,.021)
 outline(c+'Bias thread',G[2],torso,.0065,'Thread',5)
 band=a[j+9][2].reshape(7,54,3).copy()
 band[:,:14]=lerp(band[:,:14],np.linspace(L[-1],Q[8,-1],7)[:,None,:],sm(1,0,np.linspace(0,1,14))[None])
 surface(c+'Wing','Satin',band,21,orient=[0,0,1])
 course(c+'Wing piping',band,21,.016)
# The central panel and side insert meet without a second layer of coplanar faces.
def brief(back,t,u):
 t,u=np.broadcast_arrays(t,u)
 b=.025+.121*(1-t)**1.6
 # Ease into the leg opening, creating a rounded turn onto a real crotch panel.
 phi=b+(pi/2-b)*u
 k=u+.123*np.sin(pi*u)
 low=11.25+1.68*(np.sin(.5*pi*k)**.84) if not back else 11.31+1.62*np.sin(.5*pi*k)**1.18
 high=(12.766+.811*np.sin(pi/2*u)**1.46 if not back else 12.94+.637*np.sin(pi/2*u)**1.61)
 y=mix(low,high,t)
 y+=.054*np.sin(pi*t)*(1-u)
 P=hip(pi-phi if back else phi,y,.051+.014*np.cos(np.pi*2*t)**4)
 P[...,2]+=(-1 if back else 1)*sm(12.38,11.23,y)*sm(1.26,.20,P[...,0])*(.17 if back else .206)
 P[...,2]+=(1 if not back else -1)*.043*np.exp(-(y-11.24)/.126)*sm(1.07,.35,P[...,0])
 return P
bottom=[]
for back in [False,True]:
 t,h=mat(49,89)
 # One easing boundary curves from the front waist to the top of each leg.
 edge=.56-.265*t**1.05-.044*np.sin(t*pi)
 u=np.where(h<.5,h*2*edge,edge+2*(h-.5)*(1-edge))
 P=brief(back,t,u)
 # Use an even central bridge along bottom t=0, narrowing towards the waist.
 tmid,umid=mat(49,15);C=np.repeat(P[:,0:1],15,1);C[:,:,0]*=umid
 C[:,:,2]+=(-1 if not back else 1)*.013*(1-umid**2)*(1-tmid)
 C[:,:,1]-=.069*(1-umid**2)*(1-tmid)**2
 for panel in (C,P):
  x,y=panel[...,0],panel[...,1]
  zfit=(1.581-.181*(y-12.02)**2-.138*np.exp(-(y-11.22)/.165) if back else -1.185+.073*(y-12.08)**2+.121*np.exp(-(y-11.22)/.183))
  panel[...,2]=mix(panel[...,2],zfit,sm(1.12,.30,x))
  if back:panel[...,2]+=.048*sm(12.89,12.06,y)*sm(1.76,.96,x)
 bottom.append(np.concatenate((C[0,:0:-1]*[-1,1,1],C[0]),axis=0))
 for side in [-1,1]:
  Q=P*[side,1,1];Q0=C*[side,1,1];normal=[side*.1,0,1 if back else -1]
  R=np.concatenate((Q0[:,:-1],Q[:,:45]),axis=1)
  surface(c+'Midnight blue','Indigo',R,hw,uv=vec(.5+.47*R[:,:,0]/2.19,.15+.75*(R[:,:,1]-11.13)/2.46),orient=normal)
  sidepanel=Q[:,44:]
  surface(c+'Ivory hip','Satin',sidepanel,hw,orient=[side,0,0])
  outline(c+'Princess line',sidepanel[:,0],hw,.018)
  outline(c+'Shadow line',sidepanel[:,2],hw,.006,'Thread',5)
  E=np.concatenate([Q0[-1,:-1],Q[-1]])
  outline(c+'High waist',E,hw,.021)
  outline(c+'Leg opening',Q[0],hw,.018)
  # Bias-cut turn-in. Round the fabric around the upper thigh instead of
  # leaving a single-sided plate and an open dark wedge when seen obliquely.
  e=Q[0,:24]
  zdir=-1 if back else 1
  rate=sm(1.15,.28,abs(e[:,0]))
  depth=(.025+(.207 if back else .253)*rate)
  tt,uu=mat(9,len(e))
  border=e[None]+vec(side*(.025*np.sin(tt*pi*.86)+.062*tt**2)*rate,-tt*rate*.068,zdir*tt*depth)
  surface(c+'Turned lining','Indigo',border,hw,uv=vec(.38+uu*.22,.21+tt*.18),orient=[side,-.47,0])
  outline(c+'Leg stitch',Q[2],hw,[.001,.006,.007,.007,.005],'Thread',5)
  # Embroidered double scroll with a lotus leaf on the ivory insert.
  def emb(points,width):
   bow(sidepanel,c+'Gilt seafoam','Gold',hw,points,width,np.array([.007*side,0,.006*(1 if back else -1)]),37)
  emb([(.017,.25),(.13,.51),(.37,.77),(.6,.68),(.63,.36),(.45,.28),(.376,.49),(.473,.585),(.518,.491)],[.002,.012,.013,.009,.003])
  emb([(.164,.5),(.325,.19),(.56,.165),(.79,.34),(.98,.78)],[.001,.01,.012,.003])
  emb([(.25,.63),(.157,.73),(.106,.87),(.249,.787),(.32,.681)],[.002,.011,.007,.002])
  emb([(.55,.17),(.7,.165),(.83,.095),(.77,.21),(.68,.24)],[.002,.009,.012,.002])
  ts=np.linspace(0,1,57)
  project(c+'Folded waistband','Gold',R,.82+.136*ts**1.42,ts,[.016,.014,.01,.004],hw,[0,0,.006*(1 if back else -1)])
T,U=mat(39,29);G=lerp(bottom[0][None],bottom[1][None],T)
G[:,:,2]=lerp(bottom[0][None],bottom[1][None],.19*T+.81*sm(0,1,T))[:,:,2];G[:,:,1]-=(.196+.052*(2*U-1)**2)*np.sin(T*pi)**.668;G[:,:,0]*=1-.565*np.sin(T*pi)**.63
surface(c+'Seated lining','Indigo',G,hw,uv=vec(.5+.47*G[:,:,0]/2.19,.15+.75*(G[:,:,1]-11.13)/2.46),orient=[0,-1,0])
for i in [0,-1]:
 g=G[:,i];r=np.linspace(0,1,len(g))
 tube(c+'Leg return','Gold',g,[.017,.006,.004,.006,.017],hw,S=6)
 for back in (False,True):
  sign=-1 if i==0 else 1
  zdir=-1 if back else 1
  E=g[::-1][:15] if back else g[:15]
  tt,uu=mat(9,len(E))
  depth=.025+(.207 if back else .253)
  wgt=sm(.97,0,uu)
  A=E[None]+vec(sign*(.025*np.sin(tt*pi*.86)+.062*tt**2)*wgt,-tt*wgt*.068,zdir*tt*wgt*depth)
  surface(c+'Lining return','Indigo',A,hw,uv=vec(.38+.122*uu,.21+.18*tt),orient=[sign,-.47,0])
