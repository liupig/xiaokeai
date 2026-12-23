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
def strip():
 for o in sc.objects:
  if o.type=='MESH' and o.name.startswith(('03 Hair','04 Hair','05 Hair','07 Hair')):o.hide_render=True
if gray:
 take('left',90,count=10)
 take('eighty',80,count=10)
 take('sixty',60,count=10)
 take('clay90',-90,count=9)
 take('clay68',-68,count=9)
 take('clay45',-45,count=9)
 take('clay00',0,count=9)
 take('clayR',72,count=9)
 if mode!='draft':
  key('まばたき',1);key('あ',.76);take('clay-talk',-70,count=8)
  key('まばたき',0);key('あ',0)
  for o in sc.objects:
   if o.type=='LIGHT':o.location.x*=-1;o.rotation_euler=(Vector((0,0,1.45))-o.location).to_track_quat('-Z','Y').to_euler()
  take('clay-light',58,count=9)
elif mode in ('lips','study'):
 if mode=='study':
  for a in [0,45,53,63,77,90,-45]:
   take('detail'+str(a),a,1.079,702,605,19.68,-1.11,count=13)
  take('quarter',45,count=16)
  take('other',90,count=16)
  take('far',68,count=16)
  take('face',0,261/130,918,783,20.46-46.5/130,0,count=18)
 for i,t in enumerate('あいうえお'):
  key(t,1);take('test'+str(i),-60,1.19,518,411,19.745,-.957,count=10);key(t,0)
else:
 take('stage',85,4.89,845,805,20.36,-.41,4,19)
 take('match',82,3.36,776,885,20.50,-.38,2,13)
 take('profile',80,count=18)
 take('side',-90);take('turn',-68);take('three',-45);take('far',68);take('other',90);take('quarter',45)
 take('face',0,261/130,918,783,20.46-46.5/130,0,count=20)
 if mode!='base':
  take('portrait',-65,3.9,888,1000,20.58,-.283,count=14)
  take('incline',52,2.52,720,750,20.07,-.51,14,12)
  take('raised',-57,2.52,720,750,20.07,-.51,-12,12)
  for i,(a,b,t) in enumerate([(-75,.12,.21),(-63,.47,.49),(-48,1,.8),(-25,.56,.45),(0,0,0),(32,.22,.36),(55,.64,.68),(72,1,.79),(88,0,0)]):
   key('まばたき',b);key('あ',t);take('move'+str(i),a,2.32,550,552,count=9)
  for i,t in enumerate('あいうえお'):
   key(t,1);take('vowel'+str(i),-60,1.19,518,411,19.745,-.957,count=10);key(t,0)
  for i,t in enumerate(('笑い','びっくり','ウィンク','ウィンク右','にこり','怒り','困る')):
   key(t,1);take('expr'+str(i),47 if i%2 else -47,2.32,565,535,count=9);key(t,0)




  for tagname in ('笑い','びっくり','ウィンク','ウィンク右','にこり','怒り','困る'):key(tagname,0)
  # Fixed camera. Pose the neck and head bones independently of the camera orbit.
  from mathutils import Quaternion
  arm=next(o for o in sc.objects if o.type=='ARMATURE')
  for i,(yaw,tilt,lid,speech) in enumerate([(-54,3,0,0),(-32,-9,.18,.63),(0,6,.94,.4),(33,8,.15,.2),(54,-4,0,0)]):
   for bone,fac in [('首',.31),('頭',.69)]:
    b=arm.pose.bones[bone];r=b.bone.matrix_local.to_quaternion()
    b.rotation_quaternion=r.inverted()@Quaternion((0,0,1),math.radians(yaw*fac))@Quaternion((1,0,0),math.radians(tilt*fac))@r
   key('まばたき',lid);key('あ',speech)
   bpy.context.view_layer.update()
   take('rig'+str(i),0,3.74,681,736,20.16,-.12,count=12)
