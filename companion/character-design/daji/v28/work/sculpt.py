"""One continuous auricle per side. Dimensions are in the original PMX rest space."""
from contact import *
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
import shutil,json

def unit(p):
 return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1e-12)
def smooth(x):
 z=np.clip(x,0,1);return z*z*(3-2*z)
def trace(a,n,closed=False):
 a=np.array(a,float)
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))]
 return CubicSpline(d/d[-1],a,bc_type='periodic' if closed else 'natural')(np.linspace(0,1,n,endpoint=not closed))

def ear(s):
 # Outline from the lobe counterclockwise, in an oblique plane facing the viewer.
 W=.416;H=.626;size=np.array([W,H])
 n=144;k=49;l=24
 outline=trace([(.326,.013),(.419,.035),(.506,.11),(.606,.188),(.722,.258),(.866,.389),(.961,.551),(.992,.705),(.937,.86),(.807,.96),(.617,.992),(.425,.98),(.23,.907),(.087,.766),(.054,.638),(.072,.53),(.026,.401),(.048,.288),(.09,.19),(.135,.098),(.226,.038),(.326,.013)],n,True)
 center=np.array([.49,.524])
 # A shared edge and two small centre fans make a closed manifold.
 theta=np.r_[np.linspace(0,np.pi/2,k+1)[1:],np.linspace(np.pi/2,np.pi,l+1)[1:-1]]
 rings=len(theta)
 r=np.sin(theta)[:,None,None]
 xy=np.vstack((center,(center+(outline-center)*r).reshape(-1,2),center))
 h=np.r_[1,np.repeat(np.cos(theta),n),-1]
 u,v=xy.T;top=smooth((h+.09)/.38)
 def G(x,y,w,d):
  return np.exp(-((u-x)/w)**2-((v-y)/d)**2)
 def line(pts):
  path=trace(pts,500);q=path[:,:2]*size
  dist,j=cKDTree(q).query(xy*size)
  return path[j,2]*np.exp(-(dist/np.maximum(.009,path[j,3]))**2)
 # Crown, helix crus, returning rim and tapered tail are a single roll.
 helix=line([(.408,.570,0,.022),(.288,.594,.025,.023),(.193,.679,.039,.030),(.205,.788,.043,.032),(.349,.886,.044,.034),(.565,.941,.044,.032),(.753,.924,.047,.031),(.872,.837,.041,.029),(.922,.711,.037,.029),(.895,.564,.035,.027),(.787,.408,.032,.026),(.661,.294,.029,.022),(.530,.217,.022,.022),(.462,.145,0,.020)])
 # Paired crura enclosing the triangular fossa. No separate tubes or raised discs.
 branch=line([(.235,.733,0,.017),(.383,.694,.014,.023),(.565,.66,.028,.031),(.661,.594,.033,.038),(.692,.503,.033,.032),(.63,.388,.028,.028),(.493,.323,.021,.023),(.416,.294,.022,.022),(.346,.253,.013,.020),(.287,.217,0,.015)])
 fork=line([(.63,.587,0,.025),(.63,.662,.020,.029),(.606,.744,.022,.028),(.546,.832,.009,.021),(.451,.874,0,.023)])
 bowl=G(.402,.448,.222,.137)
 meatus=G(.305,.361,.106,.087)
 notch=G(.315,.284,.063,.049)
 scapha=line([(.345,.82,0,.022),(.537,.872,.011,.023),(.734,.828,.014,.025),(.81,.675,.014,.023),(.80,.53,.015,.024),(.693,.38,.006,.017),(.555,.25,0,.015)])
 cavity=.047*bowl+.029*meatus+.014*notch+.022*G(.415,.769,.151,.077)+scapha
 tragus=.035*G(.191,.381,.099,.073)+.017*G(.23,.345,.067,.057)
 lobe=G(.345,.133,.181,.121)
 depth=.052*h+.018*lobe*h+top*(1.12*helix+1.16*branch+1.16*fork+1.25*tragus-cavity)
 depth+=top*(.017*G(.255,.594,.159,.037)-.008*G(.44,.536,.164,.046)-.013*G(.277,.311,.045,.074)+.013*G(.22,.361,.065,.056)+.012*G(.473,.297,.066,.05))
 # Short, sharp folds inside the broader soft tissue define the crus and intertragic notch.
 recess=line([(.155,.583,0,.016),(.261,.552,.012,.014),(.386,.559,.010,.012),(.484,.577,.004,.017),(.53,.59,0,.014)])
 notchLine=line([(.303,.261,0,.011),(.298,.292,.008,.012),(.347,.351,.010,.016),(.366,.419,.004,.021),(.354,.46,0,.022)])
 lip=line([(.244,.646,0,.016),(.308,.614,.010,.017),(.411,.604,.007,.012),(.48,.589,0,.01)])
 anti=line([(.407,.316,0,.010),(.57,.358,.006,.013),(.65,.446,.008,.015),(.65,.55,.006,.016),(.616,.66,0,.015)])
 depth+=top*(lip+anti-recess-notchLine)
 # Fold back into the temple at the attachment. Keep the lower lobe free.
 root=smooth((.53-u)/.42)*smooth((v-.032)/.22)*smooth((1.02-v)/.245)
 x=.683+.283*u+.060*(v-.44)+.739*depth-.132*root*(1.0-.87*top)+.034+.043*G(.285,.39,.17,.24)*top
 z=-.301+.305*u+.041*(v-.44)-.674*depth-.027*root+.009
 y=19.935+H*v+.034*G(.132,.072,.106,.143)
 x+=.016*G(.276,.156,.136,.116)+.013*G(.227,.452,.158,.19)
 p=np.stack((s*x,y,z),axis=1)
 # Winding follows the order of the disk viewed from its front.
 t=np.arange(n);j=1+np.arange(rings-1)[:,None]*n+t
 j1=j-t+(t+1)%n
 f=np.vstack([np.column_stack((t*0,t+1,1+(t+1)%n)),np.stack([j,j+n,j1,j1,j+n,j1+n],-1).reshape(-1,3),np.column_stack((t*0+len(p)-1,len(p)-1-n+(t+1)%n,len(p)-1-n+t))]).astype('i')
 if s>0:f=f[:,::-1]
 a,b,c=f.T;A=coo_matrix((np.ones(len(a)*3),(f.ravel(),f[:,[1,2,0]].ravel())),shape=(len(p),len(p))).tocsr()
 d=A.sum(1).A
 for i in range(4):
  p+=.385*(A@p/d-p)
 normal=np.zeros_like(p)
 cross=np.cross(p[b]-p[a],p[c]-p[a])
 for i in f.T:np.add.at(normal,i,cross)
 N=unit(normal)
 # The UV horizontal coordinate samples a warm skin ramp by anatomical depth.
 shade=np.clip(.32+.10*lobe+top*(.29*bowl+.205*meatus+.13*notch+.17*G(.432,.77,.14,.087)+.12*scapha/.015-.17*(helix/.044)-.13*(branch/.033)-.15*tragus/.035-.11*G(.485,.296,.089,.04)+.132*G(.303,.318,.061,.065)-.10*G(.27,.59,.163,.037)+.128*G(.44,.536,.178,.05))+.043*(1-top)-.122*root,.035,.982)
 shade=np.clip(shade+top*(12*recess+13*notchLine-10*lip-10*anti+.047*G(.36,.73,.14,.071)+.067*scapha/.014-.02*G(.63,.682,.05,.17)),.018,.98)
 uv=np.column_stack((shade,.10+.8*v))
 assert np.min(np.linalg.norm(cross,axis=1))>1e-11
 assert np.dot(N[0],[s*.72,0,-.69])>0
 ids=np.array([np.argmin((u-.163)**2+(v-H0)**2+top**2) for H0 in np.linspace(.29,.76,23)])
 stud=np.argmin((u-.35)**2+(v-.149)**2+(1-top)**2)
 print('ear',s,p[0],p[stud],N[stud],np.min((unit(cross)*N[f].mean(1)).sum(1)))
 return ('02 Face·Ear','EarSkin',p,f,[[(23,1.)] for _ in p],uv,N,{}),ids,p[stud]
def resize_jewels(r,s,stud):
 name,mat,p,f,w,tex,N,K=r
 if name=='06 Jewels·Hook':
  axis=np.array([.706*s,0,-.708])
  inside=stud-.061*axis
  outside=stud+.053*axis
  points=trace([inside,stud,stud+.036*axis,outside+[0,-.006,0]],24)
  e=unit(np.gradient(points,axis=0))
  side=unit(np.cross(e,[0,1,0]));up=np.cross(e,side)
  ang=np.linspace(0,np.pi*2,8)
  n=up[:,None,:]*np.cos(ang)[None,:,None]+side[:,None,:]*np.sin(ang)[None,:,None]
  q=points[:,None,:]+.009*n
  q=q.reshape(-1,3);n=n.reshape(-1,3)
  if np.mean(np.sum(np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])*n[f[:,0]],1))<0:f=f[:,::-1]
  return (name,mat,q,f,w,tex,n,K)
 pivot=np.array([1.079*s,20.101,-.247]);new=stud+np.array([.036*s,-.006,-.037])
 angle=.45*s;c=np.cos(angle);a=np.sin(angle)
 R=np.array([[c,0,-a],[0,1,0],[a,0,c]])
 scale=.69 if name=='06 Jewels·Earring' else .98
 q=(p-pivot)*scale@R.T+new
 if name!='06 Jewels·Earring':q[:,1]-=.039
 return (name,mat,q,f,w,tex,N@R.T,K)
def link(s,stud):
 # A small jump ring lets the flower sit clear of the pendant setting.
 v=np.linspace(0,np.pi*2,29);a=np.linspace(0,np.pi*2,10)
 d=stud+np.array([.036*s,-.046,-.037])
 u=np.array([s*.696,0,.718]);e=np.array([0.,1.,0.]);front=np.cross(u,e)
 lat=np.cos(v)[:,None]*u+np.sin(v)[:,None]*e
 N=lat[:,None,:]*np.cos(a)[None,:,None]+front[None,None,:]*np.sin(a)[None,:,None]
 center=d+.022*np.cos(v)[:,None]*u+.027*np.sin(v)[:,None]*e
 p=(center[:,None,:]+.0066*N).reshape(-1,3)
 i=np.arange(28)[:,None]*10+np.arange(9)
 f=np.stack([i,i+10,i+1,i+1,i+10,i+11],-1).reshape(-1,3).astype('i')
 uv=np.stack(np.meshgrid(a/(np.pi*2),v/(np.pi*2)),axis=-1).reshape(-1,2)
 return ('06 Jewels·Stud loop','Gold',p,f,[[(23,1.)] for _ in p],uv,N.reshape(-1,3),{})
def adjust(r,func):
 name,k,p,f,w,uv,n,keys=r
 q=func(p)
 J=np.stack([(func(p+.00001*ax)-func(p-.00001*ax))/.00002 for ax in np.eye(3)],axis=2)
 assert np.min(np.linalg.det(J))>.15,name
 N=unit(np.linalg.solve(J.transpose(0,2,1),n[:,:,None])[:,:,0])
 N[np.all(p==q,1)]=n[np.all(p==q,1)]
 return name,k,q,f,w,uv,N,keys
def temple(p):
 x,y,z=p.T
 a=smooth((20.78-y)/.58)*smooth((y-19.26)/.41)
 return np.stack((x+np.sign(x)*(.123+.045*np.exp(-((y-19.78)/.26)**2))*a,y,z+.063*a),axis=1)
def fox(r):
 name=r[0];down=r[1]=='OpalFleece'
 def sweep(p):
  x,h,z=p.T;u=abs(x);t=smooth((h-21.63)/1.8)
  mid=np.exp(-((h-22.57)/.498)**2)*smooth((h-21.58)/.45)
  dx=mid*((u-1.165)*.21-.008)+.016*t+.085*smooth((h-22.77)/.71)
  delta=-.258*t
  if down:
   a=smooth((h-21.54)/.58)
   dx-=a*(.025+.185*(u-1.19))
   if '外翻绒' in name or '灵丝' in name:
    dx-=.042*a*smooth((u-1.28)/.24)
    delta-=a*(.103+.36*(u-1.25))
   else:delta-=.023*a
  if '副耳锋' in name:
   dx-=.148*smooth((h-22.13)/.72)
   delta-=.078*smooth((h-22.13)/.52)
  return np.stack((x+np.sign(x)*dx,h+delta,z+.104*t-.051*mid),axis=1)
 return adjust(r,sweep)
def design(original):
 A=original.copy()
 probes={}
 for s,j,hook,extra in [(-1,12,29,(1617,1619,1620)),(1,14,56,(1618,1621,1622))]:
  row,ids,stud=ear(s)
  A[j]=row;A.append(link(s,stud))
  probes['左' if s>0 else '右']=ids.tolist()
  for ix in [*range(hook,hook+27),*extra]:A[ix]=resize_jewels(A[ix],s,stud)
  print('anchors',np.min(outer([A[11],A[819]],row[2][ids,1:],s)-abs(row[2][ids,0])))
 from fleece import feather
 for s,ix in [(-1,2227),(1,2352)]:
  assert '耳窝' in A[ix][0]
  A.extend(feather(A[ix],s))
 for j,r in enumerate(A):
  if r[0].startswith('04 Ears·'):A[j]=fox(r)
  if r[0].startswith(('03 Hair·Temple drop','03 Hair·Temple mist')):A[j]=adjust(r,temple)
 (work/'anchor-rings.json').write_text(json.dumps(probes,ensure_ascii=False),'utf8')
 return [r for r in A if r[1]!='EarSkin' or r[0]=='02 Face·Ear']
if __name__=='__main__':
 A,B=load('../../v27/work/look.dat')
 A=design(A)
 for item in ('arm-basis.json','finalrig.pkl'):shutil.copyfile(root.parent/'v27/work'/item,work/item)
 dump((A,B),'look.dat');dump((A,B),'refined.dat')
