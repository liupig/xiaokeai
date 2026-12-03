"""Reopen the deliverable, confirm provenance and test the evaluated mesh in two poses."""
from pathlib import Path
import bpy,numpy as np
from mathutils import Quaternion,Vector
sc=bpy.context.scene
body=bpy.data.objects['小可爱 · 原始身体及表情']
rig=bpy.data.objects['小可爱 · 原始骨架']
with bpy.data.libraries.load(bpy.path.abspath(body.data.library.filepath),link=True) as (available,requested):
    requested.objects=[s for s in available.objects if s.endswith('strapless-edit_mesh')]
src=requested.objects[0]
assert body.data is src.data or body.data.as_pointer()==src.data.as_pointer()
assert body.data.shape_keys is not None and body.data.library==rig.data.library
assert all(not l.is_missing for l in bpy.data.libraries)
print('SOURCE',bpy.path.abspath(body.data.library.filepath))
print('IDENTITY',len(body.data.vertices),'source vertices;',len(body.data.shape_keys.key_blocks),'original shape keys;',len(rig.data.bones),'original bones')
def positions(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v=np.empty(len(e.data.vertices)*3,'f');e.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3)
def set_tail(value):
    rig['尾姿']=value;rig.update_tag();sc.frame_set(sc.frame_current);bpy.context.view_layer.update()
fin=bpy.data.objects['22_Fluke_1']
set_tail(1);down=positions(fin)
set_tail(0);up=positions(fin)
assert up[:,2].max()-down[:,2].max()>.2
set_tail(1);assert np.max(abs(down-positions(fin)))<.0001
print('TAIL',down[:,2].min(),up[:,2].max())
sleeve=bpy.data.objects['10_Gathered_sleeve_R'];before=positions(sleeve)
skin=positions(body);pb=rig.pose.bones['左ひじ'];old=pb.rotation_quaternion.copy()
pb.rotation_quaternion=old@Quaternion(Vector((0,0,1)),.26);bpy.context.view_layer.update()
swing=np.linalg.norm(positions(sleeve)-before,axis=1).max()
hand=np.linalg.norm(positions(body)-skin,axis=1).max()
assert swing>.02 and hand>.025,(swing,hand)
pb.rotation_quaternion=old;bpy.context.view_layer.update()
assert abs(positions(sleeve)-before).max()<.0001
print('MOTION',swing,hand,'PASS')
