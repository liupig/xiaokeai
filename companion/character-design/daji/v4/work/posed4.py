# Reproduce the same local rotations exported by the actual xkMotion loader.
import json,sys,bpy,math
from pathlib import Path
from mathutils import Quaternion,Vector
root=Path(__file__).resolve().parents[1];work=root/'work';rev=root/'review'
for tag in ('v3','v4'):
 bpy.ops.wm.open_mainfile(filepath=str(root.parent/tag/'Daji.blend'),load_ui=False)
 cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
 for dev in cp.devices:dev.use=dev.type=='OPTIX'
 sc=bpy.context.scene
 if any(d.use for d in cp.devices):sc.cycles.device='GPU'
 sc.cycles.samples=8;sc.render.use_persistent_data=True;cam=sc.camera
 rig=next(o for o in sc.objects if o.type=='ARMATURE')
 B=json.loads((work/(tag+'-bones.json')).read_text('utf8'))
 rig.hide_set(False)
 def setframe(action,t):
  frames=json.loads((work/(tag+'-'+action+'.json')).read_text('utf8'))
  for j,(x,y,z,w) in enumerate(frames[str(t)]):
   name=B[j][0];pb=rig.pose.bones.get(name)
   if not pb:continue
   Q=pb.bone.matrix_local.to_quaternion()
   pb.rotation_quaternion=Q.inverted()@Quaternion((w,x,-z,y))@Q
  bpy.context.view_layer.update()
 def shot(side,name,theta):
  k=52 if side=='R' else 88
  T=sum([rig.pose.bones[B[k+j][0]].matrix.translation for j in [0,7,8,11,12,14,16,19,21]],Vector())/9
  d=math.radians(theta)
  cam.location=T+Vector((math.sin(d)*6,-math.cos(d)*6,.42))
  cam.rotation_euler=(T-cam.location).to_track_quat('-Z','Y').to_euler()
  cam.data.ortho_scale=2.875*.08
  sc.render.resolution_x=518;sc.render.resolution_y=600;sc.render.resolution_percentage=100
  sc.render.filepath=str(rev/(tag+'-'+name+'.png'));bpy.ops.render.render(write_still=True)
 setframe("idle-breathing",8)
 shot('R','idle-R',-24);shot('L','idle-L',24)
 setframe('wave',8);shot('R','wave-R',-16);shot('L','wave-L',19)
