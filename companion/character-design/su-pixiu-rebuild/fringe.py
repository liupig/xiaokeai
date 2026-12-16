import numpy as np
from model import curve,mix,param
from PIL import Image
from textures import sample,HEAD_Y,ART_Y

def fringe(st):
    filename,uv=sample(st,199,(32,62,650,428),'parted-silver',(680,680))
    im=np.array(Image.open(st.tex/filename).convert('RGBA'))
    rgb=im[:,:,:3].astype(float)
    # Fine boundary hairs carry their own coverage at the flyaway ends.
    im[:,:,3]=np.uint8(255*np.clip((247-rgb.min(2))/21,0,1))
    Image.fromarray(im).save(st.tex/filename)
    mat=st.material('月银 · 中分前发',filename,alpha=.999,gloss=.055)
    crown=[(340,83),(355,78),(380,78),(412,91),(449,113),(474,145),(500,183),
           (512,219),(524,254),(544,285),(568,313),(601,330),(627,331),(638,327)]
    rim=[(340,232),(354,228),(370,230),(382,239),(387,264),(388,294),(405,321),
         (444,339),(462,359),(479,375),(516,393),(554,393),(602,373),(638,327)]
    t,u=param(88,43);a=curve(crown,t);b=curve(rim,t);xy=mix(a,b,u[...,None])
    for side in (-1,1):
        xx=340+side*(xy[:,:,0]-340);yy=xy[:,:,1]
        wx=(xx*940/680-469)/240
        wy=np.interp(yy*940/680,ART_Y[::-1],HEAD_Y[::-1])
        z=-36+35*np.clip(abs(wx)/1.19,0,1)**2+23*np.exp(-((yy-77)/45)**2)
        depth=1.4*np.sin(5.5*np.pi*t-3*u)+.6*np.sin(12*np.pi*t+u)
        st.grid(mat,np.stack((wx/.02825,950-wy/.02825,z-depth),2),uv(xx,yy),'頭',[side*.18,0,-1])
