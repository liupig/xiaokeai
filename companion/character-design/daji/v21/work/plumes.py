# Raised silver guard hair on the rolled lips. Centre spines follow the cup, never the camera.
for k in (-1,1):
 for j in range(4):
  u=np.linspace(.069+.042*j,.996-.048*j,19)
  band=k*((.854-.044*j)+.046*np.sin(u*6.7+j*.53))
  p=surf(u,band,extra=(.035+.008*j)*np.sin(pi*u))
  r=(1 if k<0 else .73)*(1-.165*j)
  tuftmesh('卷边',p,np.array([.002,.092,.101,.076,.057,.034,.001])*r,.56,'FrostMantle',N=44,S=13,roll=.186*s*k)
 for j in range(6):
  u=np.linspace(.15+.036*j,.97-.051*j,19)
  b=k*(.922-.033*j+.031*np.cos(6*u+j))
  p=surf(u,b,extra=.056*np.sin(pi*u))
  tuftmesh('边缘细绒',p,[.0008,.013,.015,.006,.0003],.66,'FrostMantle',N=31,S=6,roll=.27*s)
# Counterpoint strand, tapering to blue. Split tips follow the same arc as the main ear.
for j in range(3):
 u=j/2
 p=local([(1.228,22.108,.173),(1.422+.039*u,22.258,.105),(1.522+.048*u,22.493,.006),(1.598+.062*u,22.747-.093*u,-.102),(1.659+.053*u,23.051-.178*u,-.223)])
 tuftmesh('副耳锋',p,np.array([.012,.081,.062,.027,.0007])*(1-.27*j),.56,'FrostMantle',[.66,.544,.379,.24,.091],N=29,S=11,roll=.43*s)
for j in range(4):
 u=j/3
 t=np.linspace(.315,.995-.043*u,17)
 p=surf(t,-.81+.19*u+.059*np.sin(6*t+j),extra=.021*np.sin(t*pi))
 tuftmesh('尾锋',p,[.001,.032,.022,.011,.00034],.54,'FrostMantle',N=34,S=8,roll=-.3*s)
# Velvet streaks on the back. Roots stay within the temple hair.
for j in range(13):
 b=-.87+j*.145;u=np.linspace(.035+.071*rng.random(),.55+.35*rng.random(),17)
 q=surf(u,b+.069*np.sin(u*6+j*.93),True,-.018*np.sin(pi*u))
 tuftmesh('背绒',q,[.001,.046,.041,.019,.0005],.49,'FrostMantle',N=28,S=9,roll=s*rng.uniform(-.45,.45),normal=[-.41*s,0,.91])
# Shorter silky undercoat in the socket. A fan of irregular cream-white tips breaks the lower contour.
for j in range(9):
 u=j/8;h=.108*sin(j*3.9)+.035*s*cos(j*2.4)
 q=local([(.724+.34*u,21.475,-.147+.087*u),(.805+.38*u,21.69,-.344+.168*u),(.932+.392*u,21.892,-.385+.201*u),(1.034+.379*u,22.079+h,-.298+.176*u),(1.096+.374*u,22.309+h-.178*u,-.193+.132*u)])
 tuftmesh('根绒',q,[.021,.114,.118,.067,.0007],.69,'OpalFleece',[.86,.67,.505,.274,.075],.7,.38*s,N=23,S=11)
for j in range(12):
 u=j/11;v=rng.uniform(-.065,.064)
 q=local([(.812+.248*u,21.599+.11*u,-.262),(.959+.225*u,21.669+.153*u,-.422+.152*u),(1.117+.172*u,21.808+.225*u,-.43+.151*u),(1.217+.179*u,21.967+.25*u+v,-.361+.123*u),(1.184+.293*u,22.07+.27*u+v,-.325+.152*u)])
 tuftmesh('耳心飞白',q,[.005,.067,.081,.047,.001],.57,'OpalFleece',[.78,.578,.333,.161,.087],.68,.28*s,N=22,S=10)
for j in range(9):
 u=j/8;d=rng.uniform(-.072,.079)
 q=local([(.879+.119*u,21.669+.272*u,-.292),(1.032+.106*u,21.646+.266*u,-.459),(1.221+.062*u,21.66+.279*u,-.482+.046*u),(1.419+.051*u,21.766+.308*u+d,-.323+.096*u),(1.584+.08*cos(4.43*j),21.916+.367*u+d,-.168+.077*u)])
 tuftmesh('外翻绒',q,[.004,.053,.069,.032,.00054],.58,'OpalFleece',[.858,.624,.41,.247,.078],.84,.27*s,N=23,S=10)
for j in range(33):
 u=rng.random();h=rng.uniform(-.079,.062)
 q=local([(.912,21.628+.228*u,-.262),(1.04+.085*u,21.628+.235*u,-.416),(1.197+.029*u,21.683+.312*u+h,-.501+.054*u),(1.413+.064*u,21.809+.295*u+h,-.402+.057*u),(1.579+.11*sin(j*3.91),21.995+.383*u+h,-.249+.177*u)])
 tuftmesh('灵丝',q,[.0008,.009,.012 if j%3 else .019,.006,.00027],.58,'OpalFleece',[.59,.41,.29,.153,.094],.81,.45*s,N=19,S=6)
for j in range(10):
 u=j/9
 height=[.16,.238,.388,.208,.125,.243,.104,.341,.218,.152][j]+.019*s*cos(j*3.5)
 x=1.006+.354*u
 q=local([(.932,21.683,-.346),(.998+.094*u,21.868,-.47),(x-.072,22.029,-.457+.082*u),(x-.039+.046*sin(j*2),22.034+.66*height,-.398+.088*u),(x+.044*sin(4.6*j)+.076*u,22.07+height,-.299+.122*u)])
 tuftmesh('绒尖',q,[.005,.036,.049,.021,.00038],.56,'OpalFleece',[.74,.63,.331,.219,.073],.5,.34*s,N=22,S=8)
# Soft folds behind the main fan, visible through the side opening.
for j in range(9):
 u=j/8; d=.081*cos(3.3*j)+.03*s*sin(j*4.1)
 q=local([(.916,21.517,-.118+.23*u),(1.096,21.677,-.237+.244*u),(1.251,21.78,-.282+.359*u),(1.352-.029*u,21.91+d,-.236+.396*u),(1.395-.06*u+.025*cos(j*3),22.105+d-.06*u,-.126+.39*u)])
 tuftmesh('侧绒',q,[.006,.08,.094,.044,.00051],.59,'OpalFleece',[.851,.711,.553,.337,.122],.61,s*.39,N=23,S=11,normal=[s*.97,0,-.24])
