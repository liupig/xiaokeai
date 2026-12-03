"""Tuck the visible front rim of the V11 undergroom behind the parted fringe."""
from pathlib import Path
import bpy
import numpy as np

out = Path(__file__).resolve().parent
cap = bpy.data.objects['靛色发根衬底']
mesh = cap.data
# Each column is one meridian of the authored cap. Resample along those
# meridians so the original ridges and the rear/crown surface stay continuous.
positions = np.array([vertex.co[:] for vertex in mesh.vertices]).reshape(90, 216, 3)
rows, columns, _ = positions.shape
t = np.linspace(0, 1, rows)
longitude = np.abs(np.linspace(-np.pi, np.pi, columns, endpoint=False))

def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)

# In the front and oblique views the exposed panel starts at 88% of
# the meridian, while the temple opening is confined to the last 4%.
front = 1 - smoothstep((longitude-.58)/.51)
temple = 1 - smoothstep((longitude-1.01)/.36)
trim = .126*front + .053*temple
center = np.array([-.004, .032, 1.688])
result = positions.copy()
for col in range(columns):
    if trim[col] == 0:
        continue
    # Keep the crown fixed and redistribute its lower rows smoothly.
    start = .66
    u = t - trim[col]*smoothstep((t-start)/(1-start))
    q = np.stack([np.interp(u,t,positions[:,col,k]) for k in range(3)],axis=1)
    # Turn the lip inward beneath the fiber bed. This depth is authored on
    # the head bone so the inset also follows expressions, poses and breeze.
    inset = temple[col]*smoothstep((t-.87)/.13)
    q[:,:2] -= .020*inset[:,None]*(q[:,:2]-center[:2])
    result[:,col] = q
mesh.vertices.foreach_set('co', result.astype('f').ravel())
mesh.update()
# Give each fringe lock its own recessed core in the newly opened band.
# This occludes rear fibers exactly where a lock has volume. The gaps
# between locks remain open and the fiber tips extend beyond the core.
group = bpy.data.collections['靛蓝 · 单根发丝']
guides = bpy.data.collections['靛蓝分缝长发']
for guide in guides.objects:
    if not guide.name.startswith('分缝刘海') or '丝梢' in guide.name:
        continue
    cross = np.array([vertex.co[:] for vertex in guide.data.vertices]).reshape(-1,36,3)
    centers = cross.mean(axis=1,keepdims=True)
    z = centers[:,0,2]
    envelope = smoothstep((z-1.665)/.038)*smoothstep((1.79-z)/.02)
    used = np.flatnonzero(envelope > .02)
    if not len(used):
        continue
    section = slice(max(0,used[0]-1),min(len(z),used[-1]+2))
    middle = centers[section]
    points = middle + (cross[section]-middle)*(.85*envelope[section,None,None])
    points[:,:,1] += .0013
    # These hidden cross-sections only supply depth. Keep both tapered ends
    # while using fewer rings and twelve sides in the runtime mesh.
    rings = np.unique(np.r_[np.arange(0,len(points),3), len(points)-1])
    points = points[rings,::3]
    ids = np.arange(points.shape[0]*points.shape[1]).reshape(points.shape[:2])
    next_ids = np.roll(ids,-1,axis=1)
    quads = np.stack((ids[:-1],next_ids[:-1],next_ids[1:],ids[1:]),axis=-1)
    name = '发根内衬 · '+guide.name
    core = bpy.data.meshes.new(name)
    core.from_pydata(points.reshape(-1,3).tolist(),[],quads.reshape(-1,4).tolist())
    core.materials.append(mesh.materials[0])
    core.polygons.foreach_set('use_smooth',np.ones(len(core.polygons),bool))
    core.update()
    obj = bpy.data.objects.new(name,core)
    group.objects.link(obj)
    obj.parent, obj.parent_type, obj.parent_bone = cap.parent, cap.parent_type, cap.parent_bone
    obj.matrix_parent_inverse = cap.matrix_parent_inverse.copy()
    obj['试衣可见'] = obj['着装可见'] = True
scene = bpy.context.scene
scene['眉眼版本'] = 'V12 · 刘海发际贴合'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'深蓝鲸女仆·发际贴合.blend'),compress=True)
