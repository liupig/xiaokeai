"""Use the same camera and pose for the current and preceding hairstyles."""
from pathlib import Path
import importlib.util
import math
import sys
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('donor_portrait',root.parent/'v8/portrait.py')
donor=importlib.util.module_from_spec(spec)
spec.loader.exec_module(donor)
from foundation import show, scene, rig

def hairstyle(previous):
    for group,enabled in [('靛蓝分缝长发',previous),('靛蓝 · 单根发丝',not previous)]:
        for ob in bpy.data.collections[group].objects:
            ob['试衣可见']=ob['着装可见']=enabled
    crest=bpy.data.objects['16_Flyaway']
    crest['试衣可见']=False
    crest['着装可见']=previous

def render(mode,angle,zone,path,samples=24,scale=100):
    hairstyle(mode.startswith('old-'))
    donor.choose_face(mode.startswith('source-'))
    wardrobe=mode.split('-')[-1]
    if zone!='bust':
        donor.camera.render(wardrobe,angle,zone,path,samples)
        return
    show(wardrobe)
    target=Vector((.008,.070,1.425))
    a=math.radians(angle)
    cam=scene.camera
    cam.location=target+Vector((3*math.sin(a),-3*math.cos(a),.014))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=.89
    scene.render.resolution_x=800
    scene.render.resolution_y=852
    scene.render.resolution_percentage=scale
    scene.render.engine='CYCLES'
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for key in sys.argv[sys.argv.index('--')+1:]:
        mode,zone,a=key.rsplit('-',2)
        render(mode,int(a),zone,root/(key+'.png'))
