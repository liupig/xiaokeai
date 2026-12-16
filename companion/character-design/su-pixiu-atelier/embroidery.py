"""Editable embroidery relief for the separate phoenix sample on plate 188."""
from pathlib import Path
import sys


def trace(reference,dest):
    import cv2
    import numpy as np
    from PIL import Image
    from scipy.spatial import Delaunay
    dest.mkdir(parents=True,exist_ok=True)
    photo=Image.open(reference).convert('RGB');photo.thumbnail((1220,1220),Image.LANCZOS)
    rgb=np.array(photo);h,w=rgb.shape[:2];a=rgb.astype('f')
    r,g,b=a.transpose(2,0,1)
    mask=np.uint8((r-b>11)&(r-g>1)&(g<235))
    mask[int(.97*h):]=0;mask[:,:int(.04*w)]=0;mask[:,int(.96*w):]=0
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    contours=[v[:,0] for v in contours if cv2.contourArea(v)>8]
    yy,xx=np.mgrid[2:h-2:5,2:w-2:5];inside=mask[yy,xx]>0
    pts=np.unique(np.vstack([np.column_stack((xx[inside],yy[inside]))]+[c[::3] for c in contours]),axis=0)
    faces=Delaunay(pts).simplices;corners=pts[faces];valid=np.ones(len(faces),bool)
    for k in [(1/3,1/3,1/3),(.48,.49,.03),(.49,.03,.48),(.03,.49,.48)]:
        pos=np.rint(np.sum(corners*np.array(k)[None,:,None],axis=1)).astype(int);valid&=mask[pos[:,1],pos[:,0]]>0
    faces=faces[valid];ids,indices=np.unique(faces,return_inverse=True);pts=pts[ids];faces=indices.reshape(-1,3)
    distance=cv2.distanceTransform(mask,cv2.DIST_L2,5)
    light=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype('f')/255
    ridge=np.clip(light-cv2.GaussianBlur(light,(0,0),2.8),-.12,.15)
    x,y=pts.T
    depth=.00022+.00125*np.minimum(distance[y,x]/7,1)**.65+.00115*ridge[y,x]
    xyz=np.column_stack(((x/(w-1)-.5)*.298,-depth,(.5-y/(h-1))*.298))
    uv=np.column_stack((x/(w-1),1-y/(h-1)))
    np.savez_compressed(dest/'thread.npz',xyz=xyz,faces=faces[:,::-1],uv=uv)
    Image.fromarray(rgb).save(dest/'phoenix-silk.png')
    gilt=np.clip((g-.38*r)/100,0,1)*np.clip((r-b)/32,0,1)
    y,x=np.mgrid[:h,:w];direction=np.sin(2.35*x+.8*np.sin(.016*y)+.68*y)
    weave=np.clip(.47+1.65*ridge+.075*direction,0,1)
    finish=np.stack((weave,.82-.47*gilt,.16+.72*gilt),2)
    Image.fromarray(np.uint8(np.clip(finish,0,1)*255)).save(dest/'phoenix-stitch.png')


def match_swatch(reference,preview,folder):
    import cv2
    import numpy as np
    from PIL import Image
    f=folder/'phoenix-silk.png';base=np.asarray(Image.open(f).convert('RGB')).astype('f')
    size=(base.shape[1],base.shape[0])
    target=np.array(Image.open(reference).convert('RGB').resize(size,Image.LANCZOS)).astype('f')
    lit=np.array(Image.open(preview).convert('RGB').resize(size,Image.LANCZOS)).astype('f')
    mask=((target[:,:,0]-target[:,:,2]>15)&(target[:,:,1]<223)).astype('f')
    smooth=lambda a:cv2.GaussianBlur(a,(0,0),2.1)
    residual=np.clip(np.log((target+13)/(lit+13)),-.48,.43)
    pigment=smooth(residual*mask[:,:,None])/np.maximum(smooth(mask)[:,:,None],.025)
    new=(base+13)*np.exp(.72*pigment)-13
    Image.fromarray(np.uint8(np.clip(new,0,255))).save(f)


def in_blender(folder,scene):
    import bpy,numpy as np
    from mathutils import Vector
    data=np.load(folder/'thread.npz')
    col=bpy.data.collections.new('188 · 独立绣样');scene.collection.children.link(col)
    mesh=bpy.data.meshes.new('金绛凤纹 · 绣缘与针面')
    mesh.from_pydata(data['xyz'].tolist(),[],data['faces'].tolist());mesh.update()
    uv=mesh.uv_layers.new(name='绣样坐标')
    ix=np.zeros(len(mesh.loops),dtype='i4');mesh.loops.foreach_get('vertex_index',ix)
    uv.data.foreach_set('uv',data['uv'][ix].astype('f').ravel())
    for f in mesh.polygons:f.use_smooth=True
    obj=bpy.data.objects.new('188 · 金绛凤纹绣样',mesh);col.objects.link(obj);obj.location=(5.2,0,.85)
    mat=bpy.data.materials.new('绯线与金线 · 凤纹针面');mat.use_nodes=True;mesh.materials.append(mat)
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new;bs=nodes.get('Principled BSDF')
    dye=nodes.new('ShaderNodeTexImage');dye.image=bpy.data.images.load(str(folder/'phoenix-silk.png'))
    stitch=nodes.new('ShaderNodeTexImage');stitch.image=bpy.data.images.load(str(folder/'phoenix-stitch.png'));stitch.image.colorspace_settings.name='Non-Color'
    sep=nodes.new('ShaderNodeSeparateColor');link(stitch.outputs['Color'],sep.inputs[0]);link(dye.outputs[0],bs.inputs['Base Color'])
    link(sep.outputs['Green'],bs.inputs['Roughness']);link(sep.outputs['Blue'],bs.inputs['Metallic'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00032;bump.inputs['Strength'].default_value=.47
    link(sep.outputs['Red'],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    bs.inputs['Anisotropic'].default_value=.63;bs.inputs['Sheen Weight'].default_value=.10;bs.inputs['Specular IOR Level'].default_value=.20
    solid=obj.modifiers.new('针脚厚度','SOLIDIFY');solid.thickness=.00024
    data=bpy.data.cameras.new('188 · 凤纹方幅');cam=bpy.data.objects.new(data.name,data);col.objects.link(cam)
    cam.location=(5.2,-1.3,.85);cam.rotation_euler=(obj.location-cam.location).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO';data.ortho_scale=.298;cam['参考画幅']=[680,680]
    for n,pos,power,size in [('针面柔光',(5.03,-.39,1.28),2.52,.43),('金线补光',(5.61,-.22,.97),1.344,.54)]:
        lamp=bpy.data.lights.new(n,'AREA');lamp.energy=power;lamp.shape='DISK';lamp.size=size
        ob=bpy.data.objects.new(n,lamp);col.objects.link(ob);ob.location=pos
        ob.rotation_euler=(Vector(obj.location)-ob.location).to_track_quat('-Z','Y').to_euler()
    swatch=bpy.data.scenes.new('188 · 独立凤纹绣样')
    swatch.collection.children.link(col);swatch.camera=cam;swatch.world=scene.world
    swatch.render.engine='CYCLES';swatch.cycles.samples=24;swatch.cycles.use_denoising=True
    swatch.render.resolution_x=1200;swatch.render.resolution_y=1200;swatch.render.resolution_percentage=100
    swatch.view_settings.view_transform=scene.view_settings.view_transform
    swatch.view_settings.exposure=scene.view_settings.exposure


if __name__=='__main__':
    trace(Path(sys.argv[1]),Path(sys.argv[2]))
    if len(sys.argv)>3:match_swatch(Path(sys.argv[1]),Path(sys.argv[3]),Path(sys.argv[2]))
