# Daji 03. Apply in rest coordinates to both bases and blendshape offsets.
from shape import *
def curve(y,pairs):
 a,b=np.array(pairs).T
 return PC(a,b)(np.clip(y,a[0],a[-1]))
def G(t,u):return np.exp(-(t/u)**2)
def portrait(p):
 x,y,z=p.T;a=abs(x);f=sm(-.25,-1.05,z);s=np.sign(x)
 # tapered but rounded chin, thinner jaw, and stronger zygomatic plane
 jaw=G(y-19.765,.432)
 X=x*(1-.041*jaw+.044*G(y-20.224,.26)+.088*G(y-19.38,.142))
 Y=y+.017*G(y-19.51,.21)*(a/.55)**2
 Z=z-.044*G(y-20.223,.221)*G(a-.493,.228)*f+.028*G(y-19.934,.204)*G(a-.611,.163)*f
 # follow the socket with every lash, iris and eyelid key
 e=sm(20.126,20.376,y)*sm(20.875,20.645,y)*sm(.037,.185,a)*sm(1.01,.77,a)
 X+=s*(.005-.018*G(a-.456,.177))*e
 Y+=e*(.084*(a-.41)-.128*(y-20.434)*G(y-20.442,.183)-.028*G(y-20.673,.109))
 Z+=e*(.022*G(a-.488,.237)*G(y-20.482,.187)-.012*G(y-20.705,.092))
 # widened alar cartilage and a sculpted cupid's bow
 bulb=G(y-20.058,.091)
 Z-=f*(.082*G(a-.084,.054)*bulb+.036*G(a,.126)*G(y-20.206,.206))
 Z+=f*(.036*G(a-.071,.027)*G(y-20.024,.021)+.027*G(a,.044)*G(y-20.077,.087))
 Z+=f*(.026*G(y-20.136,.033)*G(a,.06)-.024*G(y-20.073,.055)*G(a,.066))
 X+=s*.024*G(a-.062,.043)*bulb*f
 m=G(y-19.789,.139)*np.exp(-(x/.345)**4)*sm(-.57,-1.04,z)
 X+=.256*x*m
 Y+=m*(.023-.021*sm(.074,.224,a)+.008*G(a-.072,.045))
 Z+=m*(.035*G(y-19.847,.05)-.042*G(y-19.778,.038)-.033*G(y-19.728,.037))
 Z-=.039*G(y-19.504,.11)*G(x,.258)*f
 crown=sm(21.25,22.,y)
 Y+=crown*(.086-.22*(x**2+(z+.166)**2))
 Z+=crown*.181*sm(-.25,-.894,z)
 return np.stack((X,Y,Z),1)
def anatomy(p,kind='body'):
 x,y,z=p.T;a=abs(x);s=np.sign(x);v=980-41.74*y
 # hip, waist and ribcage widths from the neutral front at 41.74 px/unit
 waist=curve(v,[(161,1),(190,1.024),(204,.984),(236,1.006),(273,1.053),(291,1.033),(310,.983),(326,.917),(345,.879),(355,.924),(375,1.039),(392,1.081),(417,1.109),(450,1.099),(482,1.106),(505,1.119),(535,1.112),(581,1.054),(635,1.017),(714,1)])
 front=sm(.07,-.7,z)
 arm=sm(1.525,1.965,a)*sm(18.866,18.198,y)*sm(10.42,11.43,y)
 arm=np.maximum(arm,sm(2.176,2.788,a)*sm(10.43,10.94,y)*sm(19.,18.2,y))
 if kind=='arms':arm=np.ones_like(x)
 if kind in ('suit','axis','skirt'):arm=np.zeros_like(x)
 if kind=='body':arm*=sm(11.26,12.257,y)
 X=x*waist
 Y=y-.084*G(y-18.689,.31)*sm(.46,1.38,a)
 Z=z*(1.-.061*G(y-15.071,.61)+.053*G(y-13.05,.9)+.048*G(y-11.22,.84))
 # gently lift and round the side profile
 b=G(y-16.975,.755)*sm(-.761,-1.46,z)
 X+=.037*x*b;Y+=.075*b
 Z-=.091*b+.059*G(y-17.64,.433)*G(a-.69,.493)*front
 Y-=.064*G(y-14.209,.44)
 if kind=='body':
  # clavicle, iliac ridges, sternum, navel and spinal grooves
  Z+=front*(.046*G(a,.112)*G(y-17.994,.475)+.034*G(a,.081)*G(y-14.868,.73))
  Z-=front*(.061*G(y-18.25-.159*a,.061)*G(a-.871,.691)+.037*G(y-18.479,.161)*G(a-.329,.164))
  Z+=front*(.048*G(y-18.317,.144)*G(a,.26)+.028*G(a-.726+.089*(y-14.47),.079)*G(y-14.333,.724))
  Z-=front*(.058*G(y-13.304-.394*a,.195)*G(a-.96,.436)+.037*G(y-14.224,.658)*G(a-.37,.284))
  Z-=sm(0,.73,z)*(.051*G(a,.081)*G(y-15.81,2.72)+.034*G(y-13.265,.122)*G(a-.362,.112))
 # medial thigh, patella, calf, ankle, toe alignment
 leg=sm(13.14,11.04,y)
 center=curve(v,[(440,1.02),(493,1.049),(537,1.072),(618,1.075),(673,1.143),(743,1.245),(805,1.32),(902,1.42)])
 shift=curve(v,[(445,.055),(486,.104),(541,.065),(610,-.095),(655,-.159),(675,-.172),(701,-.176),(741,-.116),(812,-.146),(883,-.237),(925,-.219),(980,-.204)])
 thick=curve(v,[(446,1.078),(493,1.141),(537,1.164),(586,1.118),(628,1.026),(663,1.048),(691,1.018),(726,1.063),(756,1.05),(809,1.038),(876,1.012),(950,1.106)])
 X=mix(X,s*(center+shift+(a-center)*thick),leg)
 Z=mix(Z,z*(1+.134*G(y-10.74,1.362)+.036*G(y-4.92,1.18)),leg)
 Z+=leg*(-.06*G(y-7.36,.25)*G(a-1.105,.252)*front+.034*G(y-7.072,.141)*G(a-1.13,.41)*front)
 # preserve palm width, shift wrist and forearm as units
 extra=curve(v,[(192,0),(228,-.081),(272,-.082),(307,-.021),(338,.05),(371,.125),(409,.181),(441,.203),(536,.211)])
 rad=1+.104*G(y-15.46,1.31)+.049*G(y-17.47,.612)
 center=curve(v,[(199,1.847),(228,1.917),(271,2.149),(307,2.26),(344,2.519),(380,2.927),(410,3.192),(445,3.56)])
 X=mix(X,s*(a+extra+(a-center)*(rad-1)),arm)
 Y=mix(Y,y-.043*G(y-18.42,.421)+.054*sm(14.5,12.868,y),arm)
 Z=mix(Z,z+(z-.36)*(rad-1),arm)
 return np.stack([X,Y,Z],1)
def smooth_normals(p,f,n,fac):
 q=calc_normal(p,f)
 if (q*n).sum()<0:q*=-1
 tmp=n*(1-fac)+fac*q
 return tmp/np.maximum(1e-7,np.linalg.norm(tmp,axis=1)[:,None])
def adapt(parts,bones,m=None):
 for name,k,p,f,W,uv,n,K in parts:
  fn=None
  if name.startswith(('Face_','Eye_','QingyiScalp','02 Face·')):fn=portrait
  if name=='Torso' or name.startswith('Down_'):fn=anatomy
  if name.startswith(('Up_','06 Jewels·Cuff','06 Jewels·Inlay','06 Jewels·Chasing','06 Jewels·Wrist')):fn=lambda p:anatomy(p,'arms')
  if name.startswith(('05 Swim·','06 Jewels·','07 Veil·')):
   kind='arms' if abs(p[:,0]).mean()>2.95 and p[:,1].min()>12.18 else 'suit'
   if p[:,1].mean()<2.05:kind='body'
   fn=lambda p:anatomy(p,kind)
   if name.startswith('07 Veil·') and p[:,1].mean()<11 and p[:,1].max()<12:fn=lambda p:p+np.stack([np.sign(p[:,0])*.239,np.zeros(len(p)),np.zeros(len(p))],1)
   if name.startswith('07 Veil·') and any(t in name for t in ('Fall','Edge','Hem','Embroidery','Vine','Filigree')):
    fn=lambda p:p+np.stack([np.sign(p[:,0])*.238,np.zeros(len(p)),np.zeros(len(p))],1)
  if fn is None:continue
  Q=fn(p)
  for key,(ids,d) in K.items():d[:]=fn(p[ids]+d)-Q[ids]
  p[:]=Q
  if k=='Iris':
   x,y,z=p.T;x[:]=np.sign(x)*(.444+.823*(abs(x)-.444));z-=.009
  if name=='Torso':n[:]=smooth_normals(p,f,n,.84)
  if name=='Face_':n[:]=smooth_normals(p,f,n,.427)
  if name.startswith(('02 Face·Ear','02 Face·Helix')):
   x,y,z=p.T;x[:]=np.sign(x)*(.867+.861*(abs(x)-.91));y[:]-=.014;z+=.029
  if name=='Face_Noseline':p[:,2]+=.12
 from mandible import bridge
 bridge(parts)
 for i,(name,parent,pos) in enumerate(bones):
  P=np.array([pos],float)
  if i in range(23,39):p=portrait(P)[0]
  elif 39<=i<=110:p=anatomy(P,'arms')[0]
  elif (i in range(6,23) or 111<=i<215):p=anatomy(P,'axis')[0]
  elif name.startswith('水绡'):p=P[0]+[.238*np.sign(P[0,0]),0,0]
  else:continue
  bones[i]=(name,parent,p.tolist())
  if m is not None:m.bones[i].location=p.tolist()
 if m is not None:
  for item in list(m.rigids)+list(m.joints):
   if item.name.startswith('水绡'):item.location[0]+=.238*np.sign(item.location[0])
if __name__=='__main__':
 parts,bones=load('gray.dat')
 from design import unit
 import design
 design.parts=parts
 design.face()
 design.runfile('orbital')
 parts=[row for row in design.parts if '·Tide' not in row[0] and '·Liner' not in row[0]]
 exec((work/'refine.py').read_text('utf8'))
 exec((work/'correct3.py').read_text('utf8'))
 adapt(parts,bones)
 dump((parts,bones),'refined.dat')
