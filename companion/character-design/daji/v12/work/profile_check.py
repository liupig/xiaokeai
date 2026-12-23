"""Post-render silhouette and landmark checks for the side study, in pixels.
The artist's short throat trace ends at the bottom of the head reference.
The throat metric uses actual cross sections and excludes the collar and hair.
"""
from sections import *
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree
import json
def amber(n):
 image=np.asarray(Image.open(rev/(n+'.png')).convert('RGB'),dtype=float)
 assert image.shape[:2]==(783,918)
 yy,xx=np.mgrid[:783,:918]
 r,g,b=image.transpose(2,0,1)
 mask=(yy>215)&(yy<283)&(xx>245)&(xx<394)&(r>g+17)&(r>b+66)&(g>b+24)&(g>83)
 labels,n=ndimage.label(mask,np.ones((3,3)))
 major=labels==1+np.argmax(np.bincount(labels.ravel())[1:])
 assert major.sum()>250
 return np.array([xx[major].mean(),yy[major].mean()])
def dense(points):
 pts=np.asarray(points)
 arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
 return np.c_[[np.interp(np.arange(0,arc[-1],.25),arc,v) for v in pts.T]].T
trace=[[390,703],[412,700],[432,698],[445,697],[455,698],[465,700],[474,705],[482,713],[488,723],[495,735],[502,752],[507,767],[511,782]]
def skin(P):
 # At each z station, the lower of the two skin surfaces defines the contour.
 # Combine the jaw floor with the anterior neck at the intersection.
 jaw=front(P)
 jaw=jaw[(jaw[:,:,1].max(1)>440)&(jaw[:,:,2].max(1)>30)]
 neck=P[0];assert neck[0]=='Torso'
 nt=s(neck[2])[neck[3]]
 nt=nt[(nt[:,:,1].min(1)<547)&(nt[:,:,1].max(1)>430)&(nt[:,:,2].max(1)>10)]
 visible=[]
 for z in np.arange(130.007,30,-.15):
  a=section(jaw[:,:,[0,2,1]],z)
  if not len(a):continue
  y=a[:,2].max()
  ring=section(nt,y+.0001)
  if len(ring) and ring[:,2].max()>=z:break
  visible.append([717-3*z,3*(y-260)])
 joint=visible[-1]
 for y in np.arange(joint[1]/3+260,522,.15):
  ring=section(nt,y+.0001)
  visible.append([717-3*ring[:,2].max(),3*(y-260)])
 dist=cKDTree(dense(visible)).query(dense(trace))[0]
 return dict(intersectionPx=np.round(joint,1).tolist(),meanTraceDistancePx=round(float(np.mean(dist)),2),p95px=round(float(np.percentile(dist,95)),2))
ref=amber('side-reference')
report=dict(cameraPixels=[918,783],designIrisPx=ref.round(2).tolist(),designThroatPx=trace,method='Visible gold iris patch centroid, largest component in the fixed eye window. Mean distance from a hand trace to the outer jaw and throat projection of the skin meshes, excluding collar and hair. Not a likeness score.')
for tag,(parts,bones) in [('v11',prior('look.dat')),('v12',load('look.dat'))]:
 iris=amber(tag+'-fixedside')
 report[tag]=dict(visibleIrisPx=iris.round(2).tolist(),irisHorizontalErrorPx=round(abs(float(iris[0]-ref[0])),2),throat=skin(parts))
print(report)
(rev/'profile-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
assert report['v12']['irisHorizontalErrorPx']<report['v11']['irisHorizontalErrorPx']
assert report['v12']['throat']['meanTraceDistancePx']<report['v11']['throat']['meanTraceDistancePx']
