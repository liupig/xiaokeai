"""Studio turntable, unchanged neutral head, fixed lighting, smooth 0–45–90° camera orbit."""
import bpy,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
out=root/'work/temp/orbit';out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'Daji.blend'),load_ui=False)
s=bpy.context.scene;cam=s.camera
cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
for dev in cp.devices:dev.use=dev.type=='OPTIX'
if any(d.use for d in cp.devices):s.cycles.device='GPU'
s.render.use_persistent_data=True;s.render.film_transparent=False
s.render.resolution_percentage=100
s.render.resolution_x=800;s.render.resolution_y=864
s.cycles.samples=19;s.cycles.use_denoising=True;s.cycles.denoiser='OPTIX'
s.render.image_settings.file_format='PNG'
nt=s.world.node_tree;output=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD')
lit=output.inputs['Surface'].links[0].from_node
path=nt.nodes.new('ShaderNodeLightPath');sw=nt.nodes.new('ShaderNodeMixShader')
wall=nt.nodes.new('ShaderNodeBackground');wall.inputs[0].default_value=(.042,.057,.112,1);wall.inputs[1].default_value=.82
nt.links.new(path.outputs['Is Camera Ray'],sw.inputs[0]);nt.links.new(lit.outputs[0],sw.inputs[1]);nt.links.new(wall.outputs[0],sw.inputs[2]);nt.links.new(sw.outputs[0],output.inputs['Surface'])
focus=Vector((0,-.826*.08,20.04*.08));cam.data.type='ORTHO';cam.data.ortho_scale=2.63*.08
for i in range(98):
 t=(i%49)/48;angle=math.pi/4*((i//49)+t*t*(3-2*t))
 cam.location=focus+6*Vector((math.sin(angle),-math.cos(angle),.025))
 cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(out/('f%03d.png'%i));bpy.ops.render.render(write_still=True)
