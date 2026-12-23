"""Check the jaw-to-throat silhouette in extension on the actual armature."""
import sys,bpy,pickle
from pathlib import Path
import numpy as np
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
from mathutils import Quaternion
arm=next(o for o in sc.objects if o.type=='ARMATURE')
for i,(yaw,tilt,speech) in enumerate([(0,-24,0),(34,-26,.29),(68,-23,.22),(86,-19,0),(90,0,0),(-52,-34,.45)]):
 for bone,fac in [('首',.31),('頭',.69)]:
  b=arm.pose.bones[bone];r=b.bone.matrix_local.to_quaternion()
  b.rotation_quaternion=r.inverted()@Quaternion((0,0,1),math.radians(yaw*fac))@Quaternion((1,0,0),math.radians(tilt*fac))@r
 key('あ',speech);bpy.context.view_layer.update()
 take('tilt'+str(i),0,2.49,569,513,19.96,-.22,count=11)
