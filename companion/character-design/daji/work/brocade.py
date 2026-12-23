# Continuous couched thread and small branches at the hem. Surface samples stay attached to the simulated drape.
from scipy.ndimage import map_coordinates
def stitch(Q,U,V,W,r):
 C=np.column_stack([map_coordinates(Q[:,:,i],[V,U],order=1,mode='nearest') for i in range(3)])
 tube('07 Veil·Filigree','Thread',C,r,[W[int(round(np.clip(t,0,len(W)-1)))] for t in V],S=5)
for name,k,p,f,W,uv,n,K in list(parts):
 if name!='07 Veil·Fall':continue
 M=p.reshape(62,33,3);w=W[::33]
 for s in (1,-1):
  t=np.linspace(0,1,103);V=61-t*49;U=16+s*(13.21+.82*np.sin(t*pi*7))
  stitch(M,U,V,w,.012)
  for j in range(1,12):
   a=np.linspace(0,2*pi,16);b=1.19+.17*sin(j*2)
   x=16+s*(13.34-b*(1-np.cos(a))+.57*np.sin(a))
   z=60-j*3.67+.251*np.sin(a)-1.98*(1-np.cos(a))
   stitch(M,x,z,w,.009)
   if j%2:
    stitch(M,16+s*(12.54-1.58*(1-np.cos(a))-.39*np.sin(a)),z+1.35*np.sin(a),w,.008)
for j in range(12):
 a=(j+.5)*pi/6
 for s in (-1,1):
  t=np.linspace(0,2*pi,18);A=a+.129*np.sin(t)+s*.089*(1-np.cos(t));Y=.302*s*(1-np.cos(t))-.116*np.sin(t)
  tube(N+'Cuff leaf','Gold',cuff(A,Y)+np.stack([.014*np.sin(A),A*0,.019*np.cos(A)],1),.009,83,S=5)
for j in range(8):
 a=(j+.5)*pi/4
 t=np.linspace(0,2*pi,19);A=a+.146*np.sin(t);Y=19.182+.051*np.cos(t)
 tube(N+'Collar leaf','Gold',wrap(A,Y,.056),.008,22,S=5)
# additional small curls along the hairline and at the hollow of the ear
for s in (-1,1):
 for j in range(3):
  a=.036*j
  P=[(s*.245,21.711,-1.316),(s*(.42+a),21.447,-1.341),(s*(.51+a),21.173,-1.284),(s*(.651+a),20.854,-1.23),(s*(.804+a),20.689,-1.097),(s*(.903+a),20.796,-1.043)]
  lock('Wisps',P,[.06,.089,.072,.049,.002],[.025,.061,.011,.003],23,'Silver',.17,fib=3,L=22)
 for j in range(9):
  z=.031*j
  P=[(s*1.081,21.545,-.321),(s*(1.297+z*.43),21.526+z,-.337),(s*(1.414+.24*z),21.859+z,-.353)]
  lock('Ear down',P,[.051,.057,.001],[.041,.035,.001],23,'Silver',0,fib=2,L=12)
