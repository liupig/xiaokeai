"""Image-plane units = 1/390 of a PMX unit. Work on the rest mesh and each
absolute shape, store PMX-relative deltas only after fitting is complete."""
from sections import *
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
def pix(p):return (p-[0,20.46,0])*[390.,-390.,390.]+[0,252.,717.]
def restore(p):return (p-[0,252.,717.])/[390.,-390.,390.]+[0,20.46,0]
def G(u,w):return np.exp(-(u/w)**2)
def sm(l,h,x):
 t=np.clip((x-l)/(h-l),0,1);return t*t*(3-2*t)
def curve(x,v):
 a,b=np.array(v).T
 return CubicSpline(a,b,bc_type='natural')(x.clip(a[0],a[-1]))
def warp(p):
 x,y,z=p.T; a=abs(x); u=x-4.0; l=abs(u)
 # Slight inward cheek turn at the mouth line, then fuller chin shoulders.
 jaw=sm(617,470,z)*sm(378,445,y)*sm(722,706,y)
 turn=sm(115,235,a)
 dx=np.sign(x)*jaw*(-6.5*G(y-478,75)*turn-2.45*G(y-600,43)*sm(76,163,a)+4.3*G(y-687,30)*sm(3,43,a)*sm(165,93,a))
 dy=jaw*(1.28*G(y-697,22)*G(a-37,29)*sm(0,23,a)-1.1*G(y-647,63)*sm(60,172,a))
 dz=jaw*(2.65*G(y-524,85)*G(a-223,58)-2.6*G(y-627,61)*G(a-114,61))
 # Shape the cupid's bow from the central lip, without rotating the mouth.
 w=sm(400,304,z)*sm(459,488,y)*sm(616,572,y)*sm(172,111,l)
 t=y+.016*u
 base=curve(l,[(0,530.1),(18,528.8),(35,529.15),(53,527.55),(71,524.3),(87,519.9),(99,515.7),(113,514),(155,515)])
 target=curve(l,[(0,520.6),(14,519.5),(25,519.25),(43,521.3),(61,522.05),(76,521.22),(88,518.65),(99,513.54),(107,512.5),(153,515)])
 d=t-base
 dy+=w*((target-base)*G(d,35)-.183*d*G(d,15)*sm(74,23,l)+.75*G(t-486,8)*G(l,18)+.7*G(t-557,15)*G(l,45))
 dx-=w*(.033*u+1.32)*G(d,48)
 dz+=w*(2.05*G(t-540,13)*G(l,44)-2.15*G(t-562,15)*G(l,44)+2.7*G(l,73)*G(t-506,24)+1.2*G(l,56)*G(t-553,17)-2.7*G(l-62,31)*G(t-518,19))
 # Reduce the pinched upper lid over the pupil, keeping the canthi in place.
 eye=sm(503,424,z)*sm(93,146,a)*sm(295,224,a)*sm(145,189,y)*sm(302,263,y)
 dy+=eye*(-4.9*G(y-224,24)+1.1*G(y-267,17))
 return p+np.c_[dx,dy,dz]
def lid(q,tag,name):
 # Move the skin contact line and both margins together. The relaxed blink
 # and eye-smile have different arcs but preserve the same corner anchors.
 x,y,z=q.T;u=abs(x);wide=tag=='笑い'; flip=(x<0)*4.1
 t=y-flip
 if wide:
  old=curve(u,[(72,270),(94,261),(117,250),(147,244),(169,243),(192,245),(218,246),(242,247),(255,244),(276,234),(291,227),(315,215),(330,206)])
  new=curve(u,[(72,272),(94,262),(117,254),(147,249),(169,247),(192,246),(218,245),(242,243),(255,241),(276,237),(291,232),(315,219),(330,207)])
 else:
  old=curve(u,[(72,269),(92,256),(113,254),(135,253),(156,256),(180,259),(199,259),(218,258),(235,253),(249,246),(265,235),(290,219),(315,210),(333,207)])
  new=curve(u,[(72,269),(92,260),(113,261),(135,264),(156,266),(180,266),(199,264),(218,261),(235,257),(249,253),(265,247),(290,235),(315,219),(333,210)])
 b=sm(72,110,u)*sm(342,308,u)*sm(511,451,z)
 d=t-old
 dy=(new-old)*G(d,43)-.195*d*G(d,19)
 if name.endswith('Crease'):
  left=curve(u,[(90,241),(114,229),(150,225),(182,224),(201,225),(218,226),(235,223),(257,212)]) if not wide else curve(u,[(90,240),(120,222),(154,211),(182,207),(207,209),(230,217),(241,218),(259,211)])
  aim=curve(u,[(85,244),(115,235),(154,232),(181,231),(213,228),(236,223),(263,212)]) if not wide else curve(u,[(85,245),(115,228),(145,218),(178,213),(213,214),(240,215),(263,211)])
  dy=aim-left-.32*(t-left) - 4.7*G(u-172,46)
 if 'Upper fans' in name:
  # Each filament consists of ten rings of six vertices. Its base follows
  # the lid while its tip rotates down, away from the tear duct.
  i=np.arange(len(q));r=(i%60)/54.;r=np.minimum(r,1.)
  h=q.reshape(-1,10,6,3).mean(2)
  uu=np.abs(h[:,0,0]);gain=np.repeat((.51+.42*sm(131,230,uu))*(.89+.16*np.sin(np.arange(len(uu))*3.72)),60)
  dy+=gain*((16 if not wide else 21)*r**1.18+1.0*r)+1.7
  q[:,0]+=np.sign(x)*b*gain*(4*r+6*r**2)
  q[:,2]-=b*gain*2.7*r
 if 'Lower fans' in name:
  r=np.minimum(1,(np.arange(len(q))%60)/54.)
  dy-=3.1*r
 q[:,1]+=b*dy
 return q
def expressions(name,rest,keys):
 # The inherited nikkori control only animated the eyebrows. Give the
 # corners real displacement. Collapse the aperture for a separate closed
 # mouth pose, preserving a narrow line along the inner lip.
 x,y,z=rest.T;u=x-2.45;a=abs(u);t=y+.016*u
 c=curve(a,[(0,520.6),(14,519.5),(26,519.55),(40,521.4),(60,522),(74,521.22),(86,518.65),(96,513.54),(106,512.5),(155,515)])
 v=t-c;w=sm(433,324,z)*sm(466,489,y)*sm(608,568,y)*sm(184,108,a)
 pressure=sm(57,22,a)*G(v,15)*w
 close=np.c_[np.zeros_like(x),-.966*v*pressure,1.65*pressure]
 if name=='Face_Mouthtooth':
  close[:,2]+=5.8*G(v,19)*sm(66,40,a)
 arc=sm(18,96,a)*G(a-94,53)*G(v,34)*w
 smile=np.c_[np.sign(u)*3.5*arc, -6.0*arc+.86*G(a,42)*G(v,20)*w,3.45*arc]
 for tag,offset in [('にこり',smile+.42*close),('口閉じ',close),('怒り',-.54*smile+.16*close),('困る',-.81*smile+.29*close)]:
  ids,d=keys.get(tag,(np.array([],int),np.zeros((0,3))))
  idx=np.union1d(ids,np.flatnonzero((np.abs(offset)>.000015).any(1)))
  if not len(idx):continue
  add=offset[idx]/[390.,-390.,390.]
  add[np.searchsorted(idx,ids)]+=d
  keys[tag]=(idx,add)
def eyelid_fold(q,original,tag):
 # The old crease had a sharp bend at the outside of each closed lid.
 # Rebuild its thin ribbon from its two actual edges, keeping the tips.
 for sign in [-1,1]:
  ids=np.flatnonzero(original[:,0]*sign>0)
  if not len(ids):continue
  ids=ids[np.argsort(sign*original[ids,0])];assert len(ids)==42
  paired=ids[1:-1].reshape(-1,2)
  u=sign*q[ids,0]
  if tag=='笑い':
   path=[(80,247),(113,229),(150,216),(177,212),(202,212),(223,213),(246,213),(265,211)]
  else:path=[(84,244),(107,236),(139,230),(166,227),(194,224.5),(214,221),(236,216),(263,208.5)]
  center=curve(u,path)+(3.7 if sign<0 else 0)
  width=1.19*sm(90,140,u)*sm(261,213,u)+.19
  order=np.argsort(original[paired,1],axis=1)
  ribbon=np.zeros(len(ids));ribbon[1:-1]=np.where(order==0,-1.,1.).ravel()
  q[ids,1]=center+width*ribbon
  q[ids,2]-=2.45*sm(95,137,u)*sm(264,231,u)
 return q
def blink_family(name,base,keys):
 # A shared contact edge prevents the native wink and the smile from
 # pulling the two lid rims apart. Shape-specific arcs act on both lids.
 if name=='Eye_':
  ids=np.arange(len(base))
  eye=np.zeros_like(base);eye[:,1]=14.5;eye[:,2]=1.35
  keys['まばたき']=(ids,eye/[390.,-390.,390.])
 if 'まばたき' not in keys:return
 idx,d=keys['まばたき']
 blink=np.zeros_like(base);blink[idx]=d
 if name in ('Face_Eyelash','02 Face·V6 Upper fans','02 Face·V6 Lower fans'):
  tip=sm(252,319,abs(base[:,0]))*sm(262,230,base[:,1])
  blink[:,2]+=tip*.061
  keys['まばたき']=(idx,blink[idx].copy())
 for tag,side,lift in [('ウィンク',1,12.5),('ウィンク右',-1,12.5),('笑い',0,19.4)]:
  ids=idx[base[idx,0]*side>0] if side else idx
  if tag in keys:ids=np.union1d(ids,keys[tag][0])
  q=base[ids]+blink[ids]*[390.,-390.,390.]
  u=abs(q[:,0]);v=q[:,1]-(q[:,0]<0)*4.1
  amp=sm(68,115,u)*sm(320,284,u)*sm(520,420,q[:,2])
  bow=(lift*G(u-178,80)-2.6*G(u-264,36))*G(v-257,57)*amp
  if name=='Eye_':bow*=0
  q[:,1]-=bow
  if name.endswith('Crease'):q[:,1]-=1.6*G(u-167,55)
  keys[tag]=(ids,(q-base[ids])/[390.,-390.,390.])
def row(r):
 name,k,p,f,w,uv,n,K=r
 if name=='03 Hair·Crown':
  # Below the fringe, the inner cap was only 1.6 image units behind the
  # brow and clipped through the skin during the wink. Tuck the hidden cap
  # back with a broad falloff, leaving the outer crown and bangs untouched.
  x,y,z=pix(p).T
  a=sm(28,129,y)*sm(344,253,y)*sm(326,214,abs(x))*sm(570,420,z)
  dst=p.copy();dst[:,2]+=(28.5/390)*a
  return name,k,dst,f,w,uv,n,K
 if not (name.startswith(('Face_','02 Face·Mandible','02 Face·V5','02 Face·V6','02 Face·Tide','02 Face·Orbit')) or name=='Eye_'):return r
 v=pix(p);base=warp(v);dst=restore(base)
 # Transport the original art-directed normals through the local deformation.
 J=np.stack([(warp(v+a)-warp(v-a))/.08 for a in np.eye(3)*.04],axis=1)
 norm=np.linalg.solve(J,(n*[1,-1,1])[:,:,None])[:,:,0]*[1,-1,1]
 norm/=np.maximum(1e-10,np.linalg.norm(norm,axis=1)[:,None])
 norm=.59*n+.41*norm;norm/=np.maximum(1e-10,np.linalg.norm(norm,axis=1)[:,None])
 keys={}
 for tag,(i,d) in K.items():
  q=warp(pix(p[i]+d))
  if tag=='まばたき':
   q=lid(q,tag,name)
   if name.endswith('Crease'):q=eyelid_fold(q,v[i],tag)
  diff=restore(q)-dst[i]
  if tag=='にこり':diff*=.46
  if tag in ('あ','い','う','え','お'):
   # Preserve the opening of each viseme as the lips leave the rest pose.
   ex,ey,ez=pix(p[i]+d).T
   weight=sm(474,506,ey)*sm(609,563,ey)*sm(131,80,abs(ex))*sm(415,330,ez)
   diff=diff*(1-.61*weight[:,None])+d*(.61*weight[:,None])
  keys[tag]=(i,diff)
 blink_family(name,base,keys)
 if name=='Face_' or name.startswith('Face_Mouth'):expressions(name,base,keys)
 if name.startswith('02 Face·Tide'):dst[:,2]-=.0036*sm(370,278,base[:,1])
 return name,k,dst,f,w,uv,norm,keys
def bind_decals(Q):
 # Bind each painted cheek element to the surface under it for winks and smiles.
 F=next(r for r in Q if r[0]=='Face_')
 tree=cKDTree(F[2])
 for r in Q:
  if not r[0].startswith('02 Face·Tide'):continue
  d,i=tree.query(r[2],k=6);W=1/(d+.001)**2;W/=W.sum(1)[:,None]
  for name,(ids,dp) in F[-1].items():
   a=np.zeros_like(F[2]);a[ids]=dp;b=np.sum(W[:,:,None]*a[i],1)
   if np.max(abs(b))>1e-7:r[-1][name]=(np.arange(len(i)),b)
def build(gray):
 fn='refined.dat' if gray else 'look.dat'
 P,B=prior(fn);Q=[row(r) for r in P];bind_decals(Q)
 dump((Q,B),fn)
 print(fn,len(Q))
if __name__=='__main__':build('gray' in sys.argv)
