"""Apply the packaged V36 nape strands and scalp adjustment to the editable V35 scene."""
import json
from pathlib import Path
import struct
import sys

import bpy
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from nape_shape import inset, backing

profile=json.loads((here/'runtime/xiaokeai-pbr.json').read_text(encoding='utf8'))
payload=(here/'runtime'/profile['strandGroom']).read_bytes()
tag,total,rows,crown,*bounds=struct.unpack_from('<4sIII7f',payload)
scene=bpy.context.scene
n=total-scene['发丝总数']
assert tag==b'XHS1' and crown==9200 and n==3400
group=bpy.data.collections['靛蓝 · 单根发丝']
base=group.objects['冠发 · 中分梳流']
rig=bpy.data.objects['小可爱 · 原始骨架']
head=rig.pose.bones['頭']
to_bind=np.linalg.inv(np.array(rig.matrix_world @ head.matrix @ head.bone.matrix_local.inverted()))
to_three=np.array([[12.5,0,0],[0,0,12.5],[0,-12.5,0]])
def basis(obj):
    matrix=to_bind@np.array(obj.matrix_world)
    return to_three @ matrix[:3,:3], to_three @ matrix[:3,3]
rot,origin=basis(group.objects['靛色发根衬底'])
cap=group.objects['靛色发根衬底'].data
p=np.empty((len(cap.vertices),3),dtype='f')
cap.vertices.foreach_get('co',p.ravel())
q=p@rot.T+origin
p+=inset(q)@np.linalg.inv(rot).T
cap.vertices.foreach_set('co',p.ravel())
cap.update()
rot,origin=basis(base)
sample=np.frombuffer(payload,offset=44,dtype='<u2').reshape(total,rows,4)[crown:crown+n]/65535.
q=sample[:,:,:3]*bounds[3:6]+bounds[:3]
p=(q-origin) @ np.linalg.inv(rot).T
rad=sample[:,:,3]*bounds[-1]/abs(np.linalg.det(rot))**(1/3)
name='冠后过渡 · 枕骨至颈后'
data=bpy.data.hair_curves.new(name)
data.add_curves([rows]*n)
data.position_data.foreach_set('vector',p.astype('f').ravel())
data.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',rad.astype('f').ravel())
data.materials.append(base.data.materials[0])
obj=base.copy();obj.name=name;obj.data=data;obj['pmx_card_count']=96
group.objects.link(obj)
verts,_,uv,faces=backing(q)
local=(verts-origin) @ np.linalg.inv(rot).T
mesh=bpy.data.meshes.new('后发 · 羽化底绒')
mesh.from_pydata(local.tolist(),[],faces.tolist())
mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
layer=mesh.uv_layers.new()
tc=uv[faces.reshape(-1)].copy();tc[:,1]=1-tc[:,1]
layer.data.foreach_set('uv',tc.astype('f').ravel());mesh.update()
mat=bpy.data.materials.new(mesh.name);mat.use_nodes=True
tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(here/'runtime/textures/nape-undercoat.png'));tex.image.pack()
shader=mat.node_tree.nodes['Principled BSDF']
mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
mat.node_tree.links.new(tex.outputs['Alpha'],shader.inputs['Alpha'])
shader.inputs['Roughness'].default_value=.73;mesh.materials.append(mat)
veil=bpy.data.objects.new(mesh.name,mesh)
veil.parent=base.parent;veil.parent_type='BONE';veil.parent_bone='頭'
veil.matrix_parent_inverse=base.matrix_parent_inverse.copy();veil.matrix_basis=base.matrix_basis.copy()
veil['试衣可见']=veil['着装可见']=True
group.objects.link(veil)
body=bpy.data.objects['小可爱 · 原始身体及表情']
slot=body.material_slots[body.data.materials.find('QingyiScalp')]
assert body.data.materials.find('QingyiScalp')==103
scalp=slot.material.copy();slot.link='OBJECT';slot.material=scalp
scalp.name='QingyiScalp · 颈后碎发';scalp.use_nodes=True
scalp_image=scalp.node_tree.nodes.new('ShaderNodeTexImage')
scalp_image.image=bpy.data.images.load(str(here/'runtime/textures/nape-hairline.png'));scalp_image.image.pack()
scalp.node_tree.links.new(scalp_image.outputs['Color'],scalp.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
scene['发丝总数']=total
bpy.context.view_layer.update()
assert obj.parent_bone=='頭'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·后发渐层.blend'),compress=True)
