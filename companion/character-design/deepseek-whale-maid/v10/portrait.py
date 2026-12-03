from pathlib import Path
import sys,math,importlib.util
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('strand_portrait',root.parent/'v9/portrait.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
from foundation import scene,show
def pattern(previous):
    for ob in bpy.data.collections['靛蓝女仆 · 衣装裁片'].objects:
        if ob.get('上版上衣'):ob['着装可见']=previous
    for ob in bpy.data.collections['深蓝 · 上衣裁片'].objects:ob['着装可见']=not previous

def render(mode,angle,zone,path,samples=24,scale=100):
    pattern(mode.startswith('prior-'))
    mode=mode.removeprefix('prior-')
    if zone!='upper':
        prior.render(mode,angle,zone,path,samples,scale)
        return
    prior.hairstyle(mode.startswith('old-'))
    prior.donor.choose_face(mode.startswith('source-'))
    show(mode.split('-')[-1])
    a=math.radians(angle)
    target=Vector((0,.025,1.404))
    cam=scene.camera
    cam.location=target+Vector((3*math.sin(a),-3*math.cos(a),.002))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=.55
    scene.render.resolution_x=824;scene.render.resolution_y=538;scene.render.resolution_percentage=scale
    scene.render.engine='CYCLES';scene.cycles.samples=samples;scene.cycles.use_denoising=True
    scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for key in sys.argv[sys.argv.index('--')+1:]:
        mode,zone,angle=key.rsplit('-',2)
        render(mode,int(angle),zone,root/(key+'.png'))
