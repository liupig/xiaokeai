from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
out=Path(__file__).resolve().parent/'model/textures'
out.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(410)
h,w=512,128
u,v=np.meshgrid((np.arange(w)+.5)/w,np.arange(h)/(h-1))
images=[]
for i in range(8):
    thread=gaussian_filter1d(rng.normal(size=w*3),1.35)
    track=(u*(w-1)+4*np.sin(v*5+i)+2*np.sin(10*v+3*u))%(w*3-1)
    fibers=np.interp(track,np.arange(w*3),thread)
    glint=.5+.5*np.cos(u*9+v*3+i*.7)
    depth=(.74+.24*glint+.22*np.exp(-((v-.32)/.15)**2)+.17*fibers)
    rgb=np.array([65,75,151])[None,None]*depth[:,:,None]+np.array([4,4,8])
    edge=np.minimum(u,1-u)
    tips=np.maximum(0,(v-.68)/.32)**2*(.11+.06*np.cos(19*u+i))
    alpha=np.clip((edge-.009-tips+.019*fibers)/.032,0,1)
    images.append(np.asarray(np.dstack([np.clip(rgb,0,255),alpha*255]),dtype='uint8'))
Image.fromarray(np.concatenate(images,axis=1)).save(out/'indigo-fibers.png')
