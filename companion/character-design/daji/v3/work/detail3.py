# Surround the base of the ears with graduated guard hairs.
for s in (-1,1):
 i=next(i for i,b in enumerate(bones) if b[0]=='狐耳'+('左' if s>0 else '右'))
 for j in range(24):
  t=j/23;v=rng.uniform(-.062,.079)
  a=1.024+.154*t
  q=[(s*a,21.729+.216*t,-.548),(s*(a+.136),21.665+.327*t,-.563),(s*(a+.296+v),21.564+.413*t,-.481),(s*(a+.414+v),21.517+.642*t+.08*cos(j*2.2),-.373)]
  tube('04 Ears·Guard','Silver',q,[.033,.061,.031,.0008],i,depth=[.028,.047,.022,.001],L=11,S=6,axis=(0,0,1),texture=(.139,.804))
# overlapping loops, narrow flyaways with different arcs
for j in range(10):
 a=2*pi*j/10
 t=np.linspace(0,1,31);angle=a+1.17*t+.122*np.sin(t*7+j)
 r=(.74+.058*sin(j*1.67))*np.sin(t*pi)**.5
 P=np.stack([r*np.cos(angle),21.878+1.052*t+.084*np.sin(a*3+1.21)*np.sin(t*pi),.344+r*.806*np.sin(angle)],1)
 lock('Bun wisps',P,[.007,.051,.054,.023,.002],[.006,.041,.032,.026,.001],23,'Silver',1.126,(cos(a),0,sin(a)),3,28)
for j in range(21):
 a=(j+.12)/20*pi
 p=(.661*cos(a),22.145-.036*np.sin(a)+.021*sin(6*a),.306-.918*sin(a))
 gem('03 Hair·Tie stones','Azure' if j%3 else 'Pearl',p,(.065,.057,.074),23,S=12,H=8)
for s in (-1,1):
 for i in range(6):
  q=i/5
  P=[(s*(.061+q*.02),21.841,-1.11),(s*(.176+.157*q),22.031,-1.115+.24*q),(s*(.212+.294*q),22.158-.042*q,-.68+.176*q),(s*(.261+.187*q),22.144,-.362)]
  lock('Gather',P,[.019,.094,.121,.041],[.023,.083,.094,.016],23,'Silver',s*.216,(0,0,1),2,18)
