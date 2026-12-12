"""Prove the saved portrait matches the release mesh and its original facial rig."""
from collections import Counter
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.kdtree import KDTree

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from portrait import choose_face, study
from foundation import body, rig, scene, coordinates, show

mesh = body.data
assert mesh == study.data and mesh.library == rig.data.library
assert all(o.modifiers.get('静态笑容 · 原表情') is None for o in (body, study))
with bpy.data.libraries.load(bpy.path.abspath(mesh.library.filepath), link=True) as (names, dst):
    dst.objects = [n for n in names.objects if n.endswith(('strapless-edit_arm', 'strapless-edit_mesh'))]
native_arm = next(o for o in dst.objects if o.type == 'ARMATURE')
donor = next(o for o in dst.objects if o.type == 'MESH')
for name in ('頭', '首', '左目', '右目'):
    assert np.allclose(rig.pose.bones[name].matrix_basis, native_arm.pose.bones[name].matrix_basis, atol=1e-7)
assert len(mesh.shape_keys.key_blocks) == 136
mesh.calc_loop_triangles()
xyz = coordinates(mesh)
kinds = np.empty(len(mesh.loop_triangles), np.int32)
mesh.loop_triangles.foreach_get('material_index', kinds)
tri = np.empty((len(kinds), 3), np.int32)
mesh.loop_triangles.foreach_get('vertices', tri.ravel())

total = 0
with np.load(root.parent/'work/tmp/v8-release.npz') as release:
    for index in range(13):
        name = donor.material_slots[index].material.name
        src = release[name]
        unique, ids = np.unique(src.reshape(-1,3), axis=0, return_inverse=True)
        tree = KDTree(len(unique))
        for j, point in enumerate(unique):
            tree.insert(point, j)
        tree.balance()
        faces = tri[kinds == index]
        assert len(faces) == len(src), name
        local = {}
        for vertex in np.unique(faces):
            _, j, distance = tree.find(xyz[vertex])
            assert distance < .000001, (name, vertex, distance)
            local[int(vertex)] = j
        expected = Counter(tuple(sorted(face)) for face in ids.reshape(-1, 3))
        actual = Counter(tuple(sorted(local[int(j)] for j in face)) for face in faces)
        assert actual == expected, name
        total += len(src)
assert total == 7098

def feature(kind):
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    ids = np.unique([j for poly in evaluated.polygons if poly.material_index == kind for j in poly.vertices])
    return coordinates(evaluated)[ids]

for mode in ('base', 'dressed'):
    show(mode)
    choose_face(True)
    for i in range(13):
        assert study.material_slots[i].material == body.material_slots[i].material == donor.material_slots[i].material
    before = feature(0)
    choose_face(False)
    assert np.array_equal(feature(0), before)
    assert all(body.material_slots[i].material == study.material_slots[i].material for i in range(13))

eye = rig.pose.bones['左目']
neutral = eye.rotation_quaternion.copy()
before = feature(10)
eye.rotation_quaternion = neutral @ Quaternion(Vector((0,0,1)), .17)
bpy.context.view_layer.update()
assert np.linalg.norm(feature(10) - before, axis=1).max() > .002
eye.rotation_quaternion = neutral
bpy.context.view_layer.update()
for keyname, part in [('まばたき',4), ('あ',8)]:
    key = mesh.shape_keys.key_blocks[keyname]
    old = key.value
    before = feature(part)
    key.value = .82
    mesh.shape_keys.update_tag()
    scene.frame_set(scene.frame_current)
    assert np.linalg.norm(feature(part) - before, axis=1).max() > .001
    key.value = old
    mesh.shape_keys.update_tag()
    scene.frame_set(scene.frame_current)
    assert np.max(abs(feature(part) - before)) < .0002
print('PASS 7098 release triangles, 13 materials, native head transform, both wardrobes and palettes, 136 keys, blink, mouth and gaze.')
