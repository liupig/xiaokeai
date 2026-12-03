"""Produce comparable, full-resolution Cycles stills from the re-opened file."""
from pathlib import Path
import sys,os
import math
import bpy
from mathutils import Vector

here=Path(__file__).resolve().parent
scene=bpy.context.scene
cam=scene.camera
rig=bpy.data.objects['小可爱 · 原始骨架']
zones={'head':(1.674,.43),'profile':(1.674,.43),'front':(.918,1.98),'side':(.918,1.98),'body':(1.29,.84),
       'grey':(1.29,.84),'back':(.918,1.98),'shoes':(.108,.34),'dress':(1.103,.73)}
for name in sys.argv[sys.argv.index('--')+1:]:
    z,span=zones[name]
    angle=90 if name in ('side','profile') else 180 if name=='back' else 0
    a=math.radians(angle)
    target=Vector((0,(.045 if name=='profile' else .15)*abs(math.sin(a)),z))
    cam.location=target+Vector((4*math.sin(a),-4*math.cos(a),.14 if name in ('front','side','back') else 0))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=span;rig['尾姿']=float(name!='side');rig.update_tag()
    scene.frame_set(scene.frame_current);bpy.context.view_layer.update()
    scene.render.resolution_x=660;scene.render.resolution_y=860;scene.render.resolution_percentage=100
    scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
    scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    if name=='grey':
        m=bpy.data.materials.new('裁片灰模');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.43,.43,.43,1)
        bpy.context.view_layer.material_override=m
    else:bpy.context.view_layer.material_override=None
    scene.render.filepath=str(Path(os.environ.get('MAID_STILLS',str(here)))/(name+'.png'));bpy.ops.render.render(write_still=True)
