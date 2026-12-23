from face5 import *
def tide(parts):
 # Move the sclera ramp in the eye's local UVs; no dependence on camera or world space.
 for r in parts:
  if r[1]=='White':
   x,y,z=screen(r[2]).T
   r[5][:]=np.stack([(abs(x)-12)/100,(y-312)/64],1)
 if not any(n.startswith('02 Face·Tide') for n,*_ in parts):return
 parts[:]=[r for r in parts if not r[0].startswith('02 Face·Tide')]
 # Sample the nearest triangle in a parallel bundle of frontal rays. Include the jaw patch.
 tris=np.concatenate([screen(r[2])[r[3]] for r in parts if r[0] in ('Face_','02 Face·Mandible')])
 tris=tris[(tris[:,:,0].max(1)>47)&(tris[:,:,1].max(1)>341)&(tris[:,:,1].min(1)<440)&(tris[:,:,2].min(1)<-.2)]
 a,b,c=tris[:,0],tris[:,1],tris[:,2]
 d=b-a;e=c-a;det=d[:,0]*e[:,1]-d[:,1]*e[:,0]
 det[abs(det)<1.e-9]=np.nan
 def depth(x,y):
  D=x[:,None]-a[:,0];E=y[:,None]-a[:,1]
  u=(D*e[:,1]-E*e[:,0])/det
  v=(E*d[:,0]-D*d[:,1])/det
  Z=a[:,2]+u*d[:,2]+v*e[:,2]
  Z[(u<0)|(v<0)|(u+v>1)]=np.inf
  return np.nanmin(Z,axis=1)
 def curve(r,t):
  a,b,c,d=np.array(r).reshape(4,2)
  return (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d
 # Tapered strokes of the facial crest, in the frontal drawing plane.
 paths=[
 ([638,342,673,315,686,351,727,363],[638,343,674,332,679,365,718,381]),
 ([687,328,716,321,742,293,754,277],[687,329,716,340,737,321,754,277]),
 ([706,329,714,336,713,352,718,366],[736,315,724,337,719,347,728,363]),
 ([655,372,690,396,752,352,779,317],[655,373,682,418,769,361,779,317]),
 ([661,425,692,391,718,393,759,365],[661,425,700,404,710,422,759,365]),
 ([737,381,728,403,685,466,650,504],[759,365,724,439,689,482,650,504])]
 for j,(A,B) in enumerate(paths):
  t=np.linspace(.002,.998,42)[:,None,None]
  uv=np.linspace(0,1,5)[None,:,None]
  c=mix(curve(A,t),curve(B,t),uv).reshape(-1,2)
  x=(c[:,0]-459)/3;y=260+c[:,1]/3;x-=.34*np.maximum(x-86,0);z=depth(x,y)
  assert np.isfinite(z).all(),(j,x[~np.isfinite(z)][:4],y[~np.isfinite(z)][:4])
  p=xyz(x,y,z-.009-j*.0006)
  f=[]
  for i in range(41):
   for l in range(4):
    v=i*5+l;f.extend([(v,v+1,v+6),(v,v+6,v+5)])
  f=np.array(f)
  r=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
  f[r[:,2]>0]=f[r[:,2]>0,::-1]
  n=np.tile([.47,0.,-.881],(len(p),1));w=[[(23,1.)]]*len(p)
  parts.append(('02 Face·Tide '+str(j),'Crest',p,f,w,np.zeros((len(p),2)),n,{}))
 # A small round accent above the wave.
 t=np.linspace(0,2*pi,25)[:-1];x=np.r_[76.8,76.8+1.18*np.cos(t)];y=np.r_[366.27,366.27+1.18*np.sin(t)]
 p=xyz(x,y,depth(x,y)-.015);f=np.array([[0,i+1,(i+1)%24+1] for i in range(24)])
 parts.append(('02 Face·Tide Dew','Crest',p,f,[[(23,1.)]]*len(p),np.zeros((len(p),2)),np.tile([.47,0.,-.881],(len(p),1)),{}))
