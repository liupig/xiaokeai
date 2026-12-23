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
 target=Vector((X*.08,focus*.08,mid*.08));cam.location=target+6*Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))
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

X=0.
quick=mode in ('draft','test')
def study(az,name,pitch=0):
 take(('clay-' if gray else '')+name,az,5.38,680 if quick else 980,755 if quick else 1088,21.16,0,pitch,4 if quick else 10)
study(0,'front');study(42,'turn',4);study(88,'side');study(162,'back',6)
X=1.14
take(('clay-' if gray else '')+'ear',17,2.61,660 if quick else 890,793 if quick else 1070,22.455,-.07,4,5 if quick else 14)
if not quick:
 X=0;study(-36,'left',-4)
 take(('clay-' if gray else '')+'look',0,10.82,925,1200,18.61,0,count=9)
 for ob in sc.objects:
  if ob.type=='MESH':ob.hide_render=not ob.name.startswith(('04 Ears·','03 Hair·Ear silk','03 Hair·Soft inner plume','03 Hair·Temple feather','03 Hair·Ear tuft ends'))
  if tag=='v21' and ob.type=='MESH' and '右' in ob.name:ob.hide_render=True
 X=1.071
 for i in [0,49,128]:
  take(('clay-' if gray else '')+'solo'+str(i),i,2.72,692,922,22.392,-.02,3,10)
