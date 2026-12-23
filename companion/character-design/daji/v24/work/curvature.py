"""Compare deformation at the exact same edges and sampling times under the two exported rigs."""
from measure import *
shots=[('idle',0),('idle',212),('idle',281),('wave',8),('clap',6),('hello',40),('pose',24),('cross',0),('heart',4)]
def creases(p,f,w,N,B,clips,mask):
 # Triangles on the exposed front and outer cap, excluding the deep underarm fold.
 ids,fi=np.unique(f[mask[f].all(1)],return_inverse=True)
 fi=fi.reshape(-1,3)
 frames=[clips['clips'][a]['frames'][i] for a,i in shots]
 sample,T,R=skin(p,w,B,frames)
 pos=sample(ids)
 fn=np.cross(pos[:,fi[:,1]]-pos[:,fi[:,0]],pos[:,fi[:,2]]-pos[:,fi[:,0]])
 fn/=np.maximum(1e-12,np.linalg.norm(fn,axis=2,keepdims=True))
 e=np.sort(np.vstack([fi[:,[0,1]],fi[:,[1,2]],fi[:,[2,0]]]),axis=1)
 edges,index,count=np.unique(e,axis=0,return_inverse=True,return_counts=True)
 z=np.argsort(index.ravel());idx=count.cumsum()[count==2]-1
 ii,jj=z[idx-1]%len(fi),z[idx]%len(fi)
 def angle(v,a,b):
  return np.degrees(np.arccos(np.clip((v[:,a]*v[:,b]).sum(-1),-1,1)))
 # Three.js transforms each stored PMX normal through the same BDEF palette.
 nw=np.zeros_like(pos)
 for k,i in enumerate(ids):
  for b,t in w[i]:
   nw[:,k]+=(R[:,b]@(N[i]*[1,1,-1]))*t
 nw/=np.maximum(1e-12,np.linalg.norm(nw,axis=2,keepdims=True))
 def stats(a):
  report={}
  for tag,v in [('pooled',a.ravel())]+[(str(k)+'-'+str(i),a[j]) for j,(k,i) in enumerate(shots)]:
   report[tag]=dict(p95=round(float(np.percentile(v,95)),4),p99=round(float(np.percentile(v,99)),4),above8=int((v>8).sum()),count=int(v.size))
  return report
 return dict(faceDegrees=stats(angle(fn,ii,jj)),normalDegrees=stats(angle(nw,*edges[count==2].T)))
def hip(p,f,n):
 u,v,t=p[f].transpose(1,0,2);norm=np.cross(v-u,t-u);cen=(u+v+t)/3;d=np.linalg.norm(norm,axis=1)
 region=(cen[:,1]>10.75)&(cen[:,1]<11.17)&(abs(cen[:,0])>.21)&(abs(cen[:,0])<2)
 return dict(oppositeNormals=int((((norm*n[f].mean(1)).sum(1)<0)&region).sum()),tinyFaces=int(((d<.0001)&region).sum()),count=int(region.sum()))
def region(p):
 x,y,z=p.T
 return (abs(x)>1.45)&(abs(x)<2.68)&(y>17.2)&(y<18.61)&(z<.25)
if __name__=='__main__':
 a,b=source('v23');c,B=source('v24');clips=info('v23')
 mask=region(a[0][2])
 for part in [a[0],c[0]]:
  _,_,p,f,w,uv,n,_=part
  r=creases(p,f,w,n,B,clips,np.pad(mask,(0,len(p)-len(mask))))
  print(hip(p,f,n))
  for k,v in r.items():print(k,' '.join(k+'='+str((values['p95'],values['p99'],values['above8'])) for k,values in v.items()))

def outline(P,W,bones,clips):
 sample,T,R=skin(P,W,bones,clips['clips']['idle']['frames'])
 scores=[]
 for s in (-1,1):
  sel=np.where((P[:,0]*s>.42)&(P[:,0]*s<2.74)&(P[:,1]>17.)&(P[:,1]<19.3)&(abs(P[:,2]-.2)<.8))[0]
  x=(sample(sel)-T[:,21,None])*[1,1,-1]
  local=np.einsum('fki,fij->fkj',x,R[:,21])
  profile=np.stack([np.where(abs(local[:,:,0]*s-x)<.055,local[:,:,1],-10).max(axis=1) for x in np.arange(.8,2.105,.06)],axis=1)
  assert np.all(profile>0)
  bumps=(profile-np.minimum.accumulate(profile,axis=1)).max(1)
  scores.append(dict(max=round(float(bumps.max()),4),mean=round(float(bumps.mean()),4),peakFrame=int(bumps.argmax())))
 return scores
