"""Reshape the existing brow/lid contour before the donor's armature and export steps."""
from pathlib import Path
import sys
import bpy
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import eye_materials

scene=bpy.context.scene
body=bpy.data.objects['小可爱 · 原始身体及表情']
study=bpy.data.objects['试衣底模 · 小可爱']
eye_materials.apply(scene,body,study)

g=bpy.data.node_groups.new('眉眼 · 平眉与杏眼','GeometryNodeTree')
for kind in ['INPUT','OUTPUT']:
    g.interface.new_socket(name='Geometry',in_out=kind,socket_type='NodeSocketGeometry')
n=g.nodes
link=g.links.new
geom=n.new('NodeGroupInput')
output=n.new('NodeGroupOutput')
coord=n.new('ShaderNodeSeparateXYZ')
link(n.new('GeometryNodeInputPosition').outputs[0],coord.inputs[0])
x,y,z=coord.outputs
def wire(value,socket):
    if isinstance(value,(int,float)):socket.default_value=value
    else:link(value,socket)
def op(mode,l,r=0):
    a=n.new('ShaderNodeMath')
    a.operation=mode;wire(l,a.inputs[0]);wire(r,a.inputs[1])
    return a.outputs[0]
def ramp(v,a,b,smooth=True):
    m=n.new('ShaderNodeMapRange')
    m.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'
    m.clamp=True
    wire(v,m.inputs[0]);m.inputs[1].default_value=a;m.inputs[2].default_value=b
    return m.outputs[0]
add=lambda l,r:op('ADD',l,r)
sub=lambda l,r:op('SUBTRACT',l,r)
mul=lambda l,r:op('MULTIPLY',l,r)
material=n.new('GeometryNodeInputMaterialIndex').outputs[0]
absx=op('ABSOLUTE',x)
# Apply the same continuous deformation to the orbit, lash rim, iris, cornea,
# and eyelid shapes. The sockets still meet when the donor blink is evaluated.
eye_mask=mul(mul(ramp(absx,.005,.014),sub(1,ramp(absx,.058,.068))),
             mul(ramp(z,1.637,1.648),sub(1,ramp(z,1.671,1.679))))
eye_mask=mul(eye_mask,sub(1,ramp(y,-.005,.018)))
t=ramp(absx,.012,.058,False)
lid_shift=add(mul(sub(z,1.6562),-.135),mul(sub(t,.43),.00165))
eye_shift=mul(lid_shift,eye_mask)
# The old brow lost height abruptly after the arch. Move the tip up and
# reduce the arch height, preserving the donor's expression displacement.
bt=ramp(absx,.0142,.0592,False)
arch=op('SINE',mul(bt,3.14159265))
brow_shift=add(add(-.0012,mul(bt,.0045)),mul(arch,-.0018))
is_brow=op('COMPARE',material,3)
is_lash=op('COMPARE',material,4)
dz=add(mul(eye_shift,sub(1,is_brow)),mul(brow_shift,is_brow))
# Shorten the pointed outer flick while leaving the tear duct fixed.
flick=mul(op('MAXIMUM',sub(absx,.0515),0),-.37)
dx=mul(op('SIGN',x),add(mul(mul(-.0014,bt),is_brow),mul(flick,is_lash)))
offset=n.new('ShaderNodeCombineXYZ')
wire(dx,offset.inputs[0]);wire(dz,offset.inputs[2])
# Bring the tail along the curved forehead as its arch moves in and up.
wire(mul(is_brow,add(-.00035,mul(-.00175,mul(bt,bt)))),offset.inputs[1])
move=n.new('GeometryNodeSetPosition')
link(geom.outputs[0],move.inputs['Geometry'])
eye_parts=op('COMPARE',material,0)
for index in (3,4,5,10,11,12):
    eye_parts=op('MAXIMUM',eye_parts,op('COMPARE',material,index))
wire(eye_parts,move.inputs['Selection'])
link(offset.outputs[0],move.inputs['Offset'])
link(move.outputs[0],output.inputs[0])
for ob in [body,study]:
    mod=ob.modifiers.new('眉眼精修 · 随表情贴合','NODES')
    mod.node_group=g
    index=next(i for i,m in enumerate(ob.modifiers) if m.type=='ARMATURE')
    ob.modifiers.move(len(ob.modifiers)-1,index)
scene['眉眼版本']='V11 · 雾紫棕眉与靛蓝虹膜'
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'深蓝鲸女仆·眉眼精修.blend'),compress=True)
