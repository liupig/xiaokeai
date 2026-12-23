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
if mode in ('base','review','fit','clay'):
 def show(label,az,h,w,H,y,z=0,x=0,b=0):
  global X
  X=x;take(('clay-' if gray else '')+label,az,h,w,H,y,z,b,6 if mode in ('fit','clay') else 12)
 show('body',0,24.5,848,1480,11.33,0,-.79)
 show('swim',0,8.65,944,1038,15.07,-1.)
 show('back',180,12.4,780,1060,11.78,.25)
 show('turn',-43,14.86,760,1100,12.12)
 if mode in ('base','review'):
  show('profile',90,23.96,760,1350,11.4,1.3)
  show('wrap',0,12.44,788,1150,8.326,-.8)
  show('bodice',0,4.4,926,748,17.17,-1.1)
  show('hip',-10,3.58,990,658,12.45,-1.2,-.11)
  show('cuff',15,1.69,610,593,13.10,-.08,3.5)
  show('ankle',8,2.17,610,593,1.41,.32,1.41)
  show('pin',34,3.32,710,741,20.799,-.63,1.14)
  show('collar',0,1.85,702,544,18.97,-.37)
  show('train',155,20.8,941,1386,10.5,.3,-1.06)
if mode in ('cut','sample','study','claycut'):
 for o in sc.objects:
  if o.type=='MESH' and o.name.startswith(('07 Veil','06 Jewels','08 Tail','03 Hair')):o.hide_render=True
 X=0.;take('cut',0,8.64,808,948,15.05,-.93,count=9)
 take('sidecut',42,8.64,758,904,15.05,-.34,count=8)
 take('rearcut',180,8.64,758,904,15.05,.3,count=8)
 for o in sc.objects:
  if o.type=='MESH':o.hide_render=not (o.name.startswith('05 Swim') or (o.name.startswith('06 Jewels') and 15.6<sum(v.co.z for v in o.data.vertices)/len(o.data.vertices)/.08<18.3 and abs(sum(v.co.x for v in o.data.vertices)/len(o.data.vertices)/.08)<1.24))
 take('piece',0,8.74,762,1066,15.125,-.73,count=12)
