"""Sample the actual PMX diffuse maps and normal fields near the throat."""
from sections import *
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
import json
from PIL import Image
def sample_contact(P,folder):
 H=[r for r in P if r[0] in ('Face_','02 Face·Mandible')]
 S=next(r for r in P if r[0]=='Torso')
 f=np.vstack([s(r[2]) for r in H]);fn=np.vstack([r[6] for r in H]);t=s(S[2]);tn=S[6]
 m=(t[:,2]>0)&(t[:,1]>390)&(t[:,1]<503)
 d,j=cKDTree(f).query(t[m])
 close=d<6;i=np.flatnonzero(m)[close];j=j[close]
 def uv(k,coords):
  im=np.asarray(Image.open(folder/(k+'.png'))).astype('f')[:,:,:3]
  xy=coords[:,::-1].T*np.array(im.shape[:2])[:,None]-.5
  return np.stack([map_coordinates(t,xy,order=1) for t in im.transpose(2,0,1)],1)
 fuv=uv('Face',np.vstack([r[5] for r in H])[j]);tuv=uv('Skin',S[5][i])
 return dict(nearestPairs=len(i),meanNormalDistance=round(float(np.linalg.norm(tn[i]-fn[j],axis=1).mean()),4),meanAbsRGB8=round(float(np.abs(fuv-tuv).mean()),3))
if __name__=='__main__':
 report={'method':'Nearest head vertex within 6 design units of each upper front throat vertex, neutral pose. RGB values from bilinear diffuse atlas samples.'}
 report['V13']=sample_contact(prior()[0],root.parent/'v13/runtime/textures')
 report['V14']=sample_contact(load('look.dat')[0],root/'runtime/textures')
 print(report)
 (rev/'contact.json').write_text(json.dumps(report,indent=2),'utf8')
