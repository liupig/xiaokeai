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
render('face',(123,260,306,261),3,20)
render('portrait',(0,0,552,644),2,16)
render('eye',(286,287,126,106),5,11)
render('mouth',(203,366,146,115),5,11)
key('まばたき',1);key('あ',.85);render('speech',(123,260,306,261),2)
key('まばたき',0);key('あ',0);key('にこり',.84);render('smile',(123,260,306,261),2)
if tag=='v6':
 key('にこり',0)
 for j,n in enumerate('あいうえお'):
  key(n,1);render('vowel'+str(j),(185,370,182,118),3,8);key(n,0)
 for j,n in enumerate(['ウィンク','ウィンク右','笑い','怒り','困る','びっくり']):
  key(n,1);render('expression'+str(j),(132,265,288,222),2,8);key(n,0)
 sc.cycles.use_denoising=False;render('front',(-699,-54,1820,3172),1,16)
