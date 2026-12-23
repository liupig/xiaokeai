"""Moon tide | V17. All guide points are in PMX model coordinates.
Cross sections are built on rotation-minimising frames; no billboards or alpha sorting.
"""
from common import *
from scipy.interpolate import CubicSpline,PchipInterpolator
from collections import Counter
import json
from math import pi
rng=np.random.default_rng(170403)
base,bones=pickle.load(open(root.parent/'v16/work/look.dat','rb'))
retire={'Temple curl','Cascade','Wind wave','Loose curl','Outer fall','Air loop','Wind filament'}
def old(n):
 return n.startswith('03 Hair·') and n[8:].split(' •')[0] in retire
parts=[r for r in base if not old(r[0])]
kept=len(parts)
assert kept<len(base)-240
def unit(x):
 return x/np.maximum(1.e-12,np.linalg.norm(x,axis=-1,keepdims=True))
def interp(vals,t):return PchipInterpolator(np.linspace(0,1,len(vals)),vals)(t)
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def curve(a,n):
 a=np.asarray(a,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
 t=np.linspace(0,1,n)
 f=CubicSpline(d/d[-1],a,bc_type='natural')
 v=f(np.linspace(0,1,6*n))
 l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))]
 return f(np.interp(t,l/l[-1],np.linspace(0,1,len(l))))
def frames(q,normal,turn):
 T=unit(np.gradient(q,axis=0))
 U=np.empty_like(q);U[0]=unit(np.cross(normal,T[0]))
 for j in range(1,len(T)):
  a,b=T[j-1],T[j]
  u=U[j-1];U[j]=u-(a+b)*((u@b)/(1+a@b))
 V=np.cross(T,U)
 ang=turn[:,None];return unit(U*np.cos(ang)+V*np.sin(ang)),unit(V*np.cos(ang)-U*np.sin(ang))
def skin(q,s,front):
 y=q[:,1]
 if front:
  # Move the root with the skull, then ease along the neck into the ribcage.
  # Tip position follows the swimsuit when the head turns or nods.
  a=smooth((20.04-y)/1.23);b=smooth((19.71-y)/1.16)
  weights=np.stack([1-a,a*(1-b),a*b],1)
  ids=[23,22,21]
 else:
  ids=[23]+list(range(245,250) if s<0 else range(250,255))+[21]
  v=np.interp(y,[15.32,16.47,17.58,18.73,19.83,20.57],[5,4,3,2,1,0])
  edge=smooth((1.80-q[:,2])/.73)
  follow=(.546+.278*edge)*smooth((20.17-y)/1.69)+.04*smooth((18.39-y)/3.55)
  weights=np.c_[(1-follow[:,None])*np.maximum(1-abs(v[:,None]-np.arange(6)),0),follow]
 return [[(int(i),float(k)) for i,k in zip(ids,row) if k>1.e-6] for row in weights]
def shell(name,q,u,v,r,d,s,front,shade,phase,side,kind):
 # The normals follow the convex section, with a very slight groove along the grain.
 n=len(q);t=np.linspace(0,1,n);a=np.linspace(0,2*pi,side+1)[None,:]
 w=np.cos(a);h=np.sin(a)
 ridge=(1+.058*np.sin(7*w+phase+t[:,None]*1.67)+.031*np.cos(12*w-phase+.9*t[:,None])) if side>=10 else 1
 off=(r[:,None]*w)[...,None]*u[:,None]+(d[:,None]*h*ridge)[...,None]*v[:,None]
 p=q[:,None]+off
 face=unit(np.cross(np.roll(p[:,:-1],-1,1)-np.roll(p[:,:-1],1,1),np.gradient(p[:,:-1],axis=0)))
 N=np.concatenate((face,face[:,:1]),axis=1)
 m=side+1;z=(np.arange(n-1)[:,None]*m+np.arange(side)).ravel()
 f=np.stack([z,z+1,z+m,z+m,z+1,z+m+1],1).reshape(-1,3)
 # Reduce UV repetition on slim strands. Each layer has its own silver/blue transition.
 vcoord=interp(shade,t)
 U=phase/(2*pi)+np.ones((n,1))*np.linspace(0,1 if side>=10 else .25,side+1)
 V=np.clip(vcoord[:,None]+.016*np.sin(2*a+.73*phase)*np.sin(np.pi*t[:,None]),.025,.995)
 tex=np.stack([U,V],axis=-1).reshape(-1,2)
 W=[row for row in skin(q,s,front) for _ in range(m)]
 parts.append(('03 Hair·'+name,kind,p.reshape(-1,3),f,W,tex,N.reshape(-1,3),{}))
def lock(name,P,width,depth=.52,shade=(.09,.30,.54,.79,.98),twist=0,flow=0,side=12,fib=2,front=False,tip=.0,split=.0,kind='Hair',phase=None):
 s=np.sign(P[0][0]) or np.sign(P[-1][0]) or 1
 L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum()
 n=max(28,int(L*(8.6 if side>=10 else 6.8))+8)
 q=curve(P,n);t=np.linspace(0,1,n);phase=rng.uniform(0,2*pi) if phase==None else phase
 angle=interp(twist,t) if isinstance(twist,(list,tuple)) else twist*np.sin(t*5.77-.78)+flow
 nor=np.array([0.,0.,-1. if front else 1.])
 u,v=frames(q,nor,angle)
 r=interp(width,t) if isinstance(width,(tuple,list)) else width*interp([.24,.86,1,.95,.80,.45,.014],t)
 d=r*depth
 k=np.linalg.norm(np.gradient(unit(np.gradient(q,axis=0)),axis=0),axis=1)/np.linalg.norm(np.gradient(q,axis=0),axis=1)
 factor=np.minimum(1,.68/np.maximum(r*k,.00001))
 r*=factor;d*=factor
 shell(name,q,u,v,r,d,s,front,shade,phase,side,kind)
 for j in range(fib):
  # Split ridges lift off the main clump at different heights and end in separate points.
  edge=(-1)**j
  early=rng.uniform(0.21,.54);b=smooth((t-early)/(1-early))
  delta=rng.uniform(.32,.68)
  amp=(.54+delta*b+.23*np.sin(5*t+phase+j))*r+(.75+.25*np.sin(phase+j))*split*b*np.sin(2.5*b)
  lift=(.6+.39*np.sin(6*t+phase+.7*j))*d
  if j==2:amp=r*(.91+.21*np.sin(8*t+phase));lift*=.23
  qq=q+u*(edge*amp[:,None])+v*lift[:,None]
  qq+=b[:,None]**3*(tip*rng.uniform(-1.,.9))*unit(np.gradient(q,axis=0))
  rad=(.006 if j<2 else .004)*interp([.12,.83,1,.86,.62,.045],t)
  if j==0 and split>0:rad+=.054*r
  uu,vv=frames(qq,nor,angle)
  shell(name+' · trace',qq,uu,vv,rad,rad*.73,s,front,shade,phase+.46+j*.98,5,kind)
# Apply a left or right, slightly asymmetric motion to a guide in the reference's resting pose.
def signcurve(pts,s,dx=0,dy=0,dz=0):
 t=np.linspace(0,1,len(pts));P=np.array(pts,dtype=float);a=smooth((t-.16)/.84)
 P[:,0]=P[:,0]*s+dx*a;P[:,1]+=dy*a;P[:,2]+=dz*np.sin(t*pi)
 return P
def group(label,points,s,width,shade,tilt,spread=0,depth=.55,fib=2,extra=1):
 # Each sublock has its own spine, rotation, transition to blue and separate tip.
 q=signcurve(points,s,rng.uniform(-.27,.19),rng.uniform(-.23,.25),rng.uniform(-.104,.097))
 if label=='Ribbon fan':
  q=signcurve([(.105,20.87,1.53),(.148,20.364,1.799),(.19,19.757,2.02),(.286,19.226,2.096),(.208,18.546,2.125),(-.071,17.92,2.24),(-.261,17.314,2.21),(-.181,16.847,2.044),(.073,16.522,1.879)],s) if s==-1 else signcurve([(.093,20.83,1.531),(.18,20.148,1.819),(.191,19.56,1.882),(.129,18.97,1.927),(.15,18.361,2.005),(.369,17.819,2.161),(.522,17.25,2.117),(.448,16.881,2.00),(.214,16.736,1.928)],s)
  if s>0:width=.12
 if label=='Short crest':
  q[:,0]*=.59;q[:,2]-=.092
 if label=='Sea breeze':
  q[5:,0]+=np.array([-.093,-.054,-.07,-.153,-.224,-.235,-.17,-.123])
  q[5:,1]+=s*np.array([.03,.06,.115,.205,.254,.399,.459,.41])
 if label=='Breaking curl':
  q[5:,0]+=s*np.array([-.012,-.12,-.097,-.19,-.14,-.057,-.04])
  q[5:,1]-=s*np.array([.084,.173,.223,.221,.182,.12,.09])
 if label=='Breeze ridge':q[-4:,1]+=.22
 lock(label,q,width,depth,shade,tilt*s,flow=spread*s,side=14,fib=fib,tip=.22,split=.092)
 for j in range(extra):
  p=q.copy();t=np.linspace(0,1,len(p));a=1 if j%2==0 else -1
  p[:,0]+=s*a*(width*(.9+.45*np.sin(t*6.78+.9*j))+.13*t)*smooth(t/.4)
  p[:,0]+=s*rng.uniform(-.38,.38)*smooth((t-.62)/.38)
  p[:,1]+=rng.uniform(-.32,.42)*smooth((t-.37)/.63)
  p[:,2]+=a*(.085+.074*np.sin(t*5.21+j))*smooth(t/.28)
  tones=np.clip(np.array(shade)+np.array([0,.035,-.055,.04,-.041])*(1 if j%2 else -1),.031,.993)
  lock(label+' · split',p,width*(.39 if j==0 else .275),.54,tones,-tilt*s*.64,spread*s+.11,side=9,fib=1,tip=.17,split=.06)
exec((work/'guides.py').read_text('utf8'))
exec((work/'finishing.py').read_text('utf8'))
def audit():
 fresh=parts[kept:];stats=Counter();flipped=0
 for n,k,p,f,W,uv,N,K in fresh:
  assert np.isfinite(p).all() and np.isfinite(N).all() and np.isfinite(uv).all()
  assert all(1<=len(a)<=4 and abs(sum(j for i,j in a)-1)<.00001 for a in W)
  assert np.allclose(np.linalg.norm(N,axis=1),1)
  a,b,c=p[f].transpose(1,0,2);cross=np.cross(b-a,c-a)
  r=(cross*N[f].mean(1)).sum(1)
  if (r<=0).any():print('normal',n,(r<=0).sum(),len(f))
  flipped+=int((r<=0).sum())
  stats[n.split(' ·')[0]]+=1
 report=dict(source='V16',unchangedMeshes=kept,oldHairMeshes=len(base)-kept,newHairMeshes=len(fresh),newHairVertices=sum(len(r[2]) for r in fresh),newHairTriangles=sum(len(r[3]) for r in fresh),families=stats,normalDisagreements=flipped,totalVertices=sum(len(r[2]) for r in parts))
 assert not flipped, flipped
 print(report);(rev/'groom.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
audit()
dump((parts,bones),'look.dat')
dump((parts,bones),'refined.dat')
