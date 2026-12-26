"""Turn the open skirt gores behind the leading thigh of the standing figure."""
import numpy as np
from model import pixels,native

def slit(model):
    faces=np.asarray(model.faces);off=0
    for mat in model.materials:
        count=mat.vertex_count//3;ids=np.unique(faces[off:off+count]);off+=count
        if mat.name not in ('绯缎 · 内层','凤翎回纹 · 侧开衩','绛色 · 折边里缎'):continue
        p=pixels([model.vertices[i].co for i in ids]);x,y,z=p.T
        # Draw the side and reverse folds back. The central front fall and the
        # hand-painted foot train do not share this surface.
        t=np.clip((y-454)/235,0,1);fade=t*t*(3-2*t)
        loc=np.clip((abs(x)-34)/37,0,1)
        lower=np.clip((950-y)/76,0,1)
        back=np.clip((z+65)/54,0,1)
        if mat.name=='绯缎 · 内层':fade*=np.clip((154-abs(x))/42,0,1)
        p[:,2]+=fade*loc*back*lower*(99 if mat.name=='凤翎回纹 · 侧开衩' else 79)
        for i,c in zip(ids,native(p).tolist()):model.vertices[i].co=c
