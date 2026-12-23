C=[[0,13.091,.864],[-1.266,12.986,2.323],[-2.916,12.612,3.773],[-4.317,11.615,4.485],[-5.172,10.076,4.865],[-5.056,8.591,4.726],[-4.221,7.536,4.281],[-3.834,6.377,3.503],[-4.113,5.587,3.156],[-4.827,5.437,2.953],[-5.349,5.844,2.882]]
TT=spline(C,81);R=chain('雪尾-',17,TT[::10]);ids=[17]+R
def tailweights(t):return [bind(u,ids) for u in t]
q,u,v,r,d=tube('08 Tail·Core','Fur',TT,[.337,.794,1.179,1.407,1.503,1.402,1.066,.721,.382,.153,.009],tailweights(np.linspace(0,1,81)),S=38,flute=.023)
for j in range(326):
 a=j*2.39996;x=rng.uniform(.079,.932);l=rng.uniform(.132,.289);h=min(x+l,.999)
 t=np.linspace(x,h,16);g=np.linspace(0,1,len(t))
 angle=a+.34*np.sin(3.3*t)+g*rng.uniform(-.159,.16)
 pick=lambda ary:np.array([np.interp(t,np.linspace(0,1,len(ary)),z) for z in ary.T]).T
 Q=pick(q);U=pick(u);V=pick(v);rad=np.interp(t,np.linspace(0,1,len(r)),r)
 Dr=U*np.sin(angle[:,None])+V*np.cos(angle[:,None])
 size=rng.uniform(.073,.185)*min(1,rad[6]);H=rad*(.885+.154*g**.76)+g**3*rng.uniform(.035,.222)*(1-t**6)
 P=Q+Dr*H[:,None];tube('08 Tail·Plume','Fur',P,[.013,size,size*.78,.001],tailweights(t),depth=[.01,size*.618,.02,.001],axis=Dr[0],S=7,texture=(x,h))
 if j%3==0:tube('08 Tail·Silk','Fur',P+Dr*size*.56,[.003,.012,.007,.001],tailweights(t),S=4,texture=(x,h))
ring('08 Tail·Ring','Gold',(-4.497,5.258,3.012),(.087,.113),.025,R[-1])
drop((-4.497,4.962,3.012),.122,R[-1])
