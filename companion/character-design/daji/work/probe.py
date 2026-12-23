from common import *
from PIL import Image,ImageDraw
m=load('core.pkl')
p=np.array([v.co for v in m.vertices]);f=np.array(m.faces)
img=Image.new('RGB',(1200,1000),'white');d=ImageDraw.Draw(img)
a=0
for j,mat in enumerate(m.materials):
 b=a+mat.vertex_count//3;ff=f[a:b];a=b
 if j not in (13,15,17): continue
 import collections
 c=collections.Counter(tuple(sorted((tuple(p[i].round(4)),tuple(p[k].round(4))))) for tri in ff for i,k in zip(tri,np.roll(tri,1)))
 for q in range(2):
  def proj(v):return (int(250+640*q+v[q*2]*111),int(1000-(v[1]-11)*110))
  for tri in ff:
   d.polygon([proj(v) for v in p[tri]],['#adbcd0','#b7b9be','#91aced'][(13,15,17).index(j)],'#596474')
  for (i,k),n in c.items():
   if n==1:d.line([proj(i),proj(k)],'red',2)
 print(j,[(i,m.bones[i].name) for i in sorted(set(i for v in np.unique(ff) for i in m.vertices[v].weight.bones))][:15])
img.save(work/'probe.png')
print(vars(m.bones[868]),vars(m.bones[7].ik_links[0]))
import skimage;print(skimage.__version__)
