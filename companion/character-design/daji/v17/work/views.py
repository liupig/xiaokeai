import bpy,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1];rev=root/'review';work=root/'work'
tag,mode=sys.argv[-2:];gray=mode in ('clay','draft','relight')
bpy.ops.wm.open_mainfile(filepath=str(work/'temp/v37.blend' if tag=='v37' else root.parent/tag/('01-Daji-clay.blend' if gray else 'Daji.blend')),load_ui=False)
sc=bpy.context.scene;cam=sc.camera;sc.render.use_persistent_data=True
cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
for dev in cp.devices:dev.use=dev.type=='OPTIX'
if any(d.use for d in cp.devices):sc.cycles.device='GPU'
sc.render.resolution_percentage=100
def key(n,v):
 for o in sc.objects:
  if o.type=='MESH' and o.data.shape_keys and n in o.data.shape_keys.key_blocks:o.data.shape_keys.key_blocks[n].value=v
def take(name,yaw,h=2.19,w=740,height=702,mid=20.095,focus=-.624,pitch=0,count=11):
 a=math.radians(yaw);b=math.radians(pitch)
 target=Vector((0,focus*.08,mid*.08));cam.location=target+6*Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.type='ORTHO';cam.data.ortho_scale=h*.08*max(w/height,1)
 if name=='stage':
  cam.data.type='PERSP';cam.data.lens=72;cam.data.sensor_width=36
  cam.location=target+(cam.location-target).normalized()*(h*.08*2*max(w/height,1))
 sc.render.resolution_x=w;sc.render.resolution_y=height
 sc.render.filepath=str(rev/(tag+'-'+name+'.png'));sc.cycles.samples=count*2;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX'
 bpy.ops.render.render(write_still=True)

sc.render.film_transparent=False
bg=sc.world.node_tree.nodes.get('Background')
node=sc.world.node_tree.nodes
nt=sc.world.node_tree
mix=node.new('ShaderNodeMixShader');back=node.new('ShaderNodeBackground');rays=node.new('ShaderNodeLightPath')
back.inputs[0].default_value=(.057,.083,.147,1);back.inputs[1].default_value=.83
nt.links.new(rays.outputs[0],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(back.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],next(n for n in node if n.type=='OUTPUT_WORLD').inputs[0])
if mode in ['full','draft','clay','quick','check']:
 for az in ([0,180] if mode=='quick' else [0,180,90,-38,142] if mode=='full' else [0,180,90]):
  take(('clay' if gray else 'hair')+str(az),az,11.68,924 if mode in ['full','check'] else 672,1155 if mode in ['full','check'] else 840,17.96,0 if az in [0,180] else .25,count=11 if mode=='full' else 5)
