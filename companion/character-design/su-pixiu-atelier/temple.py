"""Auricular guard fur and the long, separated locks in the identity portrait."""
from PIL import Image
import numpy as np
from model import curve,param,mix,pixels
from textures import sample

def dress_head(st):
    file,uv=sample(st,199,(0,0,680,680),'temple-silver',(680,680))
    rgb=np.array(Image.open(st.tex/file).convert('RGBA'))
    rgb[:,:,3]=np.uint8(255*np.clip((246-rgb[:,:,:3].min(2).astype(float))/17,0,1))
    Image.fromarray(rgb).save(st.tex/file)
    mat=st.material('月银 · 耳簇与细鬓',file,alpha=.997,gloss=.025)
    rng=np.random.default_rng(197)
    for sign in (-1,1):
        bone='耳'+('左' if sign>0 else '右')
        def coord(x,y,z):
            return np.stack((sign*(x-340)/5.56,215.84+(y-358)/5.56,z),2)
        def texture(x,y):return uv(340+sign*(x-340),y)
        # Each plume has a silver root and its own pointed outer termination.
        fanroots=[(465,107),(473,112),(477,121),(480,129),(488,140),(496,152),(503,162),(504,176),(502,188)]
        fanends=[(558,78),(553,98),(565,122),(543,135),(565,151),(551,165),(557,179),(544,194),(535,207)]
        for j,(a,b) in enumerate(zip(fanroots,fanends)):
            t,u=param(19,12);t0=t[:,0]
            x=mix(a[0],b[0],t);y=mix(a[1],b[1],t)+3*np.sin(np.pi*t)
            rad=(7+3*np.sin(j))*(1-t)**.8+4*np.sin(np.pi*t)**.8
            y+=rad*(2*u-1)
            z=4+7*t-1.1*np.sin(np.pi*u)-j*.16
            p=coord(x,y,z)
            st.grid(mat,p,texture(x,y),bone,[sign*.2,0,-1])
        # Larger locks start behind the gilded ear-drop. The photographic
        # negative spaces between the locks remain physically open at the ends.
        outlines=[
          ([(466,351),(469,396),(467,451),(463,507),(472,564),(492,624),(521,664)],
           [(484,354),(494,401),(487,457),(484,517),(487,573),(503,622),(521,664)]),
          ([(489,355),(494,399),(491,440),(496,484),(504,544),(524,600),(561,654),(591,677)],
           [(507,360),(513,400),(512,443),(515,489),(525,547),(548,600),(579,647),(591,677)]),
          ([(498,355),(514,401),(522,457),(538,511),(558,564),(592,618),(644,663)],
           [(506,355),(526,400),(538,456),(554,506),(574,559),(610,615),(644,663)]),
          ([(506,359),(524,396),(531,444),(545,491),(560,529),(574,548)],
           [(512,356),(530,392),(537,445),(551,487),(566,527),(574,548)])]
        for k,(a,b) in enumerate(outlines):
            t,u=param(43,15);a=curve(a,t);b=curve(b,t)
            xy=mix(a,b,u[:,:,None]);x,y=xy[:,:,0],xy[:,:,1]
            z=5+k*1.7+13*t+7*t*t+4*np.cos(4*t+.6*k)-1.4*np.sin(np.pi*u)
            p=coord(x,y,z)
            st.grid(mat,p,texture(x,y),'頭',[sign*.28,0,-1])
