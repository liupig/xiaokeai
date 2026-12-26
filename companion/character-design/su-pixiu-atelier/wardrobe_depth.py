"""Front depth bounds from the actual garment and skin triangles, in native PMX space."""
import numpy as np
from scipy.ndimage import gaussian_filter,distance_transform_edt,map_coordinates,minimum_filter

class FrontDepth:
    def __init__(self,points,faces):
        self.x0=-2.45;self.y0=11.3;self.scale=70.
        width=346;height=553
        zbuf=np.full((height,width),np.inf,dtype='f')
        tr=points[faces].copy()
        tr[:,:,0]=(tr[:,:,0]-self.x0)*self.scale
        tr[:,:,1]=(tr[:,:,1]-self.y0)*self.scale
        low=tr[:,:,:2].min(1);high=tr[:,:,:2].max(1)
        active=(low[:,0]<width)&(high[:,0]>=0)&(low[:,1]<height)&(high[:,1]>=0)
        for tri,lo,hi in zip(tr[active],low[active],high[active]):
            x0,y0=np.maximum(0,np.floor(lo).astype(int));x1,y1=np.minimum([width-1,height-1],np.ceil(hi).astype(int))
            A=tri[0];b=tri[1]-A;c=tri[2]-A;det=b[0]*c[1]-b[1]*c[0]
            if abs(det)<1e-7:continue
            y,x=np.ogrid[y0:y1+1,x0:x1+1];dx=x-A[0];dy=y-A[1]
            u=(dx*c[1]-dy*c[0])/det;v=(b[0]*dy-b[1]*dx)/det
            hit=(u>=-.0001)&(v>=-.0001)&(u+v<=1.0001)
            out=zbuf[y0:y1+1,x0:x1+1];np.minimum(out,np.where(hit,A[2]+b[2]*u+c[2]*v,np.inf),out=out)
        missing=~np.isfinite(zbuf)
        dist,nearest=distance_transform_edt(missing,return_indices=True);closest=zbuf[tuple(nearest)]
        safe=minimum_filter(closest,3,mode='nearest')
        self.dist=dist.astype('f')/self.scale
        self.depth=np.minimum(safe,gaussian_filter(closest,2.3))+.75*np.clip((dist-1)/16,0,3)**1.5
    def outside(self,x,y):
        return map_coordinates(self.dist,[(y-self.y0)*self.scale,(x-self.x0)*self.scale],order=1,mode='nearest')
    def read(self,x,y):
        return map_coordinates(self.depth,[(y-self.y0)*self.scale,(x-self.x0)*self.scale],order=1,mode='nearest')

def smooth_min(a,b,k=.035):
    return np.minimum(a,b)-k*np.log1p(np.exp(-np.abs(a-b)/k))
