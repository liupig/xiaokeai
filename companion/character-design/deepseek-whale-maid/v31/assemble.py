"""Open the V30 authoring file in Blender, then install the fitted V31 shoes."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector

here = Path(__file__).resolve().parent
data = np.load(here / '鞋楦与绑定.npz')
scene = bpy.context.scene
armature = bpy.data.objects['小可爱 · 原始骨架']
old_slots = {'08_Heel_R', '08_Heel_L', '海蓝漆皮', '淡金扣', '深色鞋底',
             '墨蓝缎面', '鞋台压边', '鞋头 · 海军蓝漆皮'}
old = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render
       and any(m and m.name in old_slots for m in o.data.materials)
       and max((o.matrix_world @ Vector(v)).z for v in o.bound_box) < .38]
assert len(old) == 22
for obj in old:
    obj.hide_render = True
    obj.hide_viewport = True

collection = bpy.data.collections.new('漆皮舞鞋 · 制鞋与扣件')
scene.collection.children.link(collection)
materials = {}
for slot, (name, color, rough, metal, coat, anisotropy, tex) in json.loads(str(data['materials'])).items():
    mat = bpy.data.materials.new('舞鞋 · ' + name)
    mat.diffuse_color = [*color, 1]
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    shader = nodes.get('Principled BSDF')
    for channel, value in {'Base Color': [*color, 1], 'Metallic': metal, 'Roughness': rough,
                           'Coat Weight': coat, 'Coat Roughness': max(.16, rough-.05),
                           'Anisotropic': anisotropy,
                           'Sheen Weight': .30 if slot == '27' else .025}.items():
        shader.inputs[channel].default_value = value
    if tex >= 0:
        image = bpy.data.images.load(str(here / ('罗缎织纹.png' if slot == '27' else '蓝紫漆皮.png')))
        image.pack()
        node = nodes.new('ShaderNodeTexImage')
        node.image = image
        mat.node_tree.links.new(node.outputs['Color'], shader.inputs['Base Color'])
    materials[int(slot)] = mat

bones = data['bones'].tolist()
for i, part in enumerate(json.loads(str(data['objects'])), 1):
    key = str(i)
    mesh = bpy.data.meshes.new(part['name'])
    mesh.from_pydata((data[key+'p'][:, [0, 2, 1]] * .08).tolist(), [], data[key+'f'][:, ::-1].tolist())
    mesh.update()
    mesh.materials.append(materials[part['slot']])
    mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), bool))
    normal = data[key+'n'][:, [0, 2, 1]].copy()
    mesh.normals_split_custom_set_from_vertices(normal.tolist())
    uv = data[key+'uv'].copy()
    uv[:, 1] = 1 - uv[:, 1]
    indices = np.empty(len(mesh.loops), 'i')
    mesh.loops.foreach_get('vertex_index', indices)
    mesh.uv_layers.new(name='舞鞋 UV').data.foreach_set('uv', uv[indices].ravel())
    obj = bpy.data.objects.new(part['name'], mesh)
    collection.objects.link(obj)
    obj.parent = armature
    vertex_groups = {}
    for v, (ids, weights) in enumerate(zip(data[key+'ids'], data[key+'w'])):
        for bone_id, weight in zip(ids, weights):
            if weight <= 0:
                continue
            if bone_id not in vertex_groups:
                name = bones[bone_id]
                assert armature.data.bones[name].use_deform
                vertex_groups[bone_id] = obj.vertex_groups.new(name=name)
            vertex_groups[bone_id].add([v], float(weight), 'REPLACE')
    obj.modifiers.new('随脚面与脚踝变形', 'ARMATURE').object = armature

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(here / '深蓝鲸女仆·漆皮舞鞋.blend'), compress=True)
