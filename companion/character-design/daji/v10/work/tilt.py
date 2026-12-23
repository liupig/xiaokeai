"""Check the jaw-to-throat silhouette in extension on the actual armature."""
import sys,bpy,pickle
from pathlib import Path
import numpy as np
work=Path(__file__).resolve().parent
sys.argv[-2:]=['v10','look']
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
from mathutils import Quaternion
arm=next(o for o in sc.objects if o.type=='ARMATURE')
name='02 Face·Mandible'
for tag in ['E','F']:
 p,n=pickle.load(open(work/(tag+'.dat'),'rb'))[name]
 o=bpy.data.objects[name];me=o.data
 xyz=p[:,[0,2,1]]*.08
 me.vertices.foreach_set('co',xyz.astype('f').ravel())
 if me.shape_keys:me.shape_keys.key_blocks[0].data.foreach_set('co',xyz.astype('f').ravel())
 me.update();me.normals_split_custom_set_from_vertices(n[:,[0,2,1]].tolist());o.update_tag()
 for i,(yaw,tilt,speech) in enumerate([(0,-24,0),(34,-26,.29),(68,-23,.22),(86,-19,0),(90,0,0),(-52,-34,.45)]):
  for bone,fac in [('首',.31),('頭',.69)]:
   b=arm.pose.bones[bone];r=b.bone.matrix_local.to_quaternion()
   b.rotation_quaternion=r.inverted()@Quaternion((0,0,1),math.radians(yaw*fac))@Quaternion((1,0,0),math.radians(tilt*fac))@r
  key('あ',speech);bpy.context.view_layer.update()
  take('tilt'+str(i),0,2.49,569,513,19.96,-.22,count=11)
