from inventory import *
import sys,pickle
sys.modules['pmx']=pmx
from PIL import Image
m=model
m.materials=m.materials[:19];m.faces=m.faces[:sum(x.vertex_count for x in m.materials)//3];mx=int(np.max(m.faces))+1
m.vertices=m.vertices[:mx];m.morphs=m.morphs[:13]
m.joints=[];m.rigids=[]
print(mx,len(m.bones),[(x.name,len(x.offsets),x.type_index()) for x in m.morphs])
print([(i,b.name,b.parent) for i,b in enumerate(m.bones[109:161],109)])
print(set(i for v in m.vertices for i in v.weight.bones))
pickle.dump(m,open(root/'work/base.pkl','wb'))
im=Image.new("RGB",(1024,768),"gray")
for i,t in enumerate(m.textures[:12]):
 a=Image.open(t.path);print(i,a.mode,a.size);a.thumbnail((256,256));im.paste(a,(i%4*256,i//4*256))
im.save(root/'work/tex.jpg')
p=np.array([v.co for v in m.vertices])
for y in np.arange(0,22.4,.25):
 q=p[(abs(p[:,1]-y)<.13)&(abs(p[:,0])<2.0)]
 if len(q): print(round(y,2),np.round([max(q[:,0]),min(q[:,2]),max(q[:,2])],2))
