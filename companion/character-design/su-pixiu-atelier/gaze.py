"""The wider eyelid aperture and lifted brow of the isolated 198 eye study."""
import numpy as np
from scipy.interpolate import RBFInterpolator
from model import pixels
from study import material_ids,morph
from drape_studies import eased


def add(m):
    groups=material_ids(m);p=pixels([v.co for v in m.vertices])
    ids=np.unique(np.concatenate([v for n,v in groups.items() if n.startswith(('Eye','Face','肌肤 · 眼球巩膜'))]))
    pos=p[ids];ox=335-68*31/5.56;cy=215.84-5/5.56
    q=np.column_stack(((ox+31*abs(pos[:,0]))/2,(355+31*(pos[:,1]-cy))/2))
    keep=(q[:,0]>-45)&(q[:,0]<363)&(q[:,1]>28)&(q[:,1]<261)&(pos[:,2]<6)
    ids=ids[keep];q=q[keep]
    a=np.array([(67,215),(87,193),(112,173),(151,159),(184,152),(224,153),(256,157),(287,164),(320,157),
                (100,206),(144,210),(181,208),(213,197),(245,188),(49,127),(103,101),(157,87),(224,81),(260,84),(300,89),
                (98,184),(160,179),(209,181)],float)
    b=np.array([(64,207),(81,195),(109,160),(149,147),(181,145),(213,149),(237,156),(258,166),(316,143),
                (96,208),(142,216),(181,215),(207,208),(229,194),(49,124),(99,94),(158,84),(219,81),(252,90),(292,106),
                (96,182),(158,175),(202,181)],float)
    edge=np.array([(-30,30),(75,30),(175,30),(280,30),(357,30),(357,140),(357,255),(250,255),(140,255),(40,255),(-30,255),(-30,145)])
    displacement=RBFInterpolator(np.vstack((a,edge)),np.vstack((b-a,np.zeros_like(edge))),smoothing=22.)(q)
    displacement*=eased((q[:,0]+35)/53)[:,None]*(1-eased((q[:,0]-320)/40))[:,None]
    d=np.zeros_like(p);d[ids,0]=np.sign(p[ids,0])*displacement[:,0]*2/31*.02825
    d[ids,1]=-displacement[:,1]*2/31*.02825
    morph(m,'EyeStudy',d,2)
