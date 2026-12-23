"""Daji V25. Work in the calibrated reference camera, 390 pixels per model unit."""
from subset import *
from planes import jaw,lip
from mandible import refine
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
def pix(p):return (p-[0,20.46,0])*[390.,-390.,390.]+[0,252.,717.]
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.)
 return t*t*(3.-2*t)
def g(x,w):return np.exp(-(x/w)**2)
def unit(q):return q/np.maximum(1.e-10,np.linalg.norm(q,axis=1,keepdims=True))
def mix(a,b,mask):return a+(b-a)*mask[:,None]
def line(x,points):
 a,b=np.asarray(points).T
 return CubicSpline(a,b,bc_type='natural')(np.clip(x,a[0],a[-1]))
def jawline(z):
 return line(z,[(250,690),(304,703),(370,690),(436,670),(510,644),(565,620),(610,598),(651,570),(682,542),(705,510),(723,469),(754,407),(800,374)])
def arch(u):
 return line(u,[(0,520.6),(18,519.7),(28,519.1),(47,521.1),(65,522),(79,520.6),(91,517),(100,513),(119,512),(170,510)])
def displacement(v,inside=False):
 x,y,z=v.T;u=x-2.45;a=abs(u);t=y+.016*u
 # A broad turning plane from the underside of the nose to the vermilion.
 # Fill the depression above the commissure without touching the cupid's bow.
 mouth=sm(14,60,a)*sm(159,107,a)*sm(403,454,t)*sm(581,540,t)*sm(400,314,z)
 dz=(3.18*g(t-457,23)-3.6*g(t-493,14)-6.65*g(t-517,19)*g(a-98,32))*mouth
 # Lower the rear of the jaw relative to the cheek, and give it a soft turning radius.
 # At center front the chin, underside and neck anchors keep their former positions.
 rear=sm(414,603,z)*sm(773,654,z)*sm(325,548,y)*sm(705,587,y)
 dx=16.0*rear*np.tanh(x/71)
 dy=66.*rear
 b=y+dy;X=x+dx
 gain=sm(345,450,z)*sm(768,692,z)*sm(309,405,b)*sm(692,627,b)*sm(42,118,abs(X))
 dx+=gain*.976*(np.sign(x)*jaw.ev(b,z)-X)
 rim=sm(420,459,t)*sm(38,83,a)*sm(155,116,a)*sm(367,313,z)*sm(1,10,arch(a)-t+sm(80,110,a)*3.2)
 err=lip.ev(t,a)-z-dz
 if not inside:dz+=rim*.83*err*sm(18,6,abs(err))
 dy-=sm(325,505,b)*sm(701,642,b)*sm(13,99,abs(X))*(9.6*g(z-548,53)+7.2*g(z-661,62)+24.5*g(z-735,42))
 return np.c_[dx,dy,dz]
def face_normals(v,base):
 x,y,z=v.T;u=x-2.45;a=abs(u);t=y+.016*u
 # Keep a crisp rim at the lip opening, gradually roll into clean cheek normals.
 margin=arch(a)-t
 upper=sm(19,63,a)*sm(172,121,a)*sm(415,465,t)*sm(355,316,z)
 fade=sm(0,9.,margin+sm(65,93,a)*7.)
 weight=upper*fade
 arc=.525+.095*g(a-80,33)-.075*sm(90,135,a)
 slope=.065+.104*sm(442,512,t)+.038*sm(82,147,a)
 target=unit(np.c_[np.sign(u)*arc,-slope,-np.ones_like(x)])
 n=unit(mix(base,target,.986*weight))
 # Blend through the sides of the dimples, with a narrow uncovered inner edge.
 around=sm(74,104,a)*sm(159,121,a)*sm(2,10,abs(margin)+sm(92,109,a)*10)*sm(560,520,t)*sm(460,487,t)*sm(359,314,z)
 n=unit(mix(n,target,.86*around))
 # The reference jaw is a sweeping arc, with a tighter bend just before the ear.
 d=y-jawline(z)
 w=sm(328,465,z)*sm(805,724,z)*sm(284,447,y)*sm(20,108,abs(x))
 under=sm(-50,24,d)
 tilt=.124+.176*sm(345,582,y)+.70*under+.27*sm(-27,45,d)
 fore=.512*sm(553,340,z)-.44*sm(496,755,z)
 turn=unit(np.c_[np.tanh(x/76),-tilt,-fore+.17*under])
 # Approximate the local geometric slope with smooth derivatives in the same sections.
 # This keeps raking light moving continuously across the old jaw seam.
 anatomical=unit(np.c_[np.tanh(x/80),jaw.ev(y,z,dx=1),-jaw.ev(y,z,dy=1)])
 matched=sm(330,424,y)*sm(682,621,y)*sm(72,123,abs(x))*sm(385,485,z)*sm(770,710,z)
 turn=unit(mix(turn,anatomical,.52*matched))
 n=unit(mix(n,turn,w*.984))
 return n
def patch(r):
 name,m,p,f,w,uv,n,k=r
 if not name.startswith('02 Face·Tide') and name not in ('Face_','02 Face·Mandible','Face_Mouthtooth','Face_Mouthin','Face_Mouthline','Face_Mouthtongue'):return r
 v=pix(p);d=displacement(v,name in ('Face_Mouthtongue','Face_Mouthtooth'))
 if name.startswith('Face_Mouth'):d[:,:2]=0
 q=p+d/[390.,-390.,390.]
 if m=='Face':
  nn=face_normals(v+d,n)
  n=np.where((np.linalg.norm(nn-n,axis=1)>1.e-9)[:,None],nn,n)
 return name,m,q,f,w,uv,n,k
def build():
 A,B=source('v24');A=[refine(r) if r[0]=='02 Face·Mandible' else r for r in A];C=[patch(r) for r in A]
 F,M=[next(r for r in C if r[0]==nm) for nm in ('Face_','02 Face·Mandible')]
 d,j=cKDTree(F[2]).query(M[2][:29]);assert d.max()<1.e-6
 M[6][:29]=F[6][j]
 for r,t in zip(A,C):
  if r is t:continue
  def area(r):
   a,b,c=r[2][r[3]].transpose(1,0,2)
   return np.cross(b-a,c-a)
  a=area(r);b=area(t)
  inv=((a*b).sum(1)<=0)&(np.linalg.norm(a,axis=1)>1.e-14)
  print(t[0],int(inv.sum()),'max',round(np.max(np.linalg.norm((r[2]-t[2])*390,axis=1)),2))
  assert not inv.any(),t[0]
 from speech import relax
 relax(C)
 subset(C,B,'v25')
 if '--draft' not in sys.argv:
  dump((C,B),'refined.dat');dump((C,B),'look.dat')
if __name__=='__main__':build()
