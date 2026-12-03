"""Install only the added underlayer into the V34 Blender authoring file."""
import json
from pathlib import Path
import struct
import bpy
import numpy as np

here=Path(__file__).resolve().parent
profile=json.loads((here/'runtime/xiaokeai-pbr.json').read_text('utf8'))
payload=(here/'runtime'/profile['strandGroom']).read_bytes()
tag,total,rows,crown,*bounds=struct.unpack_from('<4sIII7f',payload)
scene=bpy.context.scene
previous=scene['发丝总数']
assert tag==b'XHS1' and total-previous==144 and rows==58
group=bpy.data.collections['靛蓝 · 单根发丝']
fringe=group.objects['刘海 · 五组碎发']
rig=bpy.data.objects['小可爱 · 原始骨架']
head=rig.pose.bones['頭']
matrix=np.linalg.inv(np.array(rig.matrix_world @ head.matrix @ head.bone.matrix_local.inverted())) @ np.array(fringe.matrix_world)
samples=np.frombuffer(payload,offset=44,dtype='<u2').reshape(total,rows,4)[previous:]/65535
xyz=samples[:,:,:3]*bounds[3:6]+bounds[:3]
bind=(xyz*[.08,.08,-.08])[:,:,[0,2,1]]
local=(bind-matrix[:3,3]) @ np.linalg.inv(matrix[:3,:3]).T
radii=samples[:,:,3]*bounds[-1]*.08/abs(np.linalg.det(matrix[:3,:3]))**(1/3)
name='鳞蓝 · 额前补丝'
data=bpy.data.hair_curves.new(name)
data.add_curves([rows]*len(samples))
data.position_data.foreach_set('vector',local.astype('f').ravel())
data.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',radii.astype('f').ravel())
data.materials.append(fringe.data.materials[0])
obj=fringe.copy()
obj.name=name
obj.data=data
obj['pmx_card_count']=5
group.objects.link(obj)
scene['发丝总数']=total
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·刘海补丝.blend'),compress=True)
