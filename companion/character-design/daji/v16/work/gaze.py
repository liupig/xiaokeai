"""Inspect the rig at opposed looks, head extension and flexion."""
from pathlib import Path
work=Path(__file__).resolve().parent
exec((work/'turn.py').read_text('utf8').split('\nif gray:')[0])
from mathutils import Quaternion
arm=next(o for o in sc.objects if o.type=='ARMATURE')
def rotate(bone,twist,pitch):
 b=arm.pose.bones[bone];r=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=r.inverted()@Quaternion((0,0,1),math.radians(twist))@Quaternion((1,0,0),math.radians(pitch))@r
for i,(head,tilt,look,pitch,lid,az) in enumerate([
 (0,0,-5,0,0,0),(0,0,0,0,.58,0),(0,0,0,0,1,0),(0,0,5,0,0,0),
 (0,0,0,-2.5,0,74),(0,0,0,0,.5,74),(0,0,0,0,1,74),(0,0,0,2.5,0,74),
 (10,13,0,0,0,-62),(-14,17,0,0,.38,65),(-25,-19,1,0,0,48),(26,-15,-1,0,0,-47)]):
 for bone,fac in [('首',.31),('頭',.69)]:rotate(bone,fac*head,fac*tilt)
 for bone in ('左目','右目'):rotate(bone,look,pitch)
 key('まばたき',lid);bpy.context.view_layer.update()
 take('gaze'+str(i),az,2.17 if i<8 else 3.05,605,572,20.22 if i<8 else 20.03,-.69 if i<8 else -.18,count=9)
