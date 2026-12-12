"""Make the same four crest hinges editable on the V36 Blender master."""
from pathlib import Path
import json
import math

import bpy
from mathutils import Euler, Matrix
import numpy as np

here=Path(__file__).resolve().parent
profile=json.loads((here/'runtime/xiaokeai-pbr.json').read_text('utf8'))
names=profile['cowlickMotion']['bones']
physics=profile['strandPhysics']
group=bpy.data.collections['靛蓝 · 单根发丝']
tuft=group.objects['鲸须翘发 · 细梢']
positions=np.empty((len(tuft.data.curves),58,3),'f')
tuft.data.position_data.foreach_get('vector',positions.ravel())
assert len(positions)==100
knots=np.rint((physics['first']+np.arange(5)*physics['step'])*57).astype(int)
points=positions.mean(0)[knots]
scene=bpy.context.scene
rig=bpy.data.objects.new('呆毛 · 四段弹簧',bpy.data.armatures.new('呆毛导骨'))
group.objects.link(rig);rig.parent=tuft.parent;rig.parent_type='BONE';rig.parent_bone=tuft.parent_bone
rig.matrix_parent_inverse=tuft.matrix_parent_inverse.copy();rig.matrix_basis=tuft.matrix_basis.copy()
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
last=None
for name,a,b in zip(names,points,points[1:]):
    bone=rig.data.edit_bones.new(name)
    bone.head=a;bone.tail=b
    if last:
        bone.parent=last;bone.use_connect=True
    last=bone
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()

# Relative transforms from each spring bone to the initial crest object. Each
# is identity at bind, including the bone-parent tail offset used by Blender.
handles=[]
for name in names:
    bone=rig.pose.bones[name]
    e=bpy.data.objects.new(name+' · 变形',None)
    group.objects.link(e);e.parent=rig;e.parent_type='BONE';e.parent_bone=name
    world=rig.matrix_world @ bone.matrix @ Matrix.Translation((0,bone.length,0))
    e.matrix_parent_inverse=world.inverted() @ tuft.matrix_world
    e.empty_display_size=.002;handles.append(e)
bpy.context.view_layer.update()
for e in handles:
    assert np.max(np.abs(np.array(e.matrix_world)-np.array(tuft.matrix_world)))<.0001

graph=bpy.data.node_groups.new('呆毛 · 分段随动','GeometryNodeTree')
for side in ('INPUT','OUTPUT'):
    graph.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
nodes=graph.nodes;wire=graph.links.new
source=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput')
pos=nodes.new('GeometryNodeInputPosition').outputs[0]
idx=nodes.new('GeometryNodeInputIndex').outputs[0]
def math_node(op,x,y=0):
    node=nodes.new('ShaderNodeMath');node.operation=op
    for i,v in enumerate((x,y)):
        if isinstance(v,(float,int)):node.inputs[i].default_value=v
        else:wire(v,node.inputs[i])
    return node.outputs[0]
along=math_node('DIVIDE',math_node('MODULO',idx,58),57)
t=math_node('MINIMUM',math_node('DIVIDE',math_node('SUBTRACT',along,physics['first']),physics['step']),4)
summed=None
for i,e in enumerate(handles):
    handle=nodes.new('GeometryNodeObjectInfo');handle.transform_space='RELATIVE';handle.inputs['Object'].default_value=e
    transform=nodes.new('FunctionNodeTransformPoint')
    wire(pos,transform.inputs['Vector']);wire(handle.outputs['Transform'],transform.inputs['Transform'])
    delta=nodes.new('ShaderNodeVectorMath');delta.operation='SUBTRACT'
    wire(transform.outputs[0],delta.inputs[0]);wire(pos,delta.inputs[1])
    distance=math_node('ABSOLUTE',math_node('SUBTRACT',t,i+1))
    weight=math_node('MAXIMUM',math_node('SUBTRACT',1,distance),0)
    scale=nodes.new('ShaderNodeVectorMath');scale.operation='SCALE'
    wire(delta.outputs[0],scale.inputs[0]);wire(weight,scale.inputs['Scale'])
    if summed is None:summed=scale.outputs[0]
    else:
        join=nodes.new('ShaderNodeVectorMath');join.operation='ADD'
        wire(summed,join.inputs[0]);wire(scale.outputs[0],join.inputs[1]);summed=join.outputs[0]
move=nodes.new('GeometryNodeSetPosition')
wire(source.outputs[0],move.inputs['Geometry']);wire(summed,move.inputs['Offset']);wire(move.outputs[0],out.inputs[0])
mod=tuft.modifiers.new('呆毛 · 根部固定与渐变随动','NODES');mod.node_group=graph
# Author a looping idle action. The native PMX joint solver supplies the
# head-turn response on stage; the same bone handles can be posed by hand here.
fps=scene.render.fps/scene.render.fps_base
period=max(24,round(2*math.pi/2.24*fps))
steps=np.unique(np.r_[np.arange(0,period,3),period])
for j,name in enumerate(names):
    bone=rig.pose.bones[name];basis=bone.bone.matrix_local.to_quaternion()
    tip=(j+1)/4
    for step in steps:
        phase=2*math.pi*step/period
        relative=phase-1.30*tip
        angles=((.009+.014*tip)*math.sin(relative+.8),(.017+.021*tip)*math.sin(relative-.55),
                (.030+.024*tip)*math.sin(relative))
        # Stage XYZ in bind coordinates maps to Blender X, Z, -Y.
        swing=Euler((.55*angles[0],-.55*angles[2],.55*angles[1])).to_quaternion()
        bone.rotation_quaternion=basis.inverted() @ swing @ basis
        bone.keyframe_insert('rotation_quaternion',frame=1+int(step),group=name)
action=rig.animation_data.action
action.name='呆毛 · 待机轻摆'
for f in action.fcurves:
    f.modifiers.new('CYCLES')
scene.frame_set(scene.frame_current)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·灵动呆毛.blend'),compress=True)
