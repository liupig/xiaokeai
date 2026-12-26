"""Install the packed stage groom as editable curves, using the PMX bone palette."""
import base64
import struct
import bpy
import numpy as np
from mathutils import Vector


def bone_frame(name, collection, rig, bone, data=None):
    obj=bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    obj.parent=rig;obj.parent_type='BONE';obj.parent_bone=bone
    bpy.context.view_layer.update()
    obj.matrix_parent_inverse=obj.matrix_world.inverted()
    if data is None:obj.empty_display_size=.003;obj.hide_render=True
    return obj


def skin_lengths(obj, target):
    tree=bpy.data.node_groups.new(obj.name+' · 骨骼随动','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    n=tree.nodes;link=tree.links.new
    src=n.new('NodeGroupInput');out=n.new('NodeGroupOutput')
    basis=n.new('GeometryNodeObjectInfo');basis.transform_space='RELATIVE'
    basis.inputs['Object'].default_value=target
    pos=n.new('GeometryNodeInputPosition')
    move=n.new('FunctionNodeTransformPoint')
    link(pos.outputs['Position'],move.inputs['Vector'])
    link(basis.outputs['Transform'],move.inputs['Transform'])
    influence=n.new('GeometryNodeInputNamedAttribute');influence.data_type='FLOAT'
    influence.inputs['Name'].default_value='披发权重'
    mix=n.new('ShaderNodeMix');mix.data_type='VECTOR'
    link(influence.outputs['Attribute'],mix.inputs[0])
    link(pos.outputs['Position'],mix.inputs[4]);link(move.outputs[0],mix.inputs[5])
    put=n.new('GeometryNodeSetPosition')
    link(src.outputs['Geometry'],put.inputs['Geometry']);link(mix.outputs[1],put.inputs['Position'])
    link(put.outputs['Geometry'],out.inputs['Geometry'])
    mod=obj.modifiers.new('披发骨骼随动','NODES');mod.node_group=tree


def hide_fallback_materials(collection, names):
    # The opaque rear backing is for plain PMX viewers. On the native stage
    # and in this scene the overlaid curves supply its optical density.
    for ob in collection.objects:
        if ob.type!='MESH':continue
        for mat in ob.data.materials:
            if mat.name not in names or not mat.use_nodes:continue
            nodes=mat.node_tree.nodes
            output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
            clear=nodes.new('ShaderNodeBsdfTransparent')
            clear.label='外披发由独立曲线显示'
            mat.node_tree.links.new(clear.outputs[0],output.inputs['Surface'])


def install(scene,collection,rig,runtime,cfg):
    hide_fallback_materials(collection,cfg.get('strandFallbackMaterials',[]))
    data=(runtime/cfg['strandGroom']).read_bytes()
    magic,count,rows,crown,*bounds=struct.unpack_from('<4sIII7f',data)
    assert magic==b'XHS2'
    q=np.frombuffer(data,dtype='<u2',offset=44,count=count*rows*4).reshape(count,rows,4)/65535.
    xyz=((q[:,:,:3]*bounds[3:6]+bounds[:3])*[.08,.08,-.08])[:,:,[0,2,1]]
    radii=q[:,:,3]*bounds[-1]*.08
    rgb=np.frombuffer(data,dtype=np.uint8,offset=44+count*rows*8).reshape(count,rows,4)/255
    rgb[:,:,:3]=np.where(rgb[:,:,:3]<.04045,rgb[:,:,:3]/12.92,((rgb[:,:,:3]+.055)/1.055)**2.4)
    phy=cfg['strandPhysics'];palette=np.frombuffer(base64.b64decode(phy['assignment']),np.uint8)
    mat=bpy.data.materials.new('银发 · 珍珠灰与灰紫发根');mat.use_nodes=True
    sh=mat.node_tree.nodes.get('Principled BSDF')
    tone=mat.node_tree.nodes.new('ShaderNodeAttribute');tone.attribute_name='银丝色'
    mat.node_tree.links.new(tone.outputs['Color'],sh.inputs['Base Color'])
    sh.inputs['Roughness'].default_value=.44;sh.inputs['Anisotropic'].default_value=.50
    sh.inputs['Specular IOR Level'].default_value=.33
    full=scene.view_layers['完整着装'];bpy.context.window.view_layer=full
    current=rig.data.pose_position;rig.data.pose_position='REST'
    helpers={};total=0
    for group in cfg['strandGroups']:
        idx=np.arange(group['start'],group['start']+group['count'])
        for chain in np.unique(palette[idx]):
            ids=idx[palette[idx]==chain]
            name=group['name']+(' · %02d'%chain if chain else '')
            curves=bpy.data.hair_curves.new(name);curves.add_curves([rows]*len(ids))
            curves.position_data.foreach_set('vector',xyz[ids].astype('f').ravel())
            curves.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',radii[ids].astype('f').ravel())
            curves.attributes.new('银丝色','FLOAT_COLOR','POINT').data.foreach_set('color',rgb[ids].astype('f').ravel())
            curves.materials.append(mat)
            ob=bone_frame(name,collection,rig,'頭',curves)
            if chain:
                bone=phy['chains'][chain-1][0]
                if chain not in helpers:
                    helpers[chain]=bone_frame('发梢控制 · '+bone,collection,rig,bone)
                    helpers[chain].hide_set(True)
                v=np.clip((np.linspace(0,1,rows)-phy['first'])/phy['step'],0,1)
                curves.attributes.new('披发权重','FLOAT','POINT').data.foreach_set('value',np.tile(v,len(ids)).astype('f'))
                skin_lengths(ob,helpers[chain])
            total+=len(ids)
    rig.data.pose_position=current
    scene['发丝总数']=total;assert total==count
    scene.frame_set(31)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                v=Vector((-.76,-.65,.02))
                sp.region_3d.view_rotation=(-v).to_track_quat('-Z','Y')
                sp.region_3d.view_distance=.73
                sp.region_3d.view_location=(0,.04,1.65)
    print('STRANDS',total,'editable assets',len(collection.objects),flush=True)
