"""A periodic salon breeze in head space. Local roots remain fixed on the scalp."""
import bpy
import math


def add_breeze(groom):
    group=bpy.data.node_groups.new('微风 · 发根固定与发梢摆动','GeometryNodeTree')
    for side in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
    scale=group.interface.new_socket(name='摆幅',in_out='INPUT',socket_type='NodeSocketFloat')
    scale.default_value=1
    nodes=group.nodes
    wire=group.links.new
    source=nodes.new('NodeGroupInput')
    output=nodes.new('NodeGroupOutput')
    position=nodes.new('GeometryNodeInputPosition')
    axes=nodes.new('ShaderNodeSeparateXYZ')
    wire(position.outputs[0],axes.inputs[0])
    along=nodes.new('GeometryNodeSplineParameter').outputs['Factor']
    time=nodes.new('GeometryNodeInputSceneTime').outputs['Frame']
    def mathnode(op,left,right=None):
        node=nodes.new('ShaderNodeMath')
        node.operation=op
        for i,value in enumerate((left,right)):
            if value is None:
                continue
            if isinstance(value,(float,int)):
                node.inputs[i].default_value=value
            else:
                wire(value,node.inputs[i])
        return node.outputs[0]
    def mul(a,b):return mathnode('MULTIPLY',a,b)
    def add(a,b):return mathnode('ADD',a,b)
    def phase(a):return mathnode('SINE',a)
    # Fade near the part, increase the amplitude below the shoulder.
    fall=nodes.new('ShaderNodeMapRange')
    fall.interpolation_type='SMOOTHERSTEP'
    for i,value in enumerate((1.68,1.10,.0038,.037),1):
        fall.inputs[i].default_value=value
    wire(axes.outputs['Z'],fall.inputs[0])
    weight=mul(mul(mul(along,along),fall.outputs[0]),source.outputs['摆幅'])
    angle=mul(mathnode('SUBTRACT',time,1),2*math.pi/72)
    lag=add(mul(along,-3.1),add(mul(axes.outputs['X'],7.2),mul(axes.outputs['Y'],3.8)))
    def breeze(shift,speed):
        rest=add(mul(lag,speed),shift)
        return mathnode('SUBTRACT',phase(add(mul(angle,speed),rest)),phase(rest))
    swish=add(mul(breeze(.3,1),.76),mul(breeze(.4,2),.24))
    offset=nodes.new('ShaderNodeCombineXYZ')
    for i,motion in enumerate((swish,mul(breeze(1.7,1),.47),mul(breeze(-.9,1),.31))):
        wire(mul(weight,motion),offset.inputs[i])
    move=nodes.new('GeometryNodeSetPosition')
    wire(source.outputs['Geometry'],move.inputs['Geometry'])
    wire(offset.outputs[0],move.inputs['Offset'])
    wire(move.outputs['Geometry'],output.inputs['Geometry'])
    for ob in groom.objects:
        if ob.type=='CURVES':
            mod=ob.modifiers.new('微风 · 发梢随动','NODES')
            mod.node_group=group
            mod[scale.identifier]=.55 if '冠发' in ob.name else 1.
