"""Same-camera views of the actual Blender armature using the stage's local bone samples."""
from pathlib import Path
from mathutils import Quaternion,Matrix,Vector
import math,json,bmesh
exec((Path(__file__).parent/'views.py').read_text('utf8').split("quick=mode in")[0])
arm=next(o for o in sc.objects if o.type=='ARMATURE')
arm.hide_set(False)
clips=json.loads((work/'temp'/(tag+'-clips.json')).read_text('utf8'))
bb=[arm.pose.bones[n] for n in clips['names']]
body=sc.objects['Torso']
for o in list(sc.objects):
 if o.type=='MESH' and o.name!='Torso' and 'Nail' not in o.name:
  bpy.data.objects.remove(o,do_unlink=True)
# Isolate one limb in bind coordinates so no torso, sleeve or second hand occludes the joint.
def trim(xyz,name):
 obj=body.copy();obj.data=body.data.copy();obj.name=name
 sc.collection.objects.link(obj)
 bm=bmesh.new();bm.from_mesh(obj.data)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not xyz(v.co/.08)],context='VERTS')
 bm.to_mesh(obj.data);bm.free();obj.data.update()
 for f in obj.data.polygons:f.use_smooth=True
 return obj
r=trim(lambda p:p.x<-1.86 and (p.z>13.64 or p.x<-2.84) and p.z>10.25 and p.z<16.98,'right')
l=trim(lambda p:p.x>1.86 and (p.z>13.64 or p.x>2.84) and p.z>10.25 and p.z<16.98,'left')
foot=trim(lambda p:p.z<3.15 and p.x<0,'foot')
nails=sc.objects['Down_Nail'];bm=bmesh.new();bm.from_mesh(nails.data);bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x>0],context='VERTS');bm.to_mesh(nails.data);bm.free()
def rot(b,Q,t=Vector()):
 R=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=R.inverted()@Q@R;b.location=R.inverted()@t
def pose(key,i=0):
 for b in bb:b.rotation_quaternion=Quaternion();b.location=Vector()
 if key in clips['clips']:
  for j,(x,y,z,w,tx,ty,tz) in clips['clips'][key]['frames'][i].items():
   rot(bb[int(j)],Quaternion((w,x,-z,y)),Vector((tx,-tz,ty))*.08)
 else:
  for k,s in [(0,-1),(36,1)]:
   if key=='bend':
    rot(bb[47+k],Quaternion((.93,-.3*s,.23*s),math.radians(-i)))
    rot(bb[52+k],Quaternion((.75,.60*s,-.13*s),math.radians(i)))
    for d in [59,63,67,71]:
     for a in range(3):rot(bb[k+d+a],Quaternion((-.636,-s*.758,.09*s),math.radians(i*(1 if a==1 else .65))))
   if key=='feet':rot(bb[209 if s<0 else 213],Quaternion((1,0,0),math.radians(i)))
 bpy.context.view_layer.update()
def dot(i):return bb[i].matrix.translation
cam.data.type='ORTHO'
sc.render.resolution_x=578;sc.render.resolution_y=568
sc.cycles.samples=10;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX'
def shot(file,kind='wrist',left=False,off=0):
 k=36 if left else 0
 for o in sc.objects:
  if o.type=='MESH':o.hide_render= not ((kind=='foot' and (o==foot or o.name=='Down_Nail')) or (kind!='foot' and (o==(l if left else r) or o.name=='Up_Nail '+('L' if left else 'R'))))
 wrist=dot(k+52);middle=dot(k+63);pinky=dot(k+71);index=dot(k+59)
 span=pinky-index;axis=(wrist-middle).normalized()
 front=span.cross(axis).normalized()*(-1 if left else 1)
 if kind=='elbow':
  center=dot(k+47);a=(dot(k+42)-center).normalized();b=(wrist-center).normalized()
  axis=(a-b).normalized();front=a.cross(b).normalized()*(1 if left else -1);size=2.65
 elif kind=='foot':
  center=dot(209)+Vector((0,-.65,.04))*.08;axis=Vector((0,0,1));front=Vector((-1,-.35,.23));size=3.6
 elif kind=='hand':
  center=middle+(middle-wrist)*.02;size=2.55
 elif kind=='finger':
  center=middle+(index-middle)*.49+(dot(k+60)-index)*.52;size=1.33
 else:
  center=wrist+(middle-wrist)*.18;size=1.54
  axis=((dot(k+47)-wrist).normalized()+axis).normalized()
 if off:front=Quaternion(axis,math.radians(off))@front
 y=axis.normalized();x=y.cross(front).normalized();z=x.cross(y).normalized()
 Q=Matrix((x,y,z)).transposed().to_quaternion();cam.location=center+z*4;cam.rotation_euler=Q.to_euler();cam.data.ortho_scale=size*.08
 for name,offset in [('Pearl',(-1.1,.94,1.21)),('Sun',(1.1,.05,-.51)),('Bounce',(.35,-.54,1.22))]:
  o=sc.objects[name];o.location=center+Q@Vector(offset);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
 sc.render.filepath=str(rev/(tag+'-'+file+'.png'));bpy.ops.render.render(write_still=True)
pose('bind');shot('rest','hand');shot('wrist0','wrist',False,110)
pose('bend',18);shot('light','hand');shot('lightwrist','wrist',False,115);shot('lightelbow','elbow')
pose('idle',241);shot('idle','wrist',False,120)
pose('wave',8);shot('wave','hand');shot('waveelbow','elbow')
pose('clap',6);shot('clap','wrist',False,124);shot('claphand','hand');shot('left','hand',True,175)
pose('pose',24);shot('turnelbow','elbow',True);shot('turnwrist','wrist',True,40)
pose('cross');shot('cross','elbow');shot('fold','hand')
pose('heart',4);shot('finger','finger');shot('heart','hand')
pose('feet',18);shot('ankle','foot')
pose('wave',14);shot('shoe','foot')
