from pathlib import Path
import bpy,json,numpy as np
from mathutils import Vector,Quaternion
project=Path(__file__).resolve().parent
body=bpy.data.objects['小可爱 · 原始身体及表情'];rig=bpy.data.objects['小可爱 · 原始骨架']
assert body.data.library==rig.data.library and not body.data.library.is_missing
assert len(body.data.shape_keys.key_blocks)==136
parts=json.loads((project.parent/'work/v5-patterns/parts.json').read_text(encoding='utf8'))
for name,kind,binding in parts:
    o=bpy.data.objects[name];assert o.visible_get() and not o.hide_render
    assert o.modifiers[0].type=='ARMATURE' and o.modifiers[0].object==bpy.data.objects['衣装跟随骨架']
    m=o.data.materials[0];t=next(n for n in m.node_tree.nodes if n.type=='TEX_IMAGE')
    assert t.image.packed_file and t.image.size[0]>0 and m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value==0
def pos(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());v=np.empty((len(e.data.vertices),3),'f');e.data.vertices.foreach_get('co',v.ravel());return v
for lr,side in [('左','R'),('右','L')]:
    elbow=rig.pose.bones[lr+'ひじ'];old=elbow.rotation_quaternion.copy()
    sleeve=bpy.data.objects['07_泡袖_'+side];cuff=bpy.data.objects['09_翻边袖口_'+side]
    v,w=pos(sleeve),pos(cuff)
    elbow.rotation_quaternion=old@Quaternion(Vector((0,0,1)),.29);bpy.context.view_layer.update()
    assert np.linalg.norm(pos(sleeve)-v,axis=1).max()>.022 and np.linalg.norm(pos(cuff)-w,axis=1).max()>.022
    elbow.rotation_quaternion=old;bpy.context.view_layer.update();assert np.max(abs(pos(sleeve)-v))<.0001
tail=bpy.data.objects['22_Fluke_1']
before=pos(tail);rig['尾姿']=0.;rig.update_tag();bpy.context.scene.frame_set(1)
assert np.max(abs(before-pos(tail)))>.2
print('PASS',len(parts),'skinned panels with packed non-emissive cloth materials, linked original body, two sleeve/cuff motions, articulated tail')
