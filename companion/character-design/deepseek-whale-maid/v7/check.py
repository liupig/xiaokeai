"""Check the saved head in both wardrobes and through live donor deformations."""
from pathlib import Path
import sys,bpy,numpy as np
from mathutils import Quaternion,Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'v6'))
from foundation import show,body,rig,scene,coordinates
study=bpy.data.objects['试衣底模 · 小可爱']
group=bpy.data.collections['靛蓝分缝长发']
assert body.data==study.data and body.data.library==rig.data.library and not body.data.library.is_missing
assert len(body.data.shape_keys.key_blocks)==136
for mode in ('base','dressed'):
    show(mode)
    assert all(o.visible_get() and not o.hide_render and o.parent_bone=='頭' for o in group.objects)
    assert bpy.data.objects['试衣盘髻'].hide_render
for idx in (0,3,4,5,10,11,12):assert study.material_slots[idx].material==body.material_slots[idx].material
assert study.material_slots[11].material==study.material_slots[5].material
head=rig.pose.bones['頭'];fringe=group.objects['分缝刘海 08'];old=head.rotation_quaternion.copy()
v=fringe.matrix_world@fringe.data.vertices[-10].co
head.rotation_quaternion=old@Quaternion(Vector((0,1,0)),.24);bpy.context.view_layer.update()
assert ((fringe.matrix_world@fringe.data.vertices[-10].co)-v).length>.012
head.rotation_quaternion=old;bpy.context.view_layer.update()
def feature(kind):
    m=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    ids=np.unique([j for f in m.polygons if f.material_index==kind for j in f.vertices])
    return coordinates(m)[ids]
eye=rig.pose.bones['左目'];old=eye.rotation_quaternion.copy();before=feature(10)
eye.rotation_quaternion=old@Quaternion(Vector((0,0,1)),.17);bpy.context.view_layer.update()
assert np.linalg.norm(feature(10)-before,axis=1).max()>.002
eye.rotation_quaternion=old;bpy.context.view_layer.update()
for keyname,part in [('まばたき',4),('あ',8)]:
    key=body.data.shape_keys.key_blocks[keyname];old=key.value;orig=feature(part)
    key.value=.82;body.data.shape_keys.update_tag();scene.frame_set(scene.frame_current)
    assert np.linalg.norm(feature(part)-orig,axis=1).max()>.001
    key.value=old;body.data.shape_keys.update_tag();scene.frame_set(scene.frame_current)
    assert np.max(abs(feature(part)-orig))<.0002
print('PASS',len(group.objects),'bound hair meshes, both wardrobes, native eye tracking, blink and mouth morphs.')
