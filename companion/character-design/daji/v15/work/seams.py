"""Read-only same-vertex and same-camera material checks."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
import json,pickle
root=Path(__file__).resolve().parents[1]
report={'unit':'8-bit sRGB code values, texture samples are bilinear','seam':{},'render':{}}
for v in ['v12','v14','v15']:
 d=root.parent/v
 P,_=pickle.load(open(d/'work/look.dat','rb'))
 F,M=[next(r for r in P if r[0]==s) for s in ['Face_','02 Face·Mandible']]
 p=F[2]
 if v=='v12':
  under=(F[5][:,1]<.23)&(p[:,1]<20.4)
  dis,I=cKDTree(p[~under]).query(p[under])
  inner=np.flatnonzero(under)[dis<1e-6]
  main=np.flatnonzero(~under)[I[dis<1e-6]]
  J=cKDTree(p).query(M[2][:29])[1]
 if v=='v12':continue
 pixels=np.asarray(Image.open(d/'runtime/textures/Face.png'),dtype='f')[:,:,:3]
 def tex(uv):
  xy=uv[:,::-1].T*np.array(pixels.shape[:2])[:,None]-.5
  return np.stack([map_coordinates(t,xy,order=1) for t in pixels.transpose(2,0,1)],1)
 def stats(delta):
  return {'points':len(delta),'meanAbsRGB':round(float(np.mean(abs(delta))),3),'maxAbsChannel':round(float(abs(delta).max()),3)}
 report['seam'][v]=dict(chin=stats(tex(F[5][inner])-tex(F[5][main])),mandible=stats(tex(F[5][J])-tex(M[5][:29])))
 # Skin only: profile at extension, well inside the silhouette. The window
 # spans the old diagonal border, avoiding the hair, earring and garment.
 test=np.asarray(Image.open(root/'review'/(v+'-tilt3.png')),dtype=float)[280:349,333:417,:3]
 lum=test@np.array([.2126,.7152,.0722])
 steps=np.abs(np.diff(lum,axis=0))
 report['render'][v]={'source':v+'-tilt3.png','cropXYWH':[333,280,84,69],'meanOfColumnMaxAdjacentLumaSteps':round(float(steps.max(axis=0).mean()),3)}
print(report)
(root/'review/seams.json').write_text(json.dumps(report,indent=2),'utf8')
