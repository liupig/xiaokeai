"""Apply the V32 stage settings to the editable V31 Blender master."""
from pathlib import Path
import json
import bpy

scene = bpy.context.scene
mask = bpy.data.node_groups['腰片内侧 · 底模遮挡']
cut, = [n for n in mask.nodes if n.type == 'MATH' and n.operation == 'LESS_THAN']
assert abs(cut.inputs[1].default_value-1.356) < .0001
cut.inputs[1].default_value = 1.426
skirt = json.loads(scene['动态裙摆'])
skirt['frontDrape'] = True
scene['动态裙摆'] = json.dumps(skirt, ensure_ascii=False)
chain = [f'Tail.{i}' for i in range(5)]
rig, = [o for o in scene.objects if o.type == 'ARMATURE' and all(o.pose.bones.get(k) for k in chain)]
assert all(rig.pose.bones[b].parent.name == a for a,b in zip(chain,chain[1:]))
scene['鲸尾自主游动'] = json.dumps({'bones':chain})
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).parent/'深蓝鲸女仆·中级版.blend'), compress=True)
