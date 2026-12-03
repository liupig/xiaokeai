"""Sample continuous fabric and hair swatches from the approved front elevation."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
here=Path(__file__).resolve().parent
im=np.array(Image.open(sys.argv[1]).convert('RGB'),float)
def sample(x,y):
    x,y=np.broadcast_arrays(x,y)
    return np.stack([map_coordinates(im[:,:,k],[y,x],order=1) for k in range(3)],-1)
def save(name,col):
    Image.fromarray(np.uint8(np.clip(col,0,255))).save(here/(name+'.png'))
v,u=np.meshgrid(np.linspace(0,1,640),np.linspace(0,1,512),indexing='ij')
def rail(vals):
    return np.interp(v,np.linspace(0,1,len(vals)),vals)
# The swatch follows the painted hair direction across its full length.
y=rail([53,65,80,95,107]);x=rail([457,456,458,459,459])+(u-.5)*rail([17,22,21,16,11])
color=sample(x,y)
grain=(2.8*np.sin(182*u+.8*np.sin(7*v))+1.7*np.sin(410*u+v))[...,None]
broad=.84+.22*np.cos((u-.48)*2*np.pi)+.08*np.sin(v*11)
save('indigo-strands',color*broad[...,None]+grain)
# Bodice front is fitted from the reference pattern; underarms and back are silk.
y=176+v*167
width=np.interp(y,[176,187,202,225,250,270,290,305,325,343],[22,34,48,58,62,54,48,45,50,58])
a=(u-.5)*2*np.pi
x=463+width*np.sin(a)
front=sample(x,y)
navy=np.array([49.,47.,104.])+np.cos(14*a+v*3)[...,None]*4
weight=np.clip((np.cos(a)-.13)/.43,0,1)*np.clip((y-181)/13,0,1)*np.clip((309-y)/8,0,1)
save('tailored-bodice',front*weight[...,None]+navy*(1-weight[...,None]))
y=238+v*155
cx=np.interp(y,[238,255,270,290,315,340,365,393],[548,549,549,550,560,574,590,597])
w=np.interp(y,[238,256,278,293,330,359,380,393],[14,18,17,11,14,17,14,8])
color=sample(cx+w*np.sin(a)*.74,y)
bad=np.clip((color[:,:,0]-color[:,:,2]+42)/35,0,1)
color=color*(1-bad[...,None])+navy*bad[...,None]
save('indigo-sleeves',color)

def bangmap(u,v):
    x=458+53*np.sin((u-.5)*np.pi)
    top=97-52*np.sqrt(np.maximum(0,1-((x-458)/53)**2))
    low=np.interp(x,[405,409,414,420,424,428,431,435,440,442,445,448,451,453,457,460,463,466,469,472,475,477,480,484,489,493,496,499,502,506,511],
       [132,143,146,137,122,117,117,104,88,88,108,114,120,117,119,116,118,108,95,83,92,99,106,110,115,113,123,139,141,138,128])
    return x,top+(low-top)*v
v,u=np.meshgrid(np.linspace(0,1,512),np.linspace(0,1,1024),indexing='ij')
x,y=bangmap(u,v);rgb=sample(x,y)
columns=np.arange(405,512)
edge=[]
for xx in columns:
    strand=im[:,:,2]-im[:,:,0]
    limit=150 if xx<426 or xx>492 else 124
    edge.append(next((yy for yy in range(82,limit) if (strand[yy:yy+3,xx]<5).all()),limit))
from scipy.ndimage import median_filter,gaussian_filter1d
edge=gaussian_filter1d(median_filter(np.array(edge,dtype=float),3),.85)
tips=np.interp(columns,[405,410,416,422,424,427,430,491,493,497,500,506,511],[120,132,140,146,147,129,150,150,134,145,140,132,119])
edge=np.minimum(edge,tips)
np.save(here/'fringe-edge.npy',edge)
crest=97-52*np.sqrt(np.maximum(0,1-((x-458)/53)**2))
y=crest+(np.interp(x,columns,edge)-crest)*v
rgb=sample(x,y)
# Carry the hair pigment up to the finely pointed silhouette without including skin pixels.
from scipy.ndimage import distance_transform_edt
ok=((rgb[:,:,2]-rgb[:,:,0])>18)&((rgb[:,:,2]-rgb[:,:,1])>10)
ij=distance_transform_edt(~ok,return_indices=True,return_distances=False)
save('fringe-pigment',rgb[tuple(ij)])
