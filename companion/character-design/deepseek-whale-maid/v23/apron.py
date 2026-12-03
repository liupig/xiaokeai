"""Fit the apron opening and skirt waistband to the existing sash in V22."""
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


def smooth(value):
    value = np.clip(value, 0, 1)
    return value**2 * (3 - 2 * value)


def fitted(obj):
    obj = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array([obj.matrix_world @ v.co for v in obj.data.vertices])


rig = bpy.data.objects['小可爱 · 原始骨架']
sash = bpy.data.objects['珍珠缎 · 褶腰带']
proxy = sash.modifiers[0].object
sash_group, = sash.vertex_groups
sash_bone, = {c.subtarget for c in proxy.pose.bones[sash_group.name].constraints
               if getattr(c, 'subtarget', '')}
print('Sash and apron seam bone:', sash_bone, flush=True)

# The rolled bottom edge gives the actual cross-section, including its folds.
edge = fitted(bpy.data.objects['缎带卷边 0'])
origin = (edge[:, :2].min(0) + edge[:, :2].max(0)) / 2
edge_xy = edge[:, :2] - origin
angles = np.arctan2(edge_xy[:, 1], edge_xy[:, 0])
sector = np.linspace(-np.pi, np.pi, 181)
radius = np.array([np.median(np.linalg.norm(edge_xy[(angles >= a) & (angles < b)], axis=1))
                   if np.any((angles >= a) & (angles < b)) else np.nan
                   for a, b in zip(sector[:-1], sector[1:])])
valid = np.isfinite(radius)
sector = (sector[1:] + sector[:-1]) / 2

names = [sash_bone, '下半身', '左足D', '右足D']
bones = [rig.pose.bones[n] for n in names]
deform = np.array([rig.matrix_world @ b.matrix @ b.bone.matrix_local.inverted() for b in bones])

for name in ['02_钟形外裙', '04_绣鲸围裙', '05_围裙抽褶']:
    obj = bpy.data.objects[name]
    points = fitted(obj)
    z = points[:, 2].copy()
    if name == '05_围裙抽褶':
        # The frill's first column is its seam allowance. Match it to the
        # rounded apron edge and slide it just under the facing to hide gaps.
        rows = points.reshape(-1, 22, 3)
        for row in rows:
            _, index, _ = apron_edge.find((row[0, 0], row[0, 2], 0))
            delta = apron_border[index, 1] - row[0, 1]
            row[:, 1] += delta + .001
            row[:, [0, 2]] -= np.linspace(.13, 0, len(row))[:, None] * (row[-1, [0, 2]] - row[0, [0, 2]])
    if name != '02_钟形外裙':
        for point in points:
            hit, _, _, _ = skirt_surface.ray_cast((point[0], -.6, point[2]), (0, 1, 0))
            if hit is not None:
                point[1] = min(point[1], hit.y - (.005 if name == '04_绣鲸围裙' else .0028))
    if name == '04_绣鲸围裙':
        grid = points.reshape(-1, 161, 3)
        apron_border = np.vstack((grid[:, 0], grid[-1], grid[:, -1])).copy()
        apron_edge = KDTree(len(apron_border))
        for i, point in enumerate(apron_border):
            apron_edge.insert((point[0], point[2], 0), i)
        apron_edge.balance()
    offset = points[:, :2] - origin
    distance = np.linalg.norm(offset, axis=1)
    belt_radius = np.interp(np.arctan2(offset[:, 1], offset[:, 0]),
                            sector[valid], radius[valid], period=2 * np.pi)
    apron = name.startswith(('04_', '05_'))
    tuck = smooth((z - 1.220) / .019)
    inside = belt_radius - (.002 if apron else .005)
    target = inside if apron else np.minimum(distance, inside)
    points[:, :2] += (tuck * (target - distance) / distance)[:, None] * offset
    if apron:
        points[:, 2] += .006 * tuck
    else:
        skirt_surface = BVHTree.FromPolygons(points, [tuple(p.vertices) for p in obj.data.polygons])

    # Use a pelvis-only band between the sewn upper panel and the swinging hem.
    # Both pieces have the identical transform on either side of the export seam.
    sewn = smooth((z - 1.199) / .034)
    legs = smooth((1.175 - z) / .157)
    left = smooth(.5 + points[:, 0] / .128)
    weights = np.column_stack((sewn, 1 - sewn - legs, legs * left, legs * (1 - left)))
    skin = np.einsum('nk,kij->nij', weights, deform)
    rest = np.linalg.solve(skin[:, :3, :3], (points - skin[:, :3, 3])[:, :, None])[:, :, 0]
    local = np.array(obj.matrix_world.inverted())
    rest = rest @ local[:3, :3].T + local[:3, 3]
    obj.data.vertices.foreach_set('co', rest.astype('f').ravel())
    obj.vertex_groups.clear()
    for col, bone in enumerate(names):
        group = obj.vertex_groups.new(name=bone)
        full = np.where(weights[:, col] == 1)[0]
        if len(full):
            group.add(full.tolist(), 1., 'REPLACE')
        for row in np.flatnonzero((weights[:, col] > 0) & (weights[:, col] < 1)):
            group.add([int(row)], float(weights[row, col]), 'REPLACE')
    obj.data.update()
    # Older Xiaokeai clients enable the thigh cage per PMX material. Give the
    # sewn triangles their own draw slot with exactly the same finish and atlas.
    fabric = obj.material_slots[0].material.copy()
    fabric.name = obj.material_slots[0].material.name + ' · 固定裙头'
    obj['固定裙头材质'] = fabric
    obj['固定裙头高度'] = 1.185

bpy.context.scene['眉眼版本'] = 'V23 · 鲸纹围裙缝腰'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).with_name('深蓝鲸女仆·围裙缝腰.blend')), compress=True)
