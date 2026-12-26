"""Unwrap individual illustrated textile panels to full-resolution UV charts."""
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from model import curve, mix, param

PI=np.pi


def rails(left,right,t,u):
    return mix(curve(left,t),curve(right,t),u[...,None])


def profile(keys,t):
    return curve(keys,t)


class Atelier:
    def __init__(self,st):
        self.st=st

    @lru_cache(None)
    def plate(self,n):
        return np.array(Image.open(self.st.refs[n]).convert('RGB'))

    def colors(self,index,xy):
        src=self.plate(index)
        width,height=(683,1024) if src.shape[0]>src.shape[1] else (680,680)
        px=(xy[...,0]*src.shape[1]/width).astype('f')
        py=(xy[...,1]*src.shape[0]/height).astype('f')
        return cv2.remap(src,px,py,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)

    def textile(self,name,slug,index,chart,role='silk',size=(480,960),alpha=1.,gain=1.):
        t,u=param(size[1],size[0])
        colors=self.colors(index,chart(t,u)).astype(float)
        if role=='red':
            red,green,blue=colors.transpose(2,0,1)
            valid=(red>green*1.37)&(red>blue*1.16)&(green<176)
            if valid.any():
                near=distance_transform_edt(~valid,return_distances=False,return_indices=True)
                colors[~valid]=colors[tuple(near)][~valid]
        colors=np.uint8(np.clip(colors*gain,0,255))
        file=slug+'.png'
        Image.fromarray(colors).save(self.st.tex/file)
        return self.st.material(name,file,alpha=alpha,gloss=.10)

    def mesh(self,material,shape,weights,out,rows=45,cols=25):
        t,u=param(rows,cols);p=shape(t,u)
        w=weights(p,t,u) if callable(weights) else weights
        self.st.grid(material,p,np.stack((u,t),-1),w,out(p,t,u) if callable(out) else out)
        return p


def strip(l,r):
    return lambda t,u:rails(l,r,t,u)


def elliptic(st,mat,center,scale,weight,sides=19):
    t,u=param(13,sides+1)
    offsets=np.stack((np.sin(t*PI)*np.cos(2*PI*u),np.cos(t*PI),np.sin(t*PI)*np.sin(2*PI*u)),2)*np.array(scale)
    st.grid(mat,np.asarray(center)+offsets,np.stack((u,t),2),weight,offsets)
