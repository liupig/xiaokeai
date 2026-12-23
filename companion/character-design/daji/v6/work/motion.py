# Orthographic zero yaw, zero pitch; the reference eye line is row 344.
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1];work=root/'work';rev=root/'review'
tag=sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=str(root.parent/tag/'Daji.blend'),load_ui=False)
sc=bpy.context.scene;cam=sc.camera;sc.render.use_persistent_data=True
cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
for dev in cp.devices:dev.use=dev.type=='OPTIX'
if any(d.use for d in cp.devices):sc.cycles.device='GPU'
def render(n,box,scale=2,samples=12):
 x,y,w,h=box
 cam.location=((x+w/2-276)*.08/130,-6,(20.46+(344-y-h/2)/130)*.08)
 cam.rotation_euler=(math.pi/2,0,0);cam.data.type='ORTHO';cam.data.ortho_scale=max(w,h)*.08/130
 sc.render.resolution_x=w*scale;sc.render.resolution_y=h*scale;sc.render.resolution_percentage=100
 sc.render.filepath=str(rev/(tag+'-'+n+'.png'));sc.cycles.samples=samples;bpy.ops.render.render(write_still=True)
def key(n,v):
 for o in sc.objects:
  if o.type=='MESH' and o.data.shape_keys and n in o.data.shape_keys.key_blocks:o.data.shape_keys.key_blocks[n].value=v
for i,(blink,talk) in enumerate([(0,0),(.35,.18),(.71,.54),(1.,.76),(.59,.4),(.12,.1)]):
 key('まばたき',blink);key('あ',talk);render('motion'+str(i),(123,260,306,261),2,8)
