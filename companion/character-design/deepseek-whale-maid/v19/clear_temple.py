"""Give the V18 temple fibers continuous clearance over the forehead extension."""
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

folder = Path(__file__).resolve().parent
head_center = np.array([0., .027])
body = bpy.data.objects['小可爱 · 原始身体及表情'].evaluated_get(bpy.context.evaluated_depsgraph_get())
extension = bpy.data.objects['刘海下 · 额顶延续面']

def tree(obj, polygons):
    return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices],
                                [p.vertices[:] for p in polygons])

surfaces = [tree(body, [p for p in body.data.polygons if p.material_index in (0, 103)]),
            tree(extension, extension.data.polygons)]
# Use horizontal radii through the temple. This includes the hidden forehead
# extension and the cheek, even where one mesh turns under the other.
angles = np.arange(-98, 99, 1)
heights = np.arange(1674, 1796, 1) * .001
skin = np.zeros((len(heights), len(angles)))
for i, a in enumerate(np.radians(angles)):
    dx, dy = np.sin(a), -np.cos(a)
    for j, z in enumerate(heights):
        origin = (*list(head_center + .16*np.array([dx,dy])), z)
        for surface in surfaces:
            hit = surface.ray_cast(origin, (-dx,-dy,0), .16)[0]
            if hit is not None:
                skin[j,i] = max(skin[j,i], np.linalg.norm(np.asarray(hit)[:2]-head_center))

def ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)

def comb(name):
    obj = bpy.data.objects[name]
    groom = obj.data
    original = np.empty((len(groom.curves),58,3), 'f')
    groom.position_data.foreach_get('vector', original.ravel())
    matrix = np.asarray(obj.matrix_world)
    world = original @ matrix[:3,:3].T + matrix[:3,3]
    xy = world[:,:,:2]-head_center
    radius = np.linalg.norm(xy, axis=2)
    a = np.degrees(np.arctan2(xy[:,:,0], -xy[:,:,1]))
    z = world[:,:,2]
    u = np.clip(a-angles[0],0,len(angles)-1.001)
    v = np.clip((z-heights[0])*1000,0,len(heights)-1.001)
    i,j = u.astype(int),v.astype(int)
    du,dv = u-i,v-j
    limit = ((1-dv)*((1-du)*skin[j,i]+du*skin[j,i+1])+
             dv*((1-du)*skin[j+1,i]+du*skin[j+1,i+1]))
    weight = (ease((abs(a)-17)/12)*ease((82-abs(a))/14)*
              ease((z-1.677)/.017)*ease((1.779-z)/.020))
    if name.startswith('鬓边'):
        # The short face-framing strands are a subset of the outer curl group.
        # Select them by their endpoints and path, independent of surviving indices.
        end=world[:,-1,:]
        weight *= ((end[:,2]>1.54)&(end[:,2]<1.67)&(end[:,1]<.04))[:,None]
    clearance = radius-limit
    deficit = np.maximum(0,.0028-clearance)*weight
    # Carry the lift a few samples past its peak so both ends blend into the
    # original path. Preserve the separation between hairs within each lock.
    regional = deficit.copy()
    for shift,factor in [(1,.90),(2,.68),(3,.43),(4,.20)]:
        regional[:,shift:] = np.maximum(regional[:,shift:],deficit[:,:-shift]*factor)
        regional[:,:-shift] = np.maximum(regional[:,:-shift],deficit[:,shift:]*factor)
    padded=np.pad(regional,((0,0),(2,2)),mode='edge')
    offset=(padded[:,:-4]+4*padded[:,1:-3]+6*padded[:,2:-2]+4*padded[:,3:-1]+padded[:,4:])/16
    offset *= ease((z-1.674)/.009)*ease((1.788-z)/.010)
    active=offset>1e-7
    delta=np.zeros_like(world)
    delta[:,:,:2] = xy/np.maximum(radius[:,:,None],.0001)*offset[:,:,None]
    adjusted=original.copy()
    adjusted[active]+=(delta[active] @ np.linalg.inv(matrix[:3,:3]).T).astype('f')
    groom.position_data.foreach_set('vector',adjusted.ravel())
    groom.update_tag()
    check=(abs(a)>30)&(abs(a)<59)&(z>1.703)&(z<1.726)
    if name.startswith('鬓边'):
        check &= weight>.6
    print(name,'affected fibers',active.any(1).sum(),'peak lift mm',round(offset.max()*1000,2),
          'clearance mm before/after',np.round(np.percentile(clearance[check],[1,10,50])*1000,2),
          np.round(np.percentile((clearance+offset)[check],[1,10,50])*1000,2),flush=True)

for name in ['鬓角 · 02 耳前鸢蓝','鬓角 · 耳前垂丝','鬓边与外卷 · 风中回梢']:
    comb(name)
assert bpy.context.scene['发丝总数']==30428
bpy.context.scene['眉眼版本']='V19 · 双侧额角发丝衔接'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'深蓝鲸女仆·鬓角衔接.blend'),compress=True)
