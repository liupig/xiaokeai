"""V6. Orthographic adjustments in the 918 x 783 front study's coordinate frame.
Distances are referenced to the centreline at x=459. Z is retained in rig space."""
from face5 import screen,xyz,smooth,F,G,sm,unit,sat,mix,root,work,out,rev,load,dump,np,pickle,components
v5=root.parent/'v5'
def last(file):return pickle.load(open(v5/'work'/file,'rb'))
def plane(p):
 x,y,z=screen(p).T
 return x*3,3*(y-260),z
def space(x,y,z):return xyz(x/3,y/3+260,z)
def deltaEye(x,y):
 a=abs(x)
 t=sm(37,80,a)*sm(368,304,a)*sm(141,202,y)*sm(325,281,y)
 # upper lid, inner tear well and lower eyelid measured independently.
 du=smooth(a,[(53,.3),(80,-.5),(95,-4.75),(108,-5.5),(131,-4.6),(154,-3.3),(177,-2.9),(204,-1.15),(223,-.45),(242,-.5),(257,-2.3),(275,-4.05),(290,-3.22),(307,-.07),(326,-1.91)])
 dl=smooth(a,[(53,-1.4),(80,-2.2),(100,-3.1),(117,-7.64),(139,-8.18),(164,-5.96),(197,-1.38),(215,.42),(229,.88),(241,-1.24),(253,-4.4),(264,-8.38),(275,-10.38),(289,-7.1),(304,-1.55),(329,-2.0)])
 u=smooth(a,[(81,264),(96,255),(123,242),(157,230),(189,224),(226,221),(253,221),(274,222),(299,222)])
 l=smooth(a,[(81,272),(100,271),(144,271),(197,271),(230,267),(250,262),(270,251),(282,245),(299,244)])
 asym=(x<0)*smooth(a,[(60,2.4),(90,3.26),(129,4.63),(181,5.3),(227,6.4),(265,8.58),(300,10.35),(330,12.09)])
 return t*(mix(du,dl,sm(u,l,y))+asym)
def warp(p,name):
 x,y,z=plane(p);a=abs(x);s=np.sign(x)
 if name=='Eye_':
  # Slightly oval amber limbus with the lower arc visible under the upper lid.
  X=np.where(x>0,172.9,-181.25)+(x-s*179.5)*.954
  Y=246.36+(y-247.3)*.923+np.where(x>0,-2.62,2.96)
  return space(X,Y,z-.006)
 if name.startswith('03 Hair·'):
  # A small local adjustment confined to the curtain strands over the lashes.
  dx=-51.3*G(x+253,96)*G(y-234,138)+23.8*G(x-286,94)*G(y-210,108)
  return space(x+dx,y-8.3*G(x-286,101)*G(y-209,99),z)
 X=x.copy();Y=y.copy();Z=z.copy()
 if name in ['Face_','Face_Eyelash','Face_Eyewhite','02 Face·Orbit','02 Face·V5 Crease']:
  t=sm(-.35,-.87,z)
  Y+=deltaEye(x,y)*t
  # The original lid terminates over a rounded, recessed canthus. Extend the inner wedge.
  if name in ('Face_','Face_Eyewhite','02 Face·Orbit'):
   X-=s*10.4*G(a-102,23.5)*G(y-264,11.85)*t
   Y-=1.34*G(a-105,22)*G(y-270,8.2)*t
  Y+=t*(2.32*G(a-248,22)*G(y-263,10)+1.62*G(a-272,13)*G(y-248,8))
  X+=s*t*sm(167,224,y)*sm(294,267,y)*(-4.95*G(a-261,37)-4.4*G(a-312,30)+2.35*G(a-106,22))
  if name=='02 Face·V5 Crease':
   Y+=-2.27*G(a-163,54)-2.57*G(a-94,22)
   Z-=.008
  if name=='Face_Eyelash':
   Z-=.009+.035*sm(263,308,a)*sm(259,220,y)
   Y-=sm(274,307,a)*(.33*(y-219)+3.16)*sm(251,227,y)
   Y+=1.1*G(a-234,33)*G(y-226,9)
   Y+=.73*G(a-157,29)*G(y-238,5.2)
   Y+=1.4*G(a-246,45)*G(y-222,15)
   Y+=1.11*G(a-170,65)*G(y-217,10)
   Y-=1.37*G(a-278,25)*G(y-238,5)
 if name=='Face_' or name.startswith('Face_Mouth'):
  t=sm(454,494,y)*sm(604,566,y)*sm(177,92,a)*sm(-.43,-1.08,z)
  X+=t*(3.86+x*.054)
  # Soft Cupid's bow, slightly lifted right corner, small central opening.
  v=F(y-520,11)
  Y+=t*(1.29-.016*x+.61*G(a,11)-.25*G(a-25,10)+1.31*G(a-61,23)-.62*G(a-94,8))
  Y-=t*v*(.53*sm(27,46,a)*(y-518)+.65*G(a,9)*sm(518,525,y))
  Y+=t*G(a,60)*G(y-550,15)*4.85
  Z-=t*(.018*G(a-18,21)*G(y-507,8.8)+.026*G(a,44)*G(y-543,11.2))
  Z+=t*.007*G(a,12)*G(y-506,10)
 return space(X,Y,Z)
def transform(row):
 name,k,p,f,W,uv,n,K=row
 if not (name in ('Face_','Eye_','Face_Eyelash','Face_Eyewhite','02 Face·V5 Crease','02 Face·Orbit') or name.startswith(('Face_Mouth','03 Hair·Fringe','03 Hair·Brow silk'))):return row
 q=warp(p,name)
 keys={}
 for tag,(i,d) in K.items():
  end=warp(p[i]+d,name)
  if tag in 'あいうえお' and (name=='Face_' or name.startswith('Face_Mouth')):
   ex,ey,ez=plane(p[i]+d)
   relax=sm(465,498,ey)*sm(595,562,ey)*sm(158,100,abs(ex))*sm(-.54,-1.02,ez)
   end[:,1]=mix(end[:,1],20.46+(252-ey-1.02+.014*ex)/390,relax)
  keys[tag]=(i,end-q[i])
 if name=='Face_Eyelash':
  c=components(p,f);sz=np.bincount(c)[c]
  from lashes5 import subset
  # The two original lid margins retain their existing animation and welding.
  # Remove the old blocky cosmetic spikes and replace with swept filaments.
  x,y,z=plane(p)
  delete=(sz<=25)&(abs(x)>120)
  delete=np.isin(c,c[delete])
  # Vary the pigment from a soft tear duct through espresso to the black outer wing.
  uv=np.c_[(abs(x)-52)/300,(y-167)/145]
  n=unit(n*.13+np.array([0.,.03,-.91]))
  return subset((name,k,q,f,W,uv,n,keys),~delete,name,'Liner')
 if name=='Face_Mouthtooth':
  # enamel receives a soft occlusion gradient where the upper lip meets the tooth.
  x,y,z=plane(q);uv=np.column_stack([.5+(x-4)/222.,(y-486)/66.])
 return name,k,q,f,W,uv,n,keys
def build(file):
 P,B=last(file)
 P=[transform(r) for r in P if r[0]!='02 Face·V5 Filaments']
 from filaments6 import buildLashes
 buildLashes(P)
 dump((P,B),file)
 print(file,len(P),sum(len(i[2]) for i in P))
if __name__=='__main__':
 for f in ('refined.dat','look.dat'):build(f)
