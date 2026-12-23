"""Lookdev orbit. Fixed-pose turn to complement the rig movement tests."""
from pathlib import Path
exec((Path(__file__).parent/'movement.py').read_text('utf8').split('def test():')[0])
from math import pi,cos,sin
out=root/'work/temp/orbit17';out.mkdir(parents=True,exist_ok=True)
# Soft cool fill opposite the sunlight to keep the edges on the unlit side.
light=bpy.data.lights.new('Blue edge','AREA');light.energy=17.0;light.color=(.60,.748,1);light.shape='DISK';light.size=.77
o=bpy.data.objects.new('Blue edge',light);sc.collection.objects.link(o);o.location=(-1.1,.67,1.72)
o.rotation_euler=(Vector((0,0,1.33))-o.location).to_track_quat('-Z','Y').to_euler()
back.inputs[0].default_value=(.024,.042,.098,1)
sc.cycles.samples=9;sc.cycles.denoiser='OPTIX';sc.cycles.use_denoising=True
sc.render.resolution_x=800;sc.render.resolution_y=960;cam.data.ortho_scale=.08*11.79
focus=Vector((0,.009,17.965*.08))
# Fixed neutral pose keeps silhouettes comparable all the way around.
for i in range(144):
 t=i/144;w=2*pi*t
 theta=(w-.246*sin(2*w))
 cam.location=focus+6*Vector((sin(theta),-cos(theta),.019+.012*sin(w)))
 cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 sc.render.filepath=str(out/('f%03d.png'%i));bpy.ops.render.render(write_still=True)
