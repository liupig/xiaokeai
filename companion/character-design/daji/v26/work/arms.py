"""Reproduce the raised-arm shot and elbow flexion with the same lens for either version."""
import bpy,sys,math,json,pickle
from pathlib import Path
from mathutils import Vector,Quaternion
import numpy as np
work=Path(__file__).parent;root=work.parent;rev=root/'review';review=rev
tag,mode=sys.argv[-2:]
draft=mode=='draft'; gray=mode in ['clay','draft']
if draft:
 code=(work/'studio.py').read_text('utf8').split('def save(')[0]
 code=code.replace("native=args[0]=='native';gray=native or args[0]=='gray'",'native=False;gray=True').replace("work/('native.dat' if native else 'refined.dat' if gray else 'look.dat')","work/'temp'/(tag+'.dat')")
 exec(code)
 setup=(work/'views.py').read_text('utf8')
 exec(setup[setup.index('def take('):])
 sc.render.use_persistent_data=True
else:exec((work/'views.py').read_text('utf8'))
arm=next(o for o in sc.objects if o.type=='ARMATURE')
arm.hide_set(False)
if gray:
 for o in sc.objects:
  if o.type=='MESH':o.hide_render=o.name!='Torso'
 light=sc.objects['Pearl'];light.location=Vector((-.71,-.85,2.24))
 light.rotation_euler=(Vector((0,0,1.5))-light.location).to_track_quat('-Z','Y').to_euler()
 light.data.size=.89;light.data.energy=26
clips=json.loads((work/'temp'/((tag if not draft else 'v25')+'-clips.json')).read_text('utf8'))
bb=[arm.pose.bones[n] for n in clips['names']]
exec((work/'joints.py').read_text('utf8'))
def snap(label,act,frame,yaw,x,mid,z,height,w,h,pitch=0):
 global X
 pose(act,frame);X=x
 take(('clay-' if gray else '')+label,yaw,height,w,h,mid,z,pitch,4 if draft else 7)
if gray:
 snap('raise','raise',28,0,1.02,21.0,-1.5,7.13,342,754)
 snap('joint','raise',28,33,1.19,18.94,-.16,2.84,488,486,-5)
 snap('extension','raise',28,12,1.03,20.98,-2.04,8.84,329,810,-38)
 snap('high','hello',40,0,-2.53,18.83,.1,4.18,656,450)
 snap('idle','idle',0,0,0,17.64,.1,3.04,862,373)
 snap('wave','wave',8,-8,-2.86,18.36,-.57,4.96,565,608)
 snap('relax','rest',0,0,2.93,15.44,.1,6.72,360,694)
 snap('elbow','rest',0,90,2.57,15.34,.37,4.57,376,628)
 if draft:sys.exit(0)
 snap('fold','cross',0,0,0,16.94,.1,4.65,792,493)
 snap('back','idle',281,169,0,17.43,.1,3.7,746,368)
 snap('clap','clap',6,21,1.73,17.65,.2,3.0,525,473)
 snap('turn','raise',23,21,1.29,19.25,-.54,3.8,548,534)
 snap('down','raise',63,14,1.54,18.77,-.72,4.47,496,582)
 sys.exit(0)
pose('raise',28)
target=Vector((-.04,.0,20.76))*.08
cam.location=target+Vector((0,-1.765,0))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='PERSP';cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=32;cam.data.lens=32*1.765/(9.34*.08)
sc.render.resolution_x=690;sc.render.resolution_y=875
sc.cycles.samples=14;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX'
sc.render.filepath=str(rev/(tag+'-raise.png'));bpy.ops.render.render(write_still=True)
cam.data.sensor_fit='AUTO'
snap('idle','idle',0,0,0,17.52,.0,10.95,750,890)
snap('wave','wave',8,0,0,17.42,.0,11.50,750,890)
snap('turn','raise',35,34,.4,20.52,-1.,9.33,763,850,-13)
snap('cross','cross',0,0,0,17.45,.12,9.65,720,805)
snap('hello','hello',40,0,-1.35,18.61,.1,9.68,818,763)
snap('reach','raise',59,-22,.15,19.73,-1.,9.67,754,842)
snap('clap','clap',6,30,0,17.53,.0,8.32,704,738)
snap('full','idle',0,-8,0,11.26,0,24.46,824,1450)
