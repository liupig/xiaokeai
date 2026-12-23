from common import *
from scipy.interpolate import PchipInterpolator as PC
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
from math import *
def mix(a,b,t):return a+(b-a)*t
def sat(t):return np.clip(t,0,1)
def sm(a,b,v):
 t=sat((v-a)/(b-a));return t*t*(3-2*t)
def comb(a,b,k):return np.minimum(a,b)-k*.25*sat(1-abs(a-b)/k)**2
def table(rows):
 a=np.array(rows);return [PC(a[:,0],v) for v in a.T[1:]]
# cross sections, anatomical left mirrored about sagittal plane
trunk=table([(10, .32,-.14,.28),(11.22,.46,-.46,.53),(11.68,1.4,-.95,1.02),(12.36,1.98,-1.025,1.23),(13.05,1.86,-.97,1.16),(13.6,1.61,-.91,1.03),(14.25,1.32,-.82,.89),(14.75,1.22,-.79,.85),(15.28,1.27,-.84,.87),(16.2,1.445,-.99,.99),(17.1,1.52,-1.06,1.14),(17.84,1.565,-.976,1.19),(18.37,1.66,-.764,1.095),(18.57,1.48,-.637,.997),(18.81,.82,-.441,.827),(19.08,.448,-.313,.63),(19.55,.381,-.294,.56),(20.29,.48,-.34,.61)])
upper=table([(14.74,2.65,.18,.232),(15.12,2.53,.30,.36),(15.50,2.46,.348,.399),(16.41,2.26,.42,.47),(17.45,2.06,.49,.554),(18.1,1.89,.49,.599),(18.44,1.77,.385,.49),(18.59,1.64,.21,.25),(18.68,1.51,.02,.03)])
lower=table([(12.28,3.8,.162,.184),(12.83,3.56,.208,.245),(13.45,3.31,.257,.291),(14.44,2.893,.354,.40),(14.96,2.642,.35,.39),(15.36,2.492,.30,.35),(15.6,2.42,.19,.22)])
thigh=table([(10,1.075,.884,.99,.07),(10.65,1.067,.96,1.065,.05),(11.3,1.049,1.01,1.126,.073),(11.95,1.045,1.05,1.177,.094),(12.42,1.022,1.05,1.19,.11),(12.98,1.,.9,.96,.125),(13.43,.945,.675,.72,.106),(13.92,.84,.31,.34,.12)])
def field(x,y,z,trim=False):
 a=abs(x); w,fr,bk=[f(y) for f in trunk];c=(bk+fr)/2
 dz=.094*np.exp(-((y-14.36)/.123)**2-(a/.066)**2)*sm(0,-.65,z)
 dz+=.021*np.exp(-(a/.106)**2-((y-15.12)/.73)**2)*sm(0,-.65,z)
 dz-=.078*np.exp(-(a/.14)**2-((y-16.4)/2.58)**2)*sm(.35,.93,z)
 dz+=.053*np.exp(-((y-18.36+.12*np.cos(a*2.54))/.081)**2-((a-.87)/.7)**4)*sm(0,-.45,z)
 torso=(np.hypot(x/w,(z-c-dz)/(bk-c))-1)*np.minimum(w,bk-c)
 torso=np.maximum(torso,11.235-y)
 def egg(cx,cy,cz,rx,ry,rz):return (np.sqrt(((a-cx)/rx)**2+((y-cy)/ry)**2+((z-cz)/rz)**2)-1)*min(rx,ry,rz)
 bust=egg(.765+.055*(y-17),16.946,-1.074+.29*(y-16.94),.828,.875,1.096)
 torso=comb(torso,bust,.37)
 torso=comb(torso,egg(.78,17.46,-.821,.727,.897,.695),.35)
 torso=comb(torso,egg(.855,12.09,.686,.969,1.033,.817),.267)
 t=np.clip(y,10,13.92);u,r,d,k=[f(t) for f in thigh]
 leg=(np.hypot((a-u)/r,(z-k)/d)-1)*r
 torso=comb(torso,np.maximum(leg,y-13.92),.25)
 # separated inner thighs
 torso=np.maximum(torso,np.minimum(11.255-y,.022+(11.2-y)*.046-a))
 if trim:return torso
 def arm(func,lo,hi,depth):
  t=np.clip(y,lo,hi);u,r,d=[f(t) for f in func]
  return np.maximum((np.hypot((a-u)/r,(z-depth)/d)-1)*r,np.maximum(lo-y,y-hi))
 arm1=arm(upper,14.74,18.68,.23+.081*(18-y))
 arm2=arm(lower,12.28,15.6,.453-.245*(15.2-y))
 return comb(torso,comb(arm1,arm2,.094),.24)
def iso():
 step=.055
 ax=[np.arange(-4.2,4.21,step),np.arange(10.31,20.185,step),np.arange(-2.38,1.91,step)]
 d=field(*np.ix_(*ax))
 p,f,_,_=marching_cubes(d,0,spacing=(step,)*3,allow_degenerate=False)
 p+=np.array([i[0] for i in ax])
 # outward normals in right handed numeric space
 if np.sum((p[f[:,0]]*np.cross(p[f[:,1]],p[f[:,2]])).sum(1))<0:f=f[:,::-1]
 from scipy.sparse import coo_matrix
 e=np.concatenate([f[:,[i,(i+1)%3]] for i in range(3)])
 A=coo_matrix((np.ones(len(e)),e.T),shape=(len(p),len(p))).tocsr();A=A+A.T;N=A.sum(1).A
 for i in range(5):p+=.48*(A@p/N-p)
 return p,f
def head(p):
 x,y,z=p.T;h=y-20.73
 a=abs(x)
 return np.stack([x*(1.135+.041*sm(20.56,20.0,y)),20.46+h*1.012+.075*(a-.34)*np.exp(-(h/.4)**2)-.025*np.exp(-((h+.54)/.083)**2)*(1-sm(.035,.229,a)),(z-.435)*1.13-.283-.066*np.exp(-((h+.561)/.123)**2-(x/.18)**2)],1)
def feet(p):
 x,y,z=p.T
 u=sm(2.98,1.39,y)
 v=sm(.08,1.28,z);z2=(z-.99)*1.182+.33+.21*(y-1.45)
 h=y*(1-.56*v*sm(1.9,.82,y))-.34*v
 h=np.maximum(.003,h)
 yy=mix(np.interp(y,[-1,1.45,4.6,7.58,11.6,13.3],[-1,.89,4.16,7.29,11.14,12.79]),h,u)
 a=np.interp(y,[0,1.45,4.6,7.58,11.6,13.3],[1.22,1.22,1.18,1.14,1.055,1.05])
 b=np.interp(y,[0,1.45,4.6,7.58,11.6,13.3],[1.42,1.42,1.26,1.128,1.049,1.04])
 k=np.interp(y,[0,1.45,4.6,7.58,11.6],[.99,1.13,.96,.32,.2])
 c=np.interp(y,[0,1.45,4.6,7.58,11.6],[.21,.21,.29,-.118,.073])
 return np.stack([np.sign(x)*(b+(abs(x)-a)*np.interp(y,[0,1.45,4.6,7.58,11.6],[1.1,1.12,1.085,1.16,1.188])),yy,mix(c+(z-k)*np.interp(y,[1.45,4.6,7.58,11.6],[1,1.1,1.11,1.334]),z2,u)],1)
def hand(p):
 x,y,z=p.T;u=abs(x)-6.124;v=y-15.354
 a=.824*u+.566*v;b=-.566*u+.824*v;c=z-.86
 r=sm(.23,-.59,b)*.98
 return np.stack([np.sign(x)*(3.56+.84*a*np.cos(r)+c*np.sin(r)*.92-.22*b*sm(.09,-.63,b)),12.83+1.047*b,-.125+1.02*c*np.cos(r)-a*np.sin(r)-.042*u],1)
def calc_normal(p,f):
 n=np.zeros_like(p,dtype=float);w=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
 for i in range(3):np.add.at(n,f[:,i],w)
 return n/np.maximum(1e-10,np.linalg.norm(n,axis=1,keepdims=True))
if __name__=='__main__':
 p,f=iso();print(len(p),len(f));dump((p,f),'iso.pkl')
