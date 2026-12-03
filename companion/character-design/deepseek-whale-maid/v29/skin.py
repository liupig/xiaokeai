"""Paint the exposed skin and hosiery in rest-space, using the V28 mesh UVs."""
from pathlib import Path
import importlib.util
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.interpolate import PchipInterpolator

here = Path(__file__).resolve().parent
project = here.parent
spec = importlib.util.spec_from_file_location('pmx', project.parents[1]/'tools/mmd_tools/core/pmx/__init__.py')
pmx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pmx)
model = pmx.load(str(next((project/'v28/runtime').glob('*.pmx'))))
xyz = np.asarray([v.co for v in model.vertices], dtype='float32')
normals = np.asarray([v.normal for v in model.vertices], dtype='float32')
uv = np.asarray([v.uv for v in model.vertices], dtype='float32')
faces = np.asarray(model.faces)
levels = [120,160,195,225,255,295,340]
# Rendered sRGB ramp at the front of the calf under the model-review stage lights.
response = [140,183,207,220,229,237,243]

def bell(value, center, width):
    return np.exp(-0.5*((value-center)/width)**2)

def paint_field(faces, field, size):
    pixels = uv*(size-1)
    img = np.zeros((size,size,3),'f')
    covered = np.zeros((size,size),bool)
    for triangle in faces:
        a,b,c = pixels[triangle]
        lo = np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c)).astype(int))
        hi = np.minimum(size-1,np.floor(np.maximum(np.maximum(a,b),c)).astype(int))
        if (lo>hi).any(): continue
        dx,dy = b-a
        ex,ey = c-a
        det = dx*ey-dy*ex
        if abs(det)<1e-6: continue
        y,x = np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
        t = ((x-a[0])*ey-(y-a[1])*ex)/det
        s = ((y-a[1])*dx-(x-a[0])*dy)/det
        take = (t>=-1e-5)&(s>=-1e-5)&(s+t<=1.00001)
        i,j = y[take],x[take]
        v0,v1,v2 = field[triangle]
        img[i,j] = v0+t[take,None]*(v1-v0)+s[take,None]*(v2-v0)
        covered[i,j] = True
    nearest = distance_transform_edt(~covered,return_distances=False,return_indices=True)
    return img[tuple(nearest)]

def stocking():
    # Front-view sampling stations, from the toe to the soft penumbra under the hem.
    height = [0,1.2,2.1,3.0,4.6,5.7,6.4,7.1,7.7,8.5,9.6,10.0,10.35,10.65,11.1,15.8]
    targets = [[211,193,218],[205,185,210],[200,182,205],[209,187,210],
               [211,186,207],[215,191,212],[208,184,205],[193,171,195],
               [193,170,194],[204,180,201],[207,184,205],[203,179,201],
               [192,167,191],[176,149,176],[168,143,169],[180,154,180]]
    y=xyz[:,1]
    center=PchipInterpolator(height,np.array(targets),axis=0)(np.clip(y,0,15.8))
    # Thin fabric picks up skin at the knee. Edge light turns softly towards lilac.
    side = normals[:,0]**2
    back = np.maximum(normals[:,2],0)
    front = np.maximum(-normals[:,2],0)
    center += side[:,None]*[-8,-5,4] + back[:,None]*[-5,-4,-1]
    center += (bell(y,5.6,1.55)*front**2)[:,None]*[2,2,3]
    return np.interp(center,response,levels)

def tint_skin(mat_name,texture,group):
    im=np.array(Image.open(texture).convert('RGBA'))
    size=im.shape[0]
    assert size==im.shape[1]
    x,y,z=xyz.T
    if mat_name=='Face_':
        cheek=bell(abs(x),.48,.20)*bell(y,20.53,.17)*bell(z,-.33,.37)
        nose=bell(x,0,.12)*bell(y,20.43,.13)*bell(z,-.56,.2)
        center=bell(x,0,.36)*bell(y,20.51,.48)
        gain=np.broadcast_to([1.025,.780,.829],xyz.shape).copy()
        socket=bell(abs(x),.48,.16)*bell(y,20.66,.10)
        gain+=cheek[:,None]*[-.027,-.082,-.053]+nose[:,None]*[.027,-.018,-.045]
        gain-=socket[:,None]*[.028,.030,.025]
        tip=bell(x,0,.066)*bell(y,20.45,.047)*bell(z,-.59,.1)
        nostril=bell(abs(x),.062,.038)*bell(y,20.366,.029)
        gain+=tip[:,None]*[.08,.055,.033]-nostril[:,None]*[.065,.076,.07]
        gain+=center[:,None]*[.012,.028,.012]
    else:
        hand=np.clip((abs(x)-5.2)/1.5,0,1)
        shoulder=bell(abs(x),1.95,.72)*bell(y,18.30,1.)
        gain=np.broadcast_to([1.025,.787,.818],xyz.shape).copy()
        gain+=hand[:,None]*[.012,-.034,-.024]+shoulder[:,None]*[.018,-.018,-.018]
    field=paint_field(group,gain,768)
    gain=cv2.resize(field,(size,size),interpolation=cv2.INTER_LINEAR)
    im[:,:,:3]=np.clip(np.rint(im[:,:,:3]*gain),0,255).astype('uint8')
    return Image.fromarray(im)

start=0
for mat in model.materials:
    count=mat.vertex_count//3
    group=faces[start:start+count]
    start+=count
    if mat.name in ('Face_','QingyiTorso','Up_Skin'):
        tint_skin(mat.name,model.textures[mat.texture].path,group).save(here/(mat.name+'.png'))
    elif mat.name=='Down_Skin':
        rgb=paint_field(group,stocking(),1536)
        Image.fromarray(np.uint8(np.rint(np.clip(rgb,0,255)))).save(here/'Down_Skin.png')
Image.new('RGB',(16,16),(248,177,185)).save(here/'Up_Nail.png')
