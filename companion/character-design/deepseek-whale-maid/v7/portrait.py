from pathlib import Path
import sys,math,bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'v6'))
from foundation import show,frame,rig,scene

def render(mode,angle,zone,path,samples=22):
    show(mode);rig['尾姿']=float(angle not in (90,270));rig.update_tag();scene.frame_set(scene.frame_current)
    if zone=='full':
        frame(angle,path,samples);return
    a=math.radians(angle);target=Vector((0,.026,1.648))
    cam=scene.camera;cam.location=target+Vector((3*math.sin(a),-3*math.cos(a),.018))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=.394
    sc=scene;sc.render.resolution_x=660;sc.render.resolution_y=720;sc.render.resolution_percentage=100
    sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True
    sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for task in sys.argv[sys.argv.index('--')+1:]:
        mode,zone,angle=task.split('-')
        old=mode=='old'
        render('base' if old else mode,int(angle),zone,(root.parent/'work/tmp' if old else root)/(task+'.png'),12 if old else 24)
