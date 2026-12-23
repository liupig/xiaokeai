# Radial pleats and curved lapis facing. The two colours and the lower band
# share border samples, including the otherwise hidden underarm turn.
c='05 Swim·'
for side,j in [(-1,190),(1,205)]:
 old=np.concatenate((a[j][2].reshape(42,5,3),a[j+1][2].reshape(42,45,3)[:,1:]),axis=1)
 t,u=mat(65,81)
 # Reparameterize along the seam; the satin gathers into the halter.
 # A narrow sliver of dark lining is visible between the pearl petals.
 bound=.016+.074*np.sin(np.pi*t)**1.41+.009*(1-t)
 cols=np.where(u<=.2,bound*u/.2,bound+(1-bound)*(u-.2)/.8)
 Q=patch(gaussian_filter(old,(1.12,.83,0)),t,cols)
 Q[:,:,0]*=side
 d=unit(np.cross(np.gradient(Q,axis=0),np.gradient(Q,axis=1)))
 if np.mean(d[:20,5,2])>0:d=-d
 d=unit(gaussian_filter(d,(1.65,2.4,0)))
 # Fair the neckline, then pull the silk in curved folds towards the brooch.
 Q[:,:,0]-=.058*np.sin(pi*t)**2*sm(.42,0,u)
 Q[:,:,2]-=.038*np.sin(pi*t)**2*sm(.42,0,u)
 Q[:,:,1]+=.043*np.sin(pi*u)*sm(.43,.0,t)
 z=np.clip((u-.2)/.8,0,1)
 pinch=np.sin(pi*t)**.65
 folds=.006*np.sin(41*z-3*t)*pinch*sm(0,.09,z)
 # Three diagonal pleats open from the clasp. Valley and crest on each side
 # have different widths so the fluted material catches light at a grazing angle.
 for rate,height,width in [(.155,.019,.067),(.418,.023,.09),(.816,.016,.104)]:
  ridge=rate*(1-np.exp(-3.23*z))+.086*z
  q=(t-ridge)/(width*(.39+.95*z))
  folds+=height*(np.exp(-q*q)-.48*np.exp(-((q+.94)*1.55)**2))*sm(0,.087,z)*sm(.66,.274,z)
 folds+=.016*np.sin(z*38-t*4)*sm(.46,.96,t)*sm(1,.947,t)*sm(0,.11,z)
 folds+=.023*np.sin(pi*np.clip(u/.2,0,1))*pinch
 Q+=d*(.034+folds)[...,None]
 Q[:,:,0]*=side;d[:,:,0]*=side
 Q[:,0,0]*=sm(-.012,.063,t[:,0]);Q[0,0,0]=0
 # Turn the lower edge into a single fair drape, using one seam for cup and band.
 x0=abs(Q[0,:,0]);z0=Q[0,:,2]
 xx=PC([-2.02,-1.87,-1.61,-1.19,-.72,-.45,-.1,.16],[.83,.939,1.096,1.219,1.36,1.446,1.532,1.558])(np.clip(z0,-2.02,.16))
 ex=mix(x0,xx,sm(.66,1.036,x0))
 ez=z0-.03*sm(.0,.52,x0)*sm(1.556,1.03,x0)
 ey=16.327-.218*np.sin(np.minimum(ex/1.255,1)*pi*.5)+.075*sm(1.,1.567,ex)
 offset=vec(ex*side,ey,ez)-Q[0]
 Q+=offset[None]*sm(.232,.0,t)[...,None]
 # Smoother fall-off of the raised fold near the side of the cup.
 Q+=((gaussian_filter(Q,(1.56,.91,0))-Q)*sm(.29,.48,u)[...,None]*sm(.78,.45,t)[...,None])
 Q+=((gaussian_filter(Q,(.84,1.03,0))-Q)*sm(.025,.19,u)[...,None]*sm(.99,.84,u)[...,None]*sm(.53,.09,t)[...,None])
 for matname,sl,name in [('Lapis',slice(0,17),'Lapis facing'),('Porcelain',slice(16,None),'Scallop silk')]:
  P=Q[:,sl];surface(c+name,matname,P,21,orient=d[:,sl])
 for index,wid,k in [(0,.014,'Gold'),(16,.017,'Gold'),(-1,.014,'Gold')]:
  outline(c+'Rolled neckline',Q[:,index]+d[:,index]*.005,21,wid,k)
 def selvedge(tq,uq,r,k):
  project(c+'Petal edge',k,Q,tq,uq,r,21,patch(d,tq,uq)*.008)
 # A tapered line of gold curves back into the white petal.
 ts=np.linspace(.012,.99,91)
 selvedge(ts,.2+.126*np.sin(ts*pi)**.85+.038*ts,[.002,.012,.012,.009,.002],'Gold')
 selvedge(ts,.2+.138*np.sin(ts*pi)**.85+.04*ts,[.001,.005,.005,.001],'Thread')
 # White bias fold flicks. Avoid another set of parallel gold stripes.
 for rate in [.155,.418]:
  zc=np.linspace(.021,.46,67)
  rt=rate*(1-np.exp(-3.23*zc))+.086*zc
  selvedge(rt,.2+.8*zc,[.001,.006,.004,.001],'Silk')
 # Close the underside as one swept sheet and return it into the back strap.
 low=a[j+12][2].reshape(9,52,3)[0];b=np.linspace(0,1,81);t0,u0=mat(15,81)
 L=CS(np.linspace(0,1,52),low,axis=0)(b)
 L[:,1]+=.065*np.sin(b*pi/2)**1.44+.052*np.sin(b*pi)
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
 # Limit the armhole return below the upper seam, so it cannot turn inside out.
 L[:,1]=np.minimum(L[:,1],seam[:,1]-.063)
 L[:,1]-=.044*sm(.98,1.38,abs(L[:,0]))
 G=lerp(L[None],seam[None],t0);G[:,:,2]-=.072*np.sin(t0*pi)*np.cos(u0*pi/2)
 G[:,:,1]-=.082*np.sin(t0*pi)*np.sin(pi*u0)
 # Sculpt a sweeping return band under the cups. Smooth the old square corners.
 G[:,:,2]-=.046*np.sin(2*pi*t0)*np.sin(pi*u0*1.03)
 G[:,:,0]+=side*.054*np.sin(t0*pi)*np.sin(pi*u0)
 G[:,:,1]+=.027*(1-t0)*sm(.79,1.47,abs(G[:,:,0]))
 G[0]=gaussian_filter1d(G[0],2.,axis=0,mode='nearest');G[0,0,0]=0
 L=G[0].copy()
 surface(c+'Folded basque','Plisse',G,torso,orient=[0,-1,-.1])
 outline(c+'Underbust welt',seam,21,[.013,.014,.012,.009,.011],'Gold')
 outline(c+'Bias hem',G[0],torso,.021)
 outline(c+'Bias thread',G[2],torso,.006,'Thread',5)
 uu=np.linspace(.038,.961,84)
 project(c+'Band crease','Silk',G,.794-.382*np.sin(uu*pi),uu,[.002,.011,.007,.001],torso,[0,-.01,-.004])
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
 low=11.25+1.757*(np.sin(.5*pi*k)**.845) if not back else 11.31+1.697*np.sin(.5*pi*k)**1.16
 high=(12.863+.799*np.sin(pi/2*u)**1.14 if not back else 13.012+.650*np.sin(pi/2*u)**1.35)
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
 edge=(.124+.27*t**1.39 if not back else .17+.247*t**1.48)+.057*np.sin(pi*t)-.009*np.sin(2*pi*t)
 u=np.where(h<.5,h*2*edge,edge+2*(h-.5)*(1-edge))
 P=brief(back,t,u)
 # Ease fine ripples from the upper hip down into the pearl side gore.
 gu=np.clip((h-.5)*2,0,1)
 gathers=(.024*np.sin(11*t-6*gu+.85)+.009*np.sin(24*t-8*gu))*sm(0,.136,gu)*sm(1,.73,gu)*np.sin(t*pi)**.55
 P+=unit(P*[1,0,1])*gathers[...,None]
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
  # Keep the grain parallel to each leg, with no dark seam on the centreline.
  ly,lx=mat(*R.shape[:2]);uv=vec(.5+.49*side*lx,ly)
  surface(c+'Midnight blue','Pelagic',R,hw,uv=uv,orient=normal)
  sidepanel=Q[:,44:]
  surface(c+'Ivory hip','Plisse',sidepanel,hw,orient=[side,0,0])
  outline(c+'Princess line',sidepanel[:,0],hw,.018)
  # A tapered facing follows the hip instead of a hard straight side stripe.
  tx=np.linspace(.008,.986,80)
  project(c+'Inset seam','Gold',sidepanel,tx,.024+.056*np.sin(tx*pi)**.87,[.002,.009,.011,.006,.001],hw)
  project(c+'Shell glint','Silk',sidepanel,tx,.034+.058*np.sin(tx*pi)**.87,[.001,.01,.009,.001],hw)
  E=np.concatenate([Q0[-1,:-1],Q[-1]])
  outline(c+'High waist',E,hw,.021)
  outline(c+'Leg opening',Q[0],hw,.018)
  # Bias-cut turn-in. Round the fabric around the upper thigh instead of
  # leaving a single-sided plate and an open dark wedge when seen obliquely.
  e=Q[0,:54]
  zdir=-1 if back else 1
  rate=sm(1.019,.32,abs(e[:,0]))
  depth=(.026+(.214 if back else .264)*rate)
  tt,uu=mat(9,len(e))
  border=e[None]+vec(side*(.022*np.sin(tt*pi*.86)+.052*tt**2)*rate,-tt*rate*.068,zdir*tt*depth)
  surface(c+'Turned lining','Indigo',border,hw,uv=vec(.38+uu*.22,.21+tt*.18),orient=[side,-.47,0])
  outline(c+'Leg stitch',Q[2],hw,[.001,.005,.006,.005,.004],'Thread',5)
  # Two long, opposed arcs of the overskirt-like fold open at the side.
  # The fine leaf detail stops before the waist brooch.
  def brocade(pts,wd,mt='Gold',count=51):
   path=spline(np.asarray(pts),count)
   project(c+'Pearl fern',mt,sidepanel,path[:,1],path[:,0],wd,hw,off=patch(unit(sidepanel*[1,0,1]),path[:,1],path[:,0])*.006)
  brocade([(.029,.045),(.121,.182),(.317,.251),(.577,.385),(.847,.675),(.977,.941)],[.001,.013,.012,.008,.002])
  brocade([(.074,.112),(.201,.198),(.415,.269),(.626,.377),(.79,.563)],[.002,.008,.006,.001],'Thread')
  brocade([(.1,.192),(.204,.295),(.264,.465),(.226,.658),(.145,.635),(.139,.481),(.179,.452),(.19,.525)],[.002,.012,.013,.009,.003])
  brocade([(.26,.45),(.333,.551),(.453,.619),(.413,.518),(.261,.45)],[.002,.01,.009,.001],'Thread')
  brocade([(.419,.336),(.501,.44),(.618,.495),(.55,.407),(.461,.362)],[.002,.01,.009,.001])
  brocade([(.281,.517),(.365,.695),(.565,.817),(.701,.793),(.752,.676),(.684,.633),(.635,.692),(.683,.727)],[.001,.009,.011,.007,.002])
  # Contrast fold at waist. The V follows the actual edge of the blue panel.
  T1,U1=mat(9,63)
  cut=.795+.197*U1**1.55
  A=patch(R,cut+(1-cut)*T1,U1)
  D=unit(A*[1,0,1])
  A+=D*(.007+.027*np.sin(pi*T1)*np.cos(.5*pi*U1))[...,None]
  surface(c+'Folded waistband','Lapis',A,hw,orient=normal)
  outline(c+'Fold line',A[0],hw,[.014,.012,.006,.002])
  outline(c+'Gilt lip',A[-1],hw,.012)
  if not back:
   # Sample the cloth by arc length in the frontal projection. This avoids
   # pinching the stitch as the panels change width.
   from scipy.interpolate import LinearNDInterpolator
   D=LinearNDInterpolator(np.c_[R[:,:,0].ravel()*side,R[:,:,1].ravel()],R[:,:,2].ravel())
   def inlay(x,y):
    zz=D(x,y)
    assert np.isfinite(zz).all()
    return vec(side*x,y,zz-.008)
   x=np.linspace(0,.926,68)
   y=12.207+.606*x**1.39
   outline(c+'Arc inlay',inlay(x,y),hw,[.009,.009,.008,.006,.001],'Gold',6)
   x=np.linspace(.374,.84,41);y=12.207+.606*x**1.39-.066*np.sin(pi*(x-.374)/.466)
   outline(c+'Arc echo',inlay(x,y),hw,[.001,.006,.004,.001],'Thread',5)
   for u0,r0 in zip([.12,.23,.362],[.014,.012,.009]):
    loc=inlay(u0,12.207+.606*u0**1.39)
    gem(c+'Seed pearl','Pearl',loc+[0,0,-.008],r0,hw,S=9,H=6)
   waisttip=inlay(0,12.205)
# Gold-set mother-of-pearl stud at the point of the waist.
for ax,rad in [([0,1,0],.098),([1,0,0],.088)]:
 delta=np.array(ax)*rad
 line(c+'V finial','Gold',[waisttip-delta,waisttip,waisttip+delta],[.001,.034,.001],hw,17,7)
gem(c+'V pearl','Pearl',waisttip+[0,0,-.016],(.034,.038,.025),hw)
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
  depth=.026+(.214 if back else .264)
  wgt=sm(.97,0,uu)
  A=E[None]+vec(sign*(.022*np.sin(tt*pi*.86)+.052*tt**2)*wgt,-tt*wgt*.068,zdir*tt*wgt*depth)
  surface(c+'Lining return','Indigo',A,hw,uv=vec(.38+.122*uu,.21+.18*tt),orient=[sign,-.47,0])
