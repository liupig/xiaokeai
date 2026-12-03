"""Thin the existing V16 fringe and grade the cheek ends into the neck locks."""
from pathlib import Path
import bpy
import numpy as np

folder = Path(__file__).resolve().parent
group = bpy.data.collections['靛蓝 · 单根发丝']
rng = np.random.default_rng(18053)
t = np.linspace(0, 1, 58)


def ease(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def rank(values):
    order = np.argsort(values)
    ranks = np.empty(len(values))
    ranks[order] = (np.arange(len(values))+.5)/len(values)
    return ranks[:, None]


def retain(count, sort_key, fraction):
    # Stratify thinning over the width of the lock so its two edges survive.
    order = np.argsort(sort_key)
    mask = np.zeros(count, bool)
    for bin_indices in np.array_split(order, min(24, count)):
        keep = rng.choice(bin_indices, round(len(bin_indices)*fraction), replace=False)
        mask[keep] = True
    return mask


def trim_ends(q, amount):
    u = np.clip(t-amount*ease((t-.53)/.47), 0, 1)*(len(t)-1)
    j = np.minimum(u.astype(int), len(t)-2)
    a = (u-j)[..., None]
    rows = np.arange(len(q))[:, None]
    return (1-a)*q[rows, j]+a*q[rows, j+1]


def fringe(q, radii, mask):
    for ids in np.split(np.arange(len(q)),5):
        original = q[ids]
        across = rank(original[:,35,0])
        layer = rank(original[:,33,1])
        mask[ids] = retain(len(ids), original[:,35,0], .60)
        # Interleave a few full-length hairs with earlier tapered ends, letting
        # skin show between fine wisps at the brows.
        trim = (.009+.083*layer+.032*(1-np.cos(across*4.5*np.pi))*.5
                +.018*rng.random((len(ids),1)))
        shaped = trim_ends(original,trim)
        edge = ease((t-.46)/.54)
        shaped[:,:,0] += .00145*np.sin(4.5*np.pi*across+.8*t)*edge
        q[ids] = shaped
        radii[ids] *= 1-edge*(.28+.17*layer)


def cheek_section(q, radii, mask, ids, fraction, graduation):
    original = q[ids]
    side = np.sign(np.median(original[:,-1,0]))
    back = rank(original[:,38,1])
    across = rank(side*original[:,41,0])
    mask[ids] = retain(len(ids), original[:,38,1], fraction)
    # Back hairs pass progressively farther along the jaw, reaching the
    # measured front edge of the existing neck section (x ≈ 65 mm, y ≈ 16 mm).
    depth = back+.048*np.sin(6*np.pi*back+.30)*np.sin(np.pi*back)
    front_limit = .14 if graduation == 1 else .46
    follow = graduation*ease((depth-front_limit)/(.96-front_limit))
    shaped = trim_ends(original, (.006+.045*rng.random((len(ids),1))
                                  +.035*(1-back))*(1-follow))
    start = ease((t-.49)/.51)
    end = shaped[:,-1,:]
    delta_x = side*(.057+.009*back)-end[:,0:1]
    delta_y = .004+.014*back-end[:,1:2]
    delta_z = 1.600-.037*back-end[:,2:3]
    shaped[:,:,0] += start*follow*delta_x
    shaped[:,:,1] += start*follow*delta_y
    shaped[:,:,2] += start*follow*delta_z
    # Preserve the shared direction across the change of curvature at the
    # cheekbone, where the head-clearance projection bends the original paths.
    blend = (ease((t-.34)/.16)*(1-ease((t-.86)/.14)))[None,:,None]
    for _ in range(3):
        smoothed = (shaped[:,:-2]+2*shaped[:,1:-1]+shaped[:,2:])*.25
        shaped[:,1:-1] += (smoothed-shaped[:,1:-1])*blend[:,1:-1]
    q[ids] = shaped
    radii[ids] *= 1-ease((t-.44)/.55)*(.30+.20*across)


def thin(name, edit):
    obj = bpy.data.objects[name]
    old = obj.data
    size = len(old.curves)
    assert {a.name for a in old.attributes} == {'radius','position'}
    local = np.empty((size,58,3),'f')
    old.position_data.foreach_get('vector',local.ravel())
    radius = np.empty((size,58),'f')
    old.attributes['radius'].data.foreach_get('value',radius.ravel())
    matrix = np.array(obj.matrix_world)
    world = local @ matrix[:3,:3].T+matrix[:3,3]
    keep = np.ones(size,bool)
    edit(world,radius,keep)
    updated = (world-matrix[:3,3]) @ np.linalg.inv(matrix[:3,:3]).T
    data = bpy.data.hair_curves.new(name)
    data.add_curves([58]*int(keep.sum()))
    data.position_data.foreach_set('vector',updated[keep].astype('f').ravel())
    data.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',radius[keep].ravel())
    data.materials.append(old.materials[0])
    obj.data = data
    print(name,size,'->',int(keep.sum()),flush=True)
    return size-int(keep.sum())


def underlayer(q,r,m):
    for ids in np.split(np.arange(len(q)),2):
        cheek_section(q,r,m,ids,.55,1.0)


def main_layer(q,r,m):
    for ids in np.split(np.arange(len(q)),2):
        cheek_section(q,r,m,ids,.58,.77)


def short_wisps(q,r,m):
    for i in [2130,4480]:
        cheek_section(q,r,m,np.arange(i,i+220),.53,.32)


def tuck_existing_fringe_cores():
    # The V16 root cores continue too far down once the brow ends are thinned.
    # Retract and narrow their last few rings beneath the remaining fibers.
    for k in range(4,9):
        obj=bpy.data.objects[f'发根内衬 · 分缝刘海 {k:02d}']
        mesh=obj.data
        local=np.array([v.co[:] for v in mesh.vertices]).reshape(-1,16,3)
        m=np.array(obj.matrix_world)
        world=local@m[:3,:3].T+m[:3,3]
        u=np.linspace(0,1,len(world))
        p=u-.22*ease((u-.35)/.65)
        section=np.empty_like(world)
        for col in range(16):
            for axis in range(3):
                section[:,col,axis]=np.interp(p,u,world[:,col,axis])
        center=section.mean(axis=1,keepdims=True)
        weight=ease((u-.30)/.70)
        section=center+(section-center)*(1-.38*weight[:,None,None])
        section[:,:,1]+=.0013*weight[:,None]
        local=(section-m[:3,3]) @ np.linalg.inv(m[:3,:3]).T
        mesh.vertices.foreach_set('co',local.astype('f').ravel())
        mesh.update()


removed = thin('刘海 · 五组碎发',fringe)
removed += thin('鬓角 · 耳前垂丝',underlayer)
removed += thin('鬓角 · 02 耳前鸢蓝',main_layer)
removed += thin('鬓边与外卷 · 风中回梢',short_wisps)
tuck_existing_fringe_cores()
scene=bpy.context.scene
scene['发丝总数'] -= removed
assert scene['发丝总数']==sum(len(o.data.curves) for o in group.objects if o.type=='CURVES' and not o.hide_render)
scene['眉眼版本']='V18 · 轻刘海与颊侧渐层'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'深蓝鲸女仆·颊侧渐层.blend'),compress=True)
