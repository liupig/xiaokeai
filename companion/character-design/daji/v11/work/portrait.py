"""Sculpt in head coordinates. One deformation for the skin, eyelids, lashes,
face inlay, inner mouth and jaw. All test cameras are external to the fit."""
from sections import *
from shape import sm
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
def curve(y,table):
 x,k=np.array(table).T
 return CubicSpline(x,k,bc_type='natural')(np.clip(y,x[0],x[-1]))
def g(x,w):return np.exp(-(x/w)**2)
def unit(x):return x/np.maximum(1.e-12,np.linalg.norm(x,axis=1,keepdims=True))
def sculpt(v):
 x,y,z=v.T;a=abs(x)
 # Broader, slightly longer lower oval. Distribute the added length into
 # the back of the mandible instead of stretching the middle of the chin.
 fall=sm(17,82,z)
 outer=curve(y,[(380,0),(397,.35),(410,1.05),(420,2.24),(430,3.17),(440,3.94),(450,4.78),(458,5.91),(465,7.05),(475,9.12),(480,9.95),(485.6,10.04),(494,10.1)])
 lift=outer*sm(104,73,a)*sm(388,408,y)
 bottom=sm(151,94,z)*sm(455,480,y)*g(a,40)
 lift+=6.36*bottom
 # Shallow arc from the chin to the throat with the local underside carried
 # into the neck on an increasing slope, not a pointed flap when looking up.
 lift*=fall
 lip=g(a,25)*sm(117,146,z)
 lift=lift*(1-.93*lip*sm(468,442,y))
 lift+=curve(y,[(402,0),(410,0),(418,.37),(425,.90),(432,1.90),(439,2.65),(445,3.09),(452,2.1),(460,0),(474,0)])*lip*sm(400,412,y)
 # Centre line smoothed toward the cheeks. The sides of the chin and
 # bottom of the masseter turn in a single arc in front projection.
 dx=x*(.012*g(y-421,19)*sm(41,79,a)-.023*g(y-447,18)*sm(32,62,a)+.050*g(y-461,14)*g(a-36,21)-.04*g(y-480,11)*g(a-14,14))*fall
 dx+=np.sign(x)*.15*g(a-69,15)*g(y-440,24)*sm(78,106,z)
 # Recess the socket and the eyelids together, retaining the original
 # frontal canthi and pupil positions. Leave the cheek pads full.
 orbit=sm(58,91,z)*sm(269,320,y)*sm(390,349,y)
 dz=-(3.41+3.62*sm(8,50,a))*sm(109,75,a)*orbit
 dz+=.85*g(a-57,24)*g(y-388,29)*sm(105,136,z)
 # Nose. Short transition at the tip, fullness under the alar wing, and a
 # single plane sweeping into the philtrum rather than a long straight ramp.
 nose=curve(y,[(350,0),(361,-1.45),(372,-.82),(381,-.55),(385,-.08),(389,-.41),(393,.45),(398,1.35),(402,1.52),(406,1.54),(411,.82),(416,-.21),(420,-.51),(425,0)])
 dz+=nose*sm(345,362,y)*sm(428,423,y)*g(a,12)*sm(137,161,z)
 dz+=1.45*g(a-13,7)*g(y-400,7.6)*sm(139,163,z)
 # Lower lip: roll the vermilion in, soften the fold below it and carry the
 # corners back along the oral arch. Lining, gum and teeth share this field.
 window=sm(97,138,z)*sm(395,412,y)
 sag=curve(y,[(396,0),(412,-.26),(418,-.66),(421,-.09),(425,-.61),(427,-.56),(429,.18),(431,.20),(432.3,-1.2),(433.7,-3.05),(435.62,-3.40),(437.1,-3.38),(440,-2.84),(443,-1.95),(446,-.8),(448,-.76),(451,-1.69),(454,-2.12),(458,-1.67),(462,-1.05),(467,-.98),(473,-.85),(477,-.29),(482,.37),(485,0)])
 dz+=sag*g(a,18)*window
 dz-=1.85*g(a-34,18)*g(y-432,17)*window
 dz-=2.70*g(a-47,12)*g(y-433,13)*window
 dz+=1.00*g(a-29,16)*g(y-454,13)*window
 dz-=1.68*g(a,20)*sm(473,485,y)*sm(111,144,z)
 lift-=1.46*g(a,24)*g(y-484,8)*sm(119,152,z)
 lift-=1.0*g(a-18,11)*g(y-477,8)*sm(97,135,z)
 # Strengthen the lower cheek in diagonal views, taper the chin side walls.
 dz-=.38*g(a-16,11)*g(y-473,10)*sm(121,143,z)
 dz+=.56*g(a-49,16)*g(y-439,19)*sm(110,135,z)
 # Round the zygomatic transition in 3/4 view. The diagonal silhouette is
 # supported by progressively more medial rings as we approach the chin.
 dz-=3.23*g(a-40,17.8)*g(y-454,10.8)*sm(111,131,z)
 dz-=.69*g(a-24,12)*g(y-459,8)*sm(124,142,z)
 dz+=.51*g(a-55,12)*g(y-443,9)*sm(111,131,z)
 # Ease the chin tip into the floor. The apex must not be projected
 # vertically down to the underside in profile.
 dz-=1.3*g(a,16)*sm(474,483,y)*sm(117,145,z)
 dz+=.37*g(a,19)*g(y-468,6.5)*sm(119,143,z)
 lift+=.37*g(a,18)*sm(473,484,y)*sm(124,148,z)
 lift-=1.27*g(a-20,10)*g(y-477,8)*sm(105,126,z)
 lift+=.51*g(a-36,15)*g(y-464,9)*sm(91,125,z)
 # Sweep the lateral commissure slightly up and round the lower vermilion.
 lift-=2.45*g(a-30,12)*g(y-432,12)*window
 lift+=.78*g(a,12)*g(y-443,6)*window
 dz+=.88*g(a-22,10)*g(y-429,6)*window
 dz+=1.05*g(a,11)*g(y-425,3.10)*window
 dz-=.63*g(a,12)*g(y-429.4,2.34)*window
 dz-=1.68*g(a-37,18)*g(y-432,12)*window
 dz+=.77*g(a-17,9)*g(y-442,7)*window
 dz-=.79*g(a,13)*g(y-389,6)*sm(147,174,z)
 lift+=.33*g(a,12)*g(y-431,4.6)*window
 lift-=.54*g(a-16,11)*g(y-473,8)*sm(113,138,z)
 dz+=.56*g(a,14)*g(y-446,4.5)*window
 # Roll the vermilion back toward the oral seam and ease the chin pad.
 dz-=.84*g(a,13)*g(y-430.85,1.28)*window
 lift+=.80*g(a,14)*g(y-431.3,4.32)*window
 dz-=.78*g(a,12)*g(y-461.75,5.82)*window
 dz+=.46*g(a,11)*g(y-472,6.29)*window
 dz-=.41*g(a,14)*g(y-479.6,4.33)*window
 dz-=.89*g(a-22,14)*g(y-458,8.15)*sm(110,134,z)
 lift+=.87*g(a,15)*g(y-484,6)*sm(122,144,z)
 lift-=.98*g(a-15,13)*g(y-476,8)*sm(116,145,z)
 # Round out the submental shelf at the sides. Keep most of its length
 # on the centreline as in the painted side view, taper the lateral edges.
 lift-=(.71+2.91*sm(1,12,a))*g(a,25)*g(z-105,20)*sm(454,476,y)
 dx-=x*.093*g(a,12)*g(y-477,5.5)*sm(125,144,z)
 dx+=x*.044*g(a-15,11)*g(y-468,5)*sm(124,141,z)
 dz+=.51*g(a-15,6.8)*g(y-468,6)*sm(119,139,z)
 return v+np.stack([dx,lift,dz],1)
def warp(p):return p+(sculpt(s(p))-s(p))*np.array([1,-1,-1])/130.
def transform(r):
 name,k,p,f,W,uv,n,K=r
 if not (name.startswith('Face_') or name=='Eye_' or name.startswith(('02 Face·Mandible','02 Face·Orbit','02 Face·V5','02 Face·V6','02 Face·Tide'))):return r
 q=warp(p)
 # Inverse-transpose Jacobian carries the existing stylized smooth normals
 # through the sculpt without replacing custom seams or shading the eyes flat.
 eps=1.e-5
 J=np.stack([(warp(p+d)-warp(p-d))/(2*eps) for d in np.eye(3)*eps],axis=1)
 assert np.linalg.det(J).min()>.2,(name,np.linalg.det(J).min())
 N=unit(np.linalg.solve(J,n[...,None])[...,0])
 if name=='Face_' or name=='02 Face·Mandible':
  x,y,z=s(p).T;blend=.30+.32*g(x,18)*g(y-411,20)
  N=unit(n+(N-n)*blend[:,None])
 neutral=q.copy()
 if 'Lower fans' in name:
  field=q.reshape(-1,10,6,3)
  root=abs(s(field[:,0].mean(1))[:,0])[:,None,None]
  t=np.linspace(0,1,10)[None,:,None]
  weight=sm(67,90,root)
  field[:,:,:,1]-=(weight*(2.85+1.3*t)+.38*(1-t))/130.
  field[:,:,:,2]+=weight*(3.72+1.84*t)/130.
 if 'Upper fans' in name:
  field=q.reshape(-1,10,6,3)
  root=abs(s(field[:,0].mean(1))[:,0])[:,None,None]
  t=np.linspace(0,1,10)[None,:,None]
  field[:,:,:,1]-=(1.1*(1-t)+.61*sm(70,95,root))/130.
  field[:,:,:,2]+=(2.62*(1.-t)+.7*t)/130.
 K1={}
 for tag,(ids,d) in K.items():
  # Carry keyed landmarks with the same field through speech and blinks.
  # Limit nonlinear correction on open phonemes to keep the jaw excursion.
  posed=warp(p[ids]+d)-neutral[ids]
  w=.22 if tag in 'あいうえお' else .58
  K1[tag]=(ids,d+w*(posed-d))
 if name.startswith('02 Face·Tide'):
  if len(q)==210:
   uv=np.stack([np.repeat(np.linspace(.01,.99,42),5),np.tile([.004,.23,.45,.73,.996],42)],1)
  else:uv=np.ones((len(q),2))*.48
 return name,k,q,f,W,uv,N,K1
def seat_lashes(Q):
 from scipy.sparse.csgraph import connected_components
 eyelid=next(r for r in Q if r[0]=='Face_Eyelash')
 _,_,p,f,_,_,_,keys=eyelid
 edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
 a,b=edges.T
 _,labels=connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(len(p),len(p))),directed=False)
 size=np.bincount(labels)[labels]
 D={}
 for tag,(idx,d) in keys.items():
  D[tag]=np.zeros_like(p);D[tag][idx]=d
 for name,k,q,faces,W,uv,n,K in Q:
  if 'V6' not in name:continue
  low=k=='Mink'
  field=q.reshape(-1,10,6,3);t=np.linspace(0,1,10)[:,None,None]
  E={}
  for tag,(idx,d) in K.items():
   E[tag]=np.zeros_like(q);E[tag][idx]=d
  for index,lash in enumerate(field):
   root=lash[0].mean(0);x=root[0];xx=p[:,0]
   pick=(size[a]==(34 if low else 88))&((xx[a]-x)*(xx[b]-x)<=0)&(abs(xx[a]-xx[b])>1e-6)
   u,v=a[pick],b[pick]
   if not len(u):continue
   l=(x-xx[u])/(xx[v]-xx[u]);hit=p[u]+l[:,None]*(p[v]-p[u])
   j=np.argmin(hit[:,1]) if low else np.argmax(hit[:,1])
   anchor=hit[j]
   # Re-seat the first ring on the animated eyelid margin, leaving the distal curl.
   lash+=(anchor-root)*(1-t)**(2.1 if low else 4.8)
   if low:
    lash[:,:,1]+=.57*t[:,:,0]/130.
   if not low:
    lash[:,:,1]+=1.23*t[:,:,0]/130.
    lash[:,:,2]-=2.33*(t*(2-t))[:,:,0]/130.
   for tag,ds in E.items():
    strand=ds.reshape(-1,10,6,3)[index]
    delta=D[tag][u[j]]+l[j]*(D[tag][v[j]]-D[tag][u[j]])
    strand+=(delta-strand[0].mean(0))*(1-t)
  for tag,ds in E.items():
   idx=np.flatnonzero(np.linalg.norm(ds,axis=1)>1e-10)
   K[tag]=(idx,ds[idx])

def build(file):
 P,B=prior(file)
 Q=[transform(r) for r in P]
 seat_lashes(Q)
 for name in ['Face_','02 Face·Mandible']:
  r=next(r for r in Q if r[0]==name)
  a=s(r[2]);print(name,a[a[:,1].argmax()])
 a,b=[next(r for r in Q if r[0]==name) for name in ('Face_','02 Face·Mandible')]
 dist,ids=cKDTree(a[2]).query(b[2][:29]);assert dist.max()<1e-6
 b[2][:29]=a[2][ids];b[6][:29]=a[6][ids]
 dump((Q,B),file)
if __name__=='__main__':
 for file in sys.argv[1:] or ('refined.dat','look.dat'):build(file)
