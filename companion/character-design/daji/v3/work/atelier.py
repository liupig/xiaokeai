# Secondary strands and silversmithing. Rest pose shared by Blender and PMX.
for name,k,p,f,W,uv,n,K in parts:
 if name=='Torso':
  x,y,z=p.T
  for j in np.where((y>11.016)&(y<11.42)&(abs(x)<.691))[0]:
   t=float(sm(11.04,11.41,y[j]))*float(1-sm(0,.691,abs(x[j])))
   W[j]=[(17,t),(211 if x[j]>0 else 207,1-t)]
  z+=.078*np.exp(-(x/.075)**2-((y-14.25)/.128)**2)*sm(.2,-.71,z)
  nn=calc_normal(p,f);mask=(y>13.794)&(y<14.71)&(abs(x)<.38)&(z<-.45)
  if np.mean((nn[mask]*n[mask]).sum(1))>0:n[mask]=nn[mask]
 if name.startswith('05 Swim·Briefs') and p[:,2].mean()<0:
  x,y,z=p.T
  z-=.213*sm(11.96,11.28,y)*sm(1.28,.21,abs(x))
  x+=np.sign(x)*.064*sm(11.96,11.28,y)*sm(1.14,.11,abs(x))
 if name.startswith('07 Veil·Bias'):
  x,y,z=p.T
  u=sm(.37,2.57,x);x-=.232*u;z+=.207*u
 if name.startswith('03 Hair·Flyaway'):
  x,y,z=p.T;x*=.919
for s in [-1,1]:
 for j in range(6):
  a=j/5
  lock('Gossamer',[(s*(.148+.103*a),21.67,-1.426),(s*(.334+.231*a),21.334,-1.399),(s*(.495+.34*a),20.956,-1.335),(s*(.698+.194*a),20.672-.186*a,-1.225),(s*(.975+.082*a),20.64-.288*a,-1.154),(s*(1.27+.18*a),20.886-.535*a,-1.082)],[.003,.024,.016,.0001],[.001,.019,.009,.0001],23,'Silver',.14,fib=1,L=28)
 for j in range(22):
  a=rng.uniform(0,.54)
  P=[(s*(.921+a*.26),21.6+.1*a,-.437),(s*(1.19+a*.34),21.639+a*.56,-.502),(s*(1.409+a*.218),21.83+.48*a,-.467),(s*(1.535+.32*a),21.9+.49*a,-.312)]
  lock('Tuft',P,[.017,.062,.031,.001],[.017,.034,.015,.001],23,'Silver',.208,fib=1,L=10)
N='06 Jewels·'
# enamel flower appliqué; two rings with milgrain
for c,r,w,depth in [(anchor-[0,0,.228],.319,17,.013),([0,16.414,-2.384],.227,21,.013)]:
 c=np.array(c)
 for j in range(5 if w==17 else 0):
  a=pi*2*j/5;t=np.linspace(0,2*pi,29)
  X=.287*np.sin(t)*(1-.173*np.cos(t));Y=.572-.519*np.cos(t)
  V=np.column_stack([X*cos(a)-Y*sin(a),X*sin(a)+Y*cos(a),-.05*np.sin(2*t)])*r
  tube(N+'Orchid','Gold',c+V,.022,w,S=7)
  tube(N+'Orchid thread','Thread',c+V*.83,.009,w,S=5)
 if w==17:
  gem(N+'Orchid pearl','Pearl',c-[0,0,.047],.067,17)
  drop(c-[.017,.399,.08],.093,17,'Jade')
# Couched pattern on the front pendant
tab=next(row[2] for row in parts if row[0]=='07 Veil·Tab').reshape(31,11,3)
for i in range(3):
 t=np.linspace(0,2*pi,48);v=13.24+5.54*i+3.17*np.cos(t);u=5+np.sin(t*2)*2.72
 q=np.column_stack([map_coordinates(tab[:,:,j],[v,u],order=1) for j in range(3)])
 q[:,2]-=.014
 tube('07 Veil·Applique','Thread',q,.007,17,S=5)
