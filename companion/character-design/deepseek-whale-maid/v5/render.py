import sys,math
from pathlib import Path
import bpy
from mathutils import Vector
here=Path(__file__).resolve().parent;sc=bpy.context.scene;cam=sc.camera
for view in sys.argv[sys.argv.index('--')+1:]:
    ids=view.startswith('ids-');name=view.replace('old-','').replace('ids-','')
    angle={'front':0,'profile':90,'quarter':42,'back':180,'full':0,'grey':40}[name]
    a=math.radians(angle);full=name=='full'
    center=Vector((0,(.0456 if name=='profile' else .035*abs(math.sin(a))),(975-346)*.0019))
    if full:center=Vector((0,0,.918))
    cam.location=center+Vector((4*math.sin(a),-4*math.cos(a),.14 if full else 0))
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=1.98 if full else .00190*430
    sc.render.resolution_x=660 if full else 720;sc.render.resolution_y=860 if full else 720;sc.render.resolution_percentage=100
    sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True
    sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    if ids:
        import json
        parts=json.loads((here.parent/'work/v5-patterns/parts.json').read_text(encoding='utf8'))
        m=bpy.data.materials.new('裁片编号');m.use_nodes=True;nt=m.node_tree
        e=nt.nodes.new('ShaderNodeEmission');nt.links.new(nt.nodes.new('ShaderNodeObjectInfo').outputs['Color'],e.inputs[0]);nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs[0])
        lut={row[0]:(j+1)*6 for j,row in enumerate(parts)}
        for o in sc.objects:
            if o.type=='MESH' and not o.library:
                value=lut.get(o.name,0)/255;linear=((value+.055)/1.055)**2.4 if value>.04045 else value/12.92
                o.color=(linear,0,0,1)
        bpy.context.view_layer.material_override=m;sc.cycles.samples=1;sc.cycles.use_denoising=False;sc.render.dither_intensity=0
    elif name=='grey':
        m=bpy.data.materials.new('灰模');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.32,.32,.32,1)
        bpy.context.view_layer.material_override=m
    else:bpy.context.view_layer.material_override=None
    rig=bpy.data.objects['小可爱 · 原始骨架'];rig['尾姿']=float(name!='profile');rig.update_tag();sc.frame_set(sc.frame_current)
    sc.render.filepath=str(here/(view+'.png'));bpy.ops.render.render(write_still=True)
