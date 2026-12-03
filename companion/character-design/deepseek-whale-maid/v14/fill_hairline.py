"""Extend the forehead into the hollow under the original V12 fringe."""
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

out=Path(__file__).resolve().parent
body=bpy.data.objects['小可爱 · 原始身体及表情']
cap=bpy.data.objects['靛色发根衬底']
base=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
source=base.data
source.calc_loop_triangles()
positions=np.array([base.matrix_world @ v.co for v in source.vertices])
triangles=[t for t in source.loop_triangles if t.material_index in (0,103)]
skull=BVHTree.FromPolygons(positions,[t.vertices[:] for t in triangles],all_triangles=True)
facial=[t for t in triangles if t.material_index==0]
forehead=BVHTree.FromPolygons(positions,[t.vertices[:] for t in facial],all_triangles=True)
source_uv=source.uv_layers.active.data

# Sample the existing face texture at the nearest point of the donor forehead.
def skin_sample(point):
    hit,_,index,_=forehead.find_nearest(point)
    tri=facial[index]
    a,b,c=positions[list(tri.vertices)]
    u,v=np.linalg.lstsq(np.stack([b-a,c-a],axis=1),np.asarray(hit)-a,rcond=None)[0]
    weights=np.maximum([1-u-v,u,v],0)
    weights/=weights.sum()
    uv=weights @ np.array([source_uv[i].uv[:] for i in tri.loops])
    normal=weights @ np.array([source.corner_normals[i].vector[:] for i in tri.loops])
    world_normal=normal @ np.linalg.inv(np.array(base.matrix_world)[:3,:3])
    return uv,world_normal/np.linalg.norm(world_normal)

def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

center=np.array([0.,.027,1.681])
matrix=np.array(cap.matrix_world)
reference_center=matrix[:3,:3] @ [-.004,.032,1.688]+matrix[:3,3]
axes=matrix[:3,:3] @ np.diag([.103*.971,.101*.966,.113*.972])
inverse=np.linalg.inv(axes)
origin=inverse @ (center-reference_center)
angles=np.arange(-68,69,2)
elevations=np.arange(4,82,2)
points=[];uv=[];skin_normals=[];shading_blend=[]
for e in elevations:
    for az in angles:
        yaw,pitch=np.radians([az,e])
        d=np.array([np.sin(yaw)*np.cos(pitch),-np.cos(yaw)*np.cos(pitch),np.sin(pitch)])
        hit,_,_,radius=skull.ray_cast(center,d)
        if hit is None:raise ValueError((az,e))
        # The inset guide bounds the space available inside the original groom.
        ray=inverse @ d
        a=ray@ray;b=ray@origin
        envelope=(-b+np.sqrt(b*b-a*(origin@origin-1)))/a
        weight=smooth((e-5)/25)*smooth((80-e)/20)*smooth((60-abs(az))/25)
        displacement=weight*max(0.,envelope+.002-radius)-.00045
        points.append(center+d*(radius+displacement))
        tex,normal=skin_sample(hit)
        uv.append(tex)
        skin_normals.append(normal)
        shading_blend.append(weight*smooth((e-25)/35)*.6)
points=np.array(points);uv=np.array(uv)
# Bury the perimeter in the actual head; the visible surface rises out of
# the donor skin, and is rigid on the same head bone during upward head poses.
local=(points-matrix[:3,3]) @ np.linalg.inv(matrix[:3,:3]).T
ids=np.arange(len(points)).reshape(len(elevations),len(angles))
a,b,c,d=ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]
faces=np.stack([a,b,c,a,c,d],axis=-1).reshape(-1,3)
mesh=bpy.data.meshes.new('刘海下 · 额顶延续面')
mesh.from_pydata(local.tolist(),[],faces.tolist())
mesh.materials.append(bpy.context.scene['原脸微调0'])
mesh.uv_layers.new(name='原脸肤色').data.foreach_set('uv',uv[faces].astype('f').ravel())
mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
mesh.update()
# Continue the original face's painted lighting and split normals across the
# overlap. Only blend toward the new geometric normals high inside the hair.
normals=np.array(skin_normals) @ matrix[:3,:3]
normals/=np.linalg.norm(normals,axis=1,keepdims=True)
f=np.asarray(shading_blend)[:,None]
normals=normals*(1-f)+np.array([vertex.normal[:] for vertex in mesh.vertices])*f
normals/=np.linalg.norm(normals,axis=1,keepdims=True)
mesh.normals_split_custom_set_from_vertices(normals.tolist())
obj=bpy.data.objects.new(mesh.name,mesh)
bpy.data.collections['靛蓝 · 单根发丝'].objects.link(obj)
obj.parent=cap.parent;obj.parent_type=cap.parent_type;obj.parent_bone=cap.parent_bone
obj.matrix_parent_inverse=cap.matrix_parent_inverse.copy()
obj['donor_material_index']=0
obj['试衣可见']=obj['着装可见']=True
scene=bpy.context.scene
scene['眉眼版本']='V14 · 蓬松刘海与发际填补'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'深蓝鲸女仆·蓬松发际.blend'),compress=True)
