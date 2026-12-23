from pathlib import Path
import bpy,sys,math
from mathutils import Vector
base=Path(__file__).resolve().parents[1];tag=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=str(base.parent/tag/'Daji.blend'),load_ui=False)
sc=bpy.context.scene;cam=sc.camera
cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
for dev in cp.devices:dev.use=dev.type=='OPTIX'
if any(d.use for d in cp.devices):sc.cycles.device='GPU'
sc.cycles.samples=9;sc.render.use_persistent_data=True
def look(n,a,h,t,w=530,height=652,el=0):
 aa=math.radians(a);x,y,z=t;T=Vector((x,z,y))*.08
 cam.location=T+Vector((math.sin(aa)*6,-math.cos(aa)*6,el));cam.rotation_euler=(T-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=h*.08*max(w/height,1)
 sc.render.resolution_x=w;sc.render.resolution_y=height;sc.render.resolution_percentage=100
 sc.render.filepath=str(base/'review'/(tag+'-'+n+'.png'));bpy.ops.render.render(write_still=True)
def expression(name,v):
 for o in sc.objects:
  if o.type=='MESH' and o.data.shape_keys and name in o.data.shape_keys.key_blocks:o.data.shape_keys.key_blocks[name].value=v
look('face',0,4.93,(0,20.73,0),814,934)
look('profile',77,4.93,(0,20.73,.02),814,934)
look('gather',180,5.28,(0,20.64,0),794,923)
look('flow',-169,10.26,(0,18.32,.81),752,1040)
for s,n in [(1,'left'),(-1,'right')]:look(n,0,2.9,(s*3.99,12.02,-.3),428,640)
look('dorsal',48,2.76,(4.01,12.04,-.38),440,640)
look('mouth',0,1.068,(0,19.844,-1.29),590,426)
expression('にこり',.72);expression('あ',.62)
look('talk',0,1.068,(0,19.844,-1.29),590,426)
expression('にこり',0);expression('あ',0)
if tag=='v4':
 look('front',0,24.26,(-.52,11.36,0),780,1536)
 look('turn',34,24.26,(-.52,11.36,0),718,1320)
 for i,key in enumerate('あいうえお'):
  expression(key,1);look('vowel'+str(i),-14,1.15,(0,19.84,-1.29),470,350);expression(key,0)
