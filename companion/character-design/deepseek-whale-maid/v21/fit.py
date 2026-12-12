"""Rebind the V20 garment in its fitted pose on Xiaokeai's deform skeleton."""
from pathlib import Path
import bpy
import json
import numpy as np
from mathutils.kdtree import KDTree

out = Path(__file__).resolve().parent
rig = bpy.data.objects['小可爱 · 原始骨架']
body = bpy.data.objects['小可爱 · 原始身体及表情']
deps = bpy.context.evaluated_depsgraph_get()

def world_positions(obj):
    evaluated = obj.evaluated_get(deps)
    return np.array([evaluated.matrix_world @ v.co for v in evaluated.data.vertices])

def smooth(x):
    t = np.clip(x, 0., 1.)
    return t*t*(3.-2.*t)

def rebind(obj, points, names, weights):
    # Blender and PMX both use four linear influences. Invert the fitted pose
    # with those same four weights to preserve the approved standing silhouette.
    weights[weights < .0001] = 0
    indices = np.argsort(-weights, axis=1)[:, :4]
    values = np.take_along_axis(weights, indices, axis=1)
    values /= values.sum(axis=1, keepdims=True)
    matrices = np.array([np.array(rig.matrix_world @ rig.pose.bones[n].matrix @
                                 rig.data.bones[n].matrix_local.inverted()) for n in names])
    skin = np.einsum('nk,nkij->nij', values, matrices[indices])
    rest = np.linalg.solve(skin[:,:3,:3], (points-skin[:,:3,3])[:,:,None])[:,:,0]
    to_local = np.array(obj.matrix_world.inverted() @ rig.matrix_world)
    obj.data.vertices.foreach_set('co', (rest@to_local[:3,:3].T + to_local[:3,3]).astype('f').ravel())
    obj.vertex_groups.clear()
    for i,name in enumerate(names):
        rows, cols = np.where((indices == i) & (values > 0))
        if len(rows):
            group = obj.vertex_groups.new(name=name)
            full = rows[values[rows,cols] == 1]
            if len(full): group.add(full.tolist(), 1., 'REPLACE')
            for row,col in zip(rows,cols):
                if values[row,col]<1: group.add([int(row)],float(values[row,col]),'REPLACE')
    obj.modifiers[0].object = rig
    obj.modifiers[0].use_deform_preserve_volume = False
    obj.data.update()

for obj in bpy.context.scene.objects:
    if obj.hide_render or not obj.name.startswith(('02_钟形','03_褶衬','04_绣鲸','05_围裙','12_后腰垂带','16_金边裙结')): continue
    p = world_positions(obj)
    # Waist seams are fixed. Below the hip each side rides its own thigh;
    # the central pleats share the motion across the front and rear panels.
    travel = smooth((1.175-p[:,2])/.157)
    left = smooth(.5+p[:,0]/.128)
    w = np.column_stack((1-travel, travel*left, travel*(1-left)))
    rebind(obj,p,['下半身','左足D','右足D'],w)

skin = body.evaluated_get(deps).data
skin_points = world_positions(body)
for japanese,letter in [('左','R'),('右','L')]:
    names = [g.name for g in body.vertex_groups if g.name.startswith(japanese)
             and any(part in g.name for part in ('腕','ひじ','手捩')) and g.name in rig.pose.bones]
    name_indices = {body.vertex_groups[n].index:i for i,n in enumerate(names)}
    samples, fields = [], []
    for v in skin.vertices:
        field = np.zeros(len(names))
        for g in v.groups:
            if g.group in name_indices: field[name_indices[g.group]] = g.weight
        if field.sum()>.97 and 1.135 < skin_points[v.index,2] < 1.373:
            samples.append(skin_points[v.index]);fields.append(field/field.sum())
    assert len(samples)>40
    tree=KDTree(len(samples))
    for i,p in enumerate(samples): tree.insert(p,i)
    tree.balance()
    fields=np.asarray(fields)
    for obj in bpy.context.scene.objects:
        if obj.hide_render or not obj.name.endswith(' '+letter) or not obj.name.startswith(('分段灯笼袖','袖山 · 抽褶束线')): continue
        points=world_positions(obj)
        weights=np.zeros((len(points),len(names)))
        source={obj.vertex_groups[g+'.'+letter].index:names.index(japanese+b) for g,b in [('UpperArm','腕'),('Forearm','ひじ')]}
        for v,p in zip(obj.data.vertices, points):
            for g in v.groups:
                if g.group in source: weights[v.index,source[g.group]]=g.weight
            influence=smooth((.112-abs(p[2]-1.254))/.045)
            if influence:
                near=tree.find_n(p,10)
                ratios=np.array([1/(.003+d)**2 for _,_,d in near])
                local=np.average(fields[[i for _,i,_ in near]],axis=0,weights=ratios)
                weights[v.index]=(1-influence)*weights[v.index]+influence*local
                # Allow the outside fold to round over the elbow when deeply bent.
                radial=p[:2]-np.mean([pt[:2] for pt,_,_ in near],axis=0)
                p[:2]+=.003*influence*radial/max(.001,np.linalg.norm(radial))
        rebind(obj,points,names,weights)

# The intact donor remains editable. Cull only the arm surface continuously
# enclosed by the opaque sleeve, with generous overlap at both openings.
group=bpy.data.node_groups.new('袖内肘部 · 着装裁片','GeometryNodeTree')
for direction in ('INPUT','OUTPUT'):
    group.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
nodes,links=group.nodes,group.links
pos=nodes.new('GeometryNodeInputPosition')
axes=nodes.new('ShaderNodeSeparateXYZ');links.new(pos.outputs[0],axes.inputs[0])
absolute=nodes.new('ShaderNodeMath');absolute.operation='ABSOLUTE';links.new(axes.outputs['X'],absolute.inputs[0])
def compare(field,op,value):
    node=nodes.new('ShaderNodeMath');node.operation=op;links.new(field,node.inputs[0]);node.inputs[1].default_value=value
    return node.outputs[0]
def both(a,b):
    node=nodes.new('FunctionNodeBooleanMath');node.operation='AND'
    links.new(a,node.inputs[0]);links.new(b,node.inputs[1]);return node.outputs[0]
band=both(compare(absolute.outputs[0],'GREATER_THAN',.201),compare(absolute.outputs[0],'LESS_THAN',.413))
mat=nodes.new('GeometryNodeMaterialSelection');mat.inputs['Material'].default_value=body.data.materials['Up_Skin']
delete=nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE'
links.new(both(band,mat.outputs[0]),delete.inputs['Selection'])
links.new(nodes.new('NodeGroupInput').outputs[0],delete.inputs['Geometry'])
links.new(delete.outputs[0],nodes.new('NodeGroupOutput').inputs[0])
mod=body.modifiers.new('V21 · 着装肘部遮罩','NODES');mod.node_group=group
body.modifiers.move(len(body.modifiers)-1,list(body.modifiers).index(next(m for m in body.modifiers if m.type=='ARMATURE')))
bpy.context.view_layer.update()
panels=[o.material_slots[0].material.name for o in bpy.context.scene.objects
        if not o.hide_render and o.name.startswith(('02_钟形','03_褶衬','04_绣鲸','05_围裙','12_后腰垂带','16_金边裙结'))]
bpy.context.scene['动态裙摆']=json.dumps(dict(materials=sorted(set(panels)),waist=1.175/.08,fullFollow=1.018/.08),ensure_ascii=False)
bpy.context.scene['眉眼版本']='V21 · 潮纹织锦 / 肘袖与裙摆动作修订'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'深蓝鲸女仆·动作修订.blend'),compress=True)
print('V21 garment saved',flush=True)
