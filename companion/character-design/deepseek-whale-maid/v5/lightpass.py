"""Recover illumination using two known reflectances; store UV and part IDs at visible pixels."""
from pathlib import Path
import bpy,numpy as np,json,math,sys
from mathutils import Vector
here=Path(__file__).resolve().parent;cache=here.parent/'work/v5-patterns';sc=bpy.context.scene;cam=sc.camera
parts=json.loads((cache/'parts.json').read_text(encoding='utf8'));codes={row[0]:j+1 for j,row in enumerate(parts)}
for ob in sc.objects:
    if ob.type=='MESH' and not ob.library:ob.color=(0,0,codes.get(ob.name,0)/255,1)
mat=bpy.data.materials.new('UV检查');mat.use_nodes=True;nt=mat.node_tree
uv=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs['UV'],sep.inputs[0])
info=nt.nodes.new('ShaderNodeObjectInfo');sid=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(info.outputs['Color'],sid.inputs[0])
vec=nt.nodes.new('ShaderNodeCombineXYZ');nt.links.new(sep.outputs[0],vec.inputs[0]);nt.links.new(sep.outputs[1],vec.inputs[1]);nt.links.new(sid.outputs[2],vec.inputs[2])
em=nt.nodes.new('ShaderNodeEmission');nt.links.new(vec.outputs[0],em.inputs[0]);nt.links.new(em.outputs[0],nt.nodes['Material Output'].inputs[0])
sc.render.engine='CYCLES';sc.render.resolution_x=720;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.film_transparent=True;sc.render.dither_intensity=0;sc.view_settings.view_transform='Raw'
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='16'
for phase,value in [('uv',None),('black',0),('grey',.10)]:
    if '--response-only' in sys.argv and phase!='grey':continue
    if value is None:bpy.context.view_layer.material_override=mat
    else:
        bpy.context.view_layer.material_override=None
        for name,_,_ in parts:
            m=bpy.data.objects[name].data.materials[0];b=m.node_tree.nodes['Principled BSDF'];c=b.inputs['Base Color']
            for link in list(c.links):m.node_tree.links.remove(link)
            c.default_value=(value,value,value,1);b.inputs['Emission Strength'].default_value=0
    sc.cycles.samples=1 if value is None else 10;sc.cycles.use_denoising=value is not None
    for view,degrees in [('front',0),('profile',90),('back',180),('left',-85)]:
        a=math.radians(degrees);center=Vector((0,.0456*abs(math.sin(a)),(975-346)*.00190))
        cam.location=center+Vector((4*math.sin(a),-4*math.cos(a),0));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.type='ORTHO';cam.data.ortho_scale=.0019*430
        sc.render.filepath=str(cache/(phase+'-'+view+'.png'));bpy.ops.render.render(write_still=True)
