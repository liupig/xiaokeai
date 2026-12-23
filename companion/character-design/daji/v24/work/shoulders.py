"""Consistent orthographic views of the torso. Review the shoulder alone and under the actual hair."""
from pathlib import Path
from mathutils import Quaternion,Vector
import sys,json,math
work=Path(__file__).parent
tag,mode=sys.argv[-2:]
draft=mode=='draft'
if draft:
 code=(work/'studio.py').read_text('utf8').split('def save(')[0]
 code=code.replace("native=args[0]=='native';gray=native or args[0]=='gray'",'native=False;gray=True').replace("work/('native.dat' if native else 'refined.dat' if gray else 'look.dat')","work/'temp'/(tag+'.dat')")
 exec(code)
 rev=review
 setup=(work/'views.py').read_text('utf8')
 exec(setup[setup.index('def take('):])
 sc.render.use_persistent_data=True
else:
 exec((work/'views.py').read_text('utf8'))
arm=next(o for o in sc.objects if o.type=='ARMATURE')
arm.hide_set(False)
if gray:
 for o in sc.objects:
  if o.type=='MESH':o.hide_render=o.name!='Torso'
tagclip=tag if not draft and (work/'temp'/(tag+'-clips.json')).exists() else 'v23'
clips=json.loads((work/'temp'/(tagclip+'-clips.json')).read_text('utf8'))
bb=[arm.pose.bones[n] for n in clips['names']]
exec((work/'joints.py').read_text('utf8'))
def snap(label,act,frame,yaw=0,x=0,height=2.73,mid=18.09,w=920,h=384,pitch=0):
 global X
 pose(act,frame)
 X=x
 take(('clay-' if gray else '')+label,yaw,height,w,h,mid,.085,pitch,4 if draft else 7)
if mode in ('clay','draft','look','detail'):
 def close(label,act,i,offset,mid,yaw,focus,height=2.36,w=720,h=536):
  global X
  pose(act,i);X=offset
  take(('clay-' if gray else '')+label,yaw,height,w,h,mid,focus,1,6 if gray else 8)
 if gray:
  # Isolate the deltoid for grazing light without changing the mesh or material.
  light=sc.objects['Pearl'];light.location=Vector((-1.35,-.50,1.93))
  light.rotation_euler=(Vector((0,0,1.4))-light.location).to_track_quat('-Z','Y').to_euler()
  light.data.size=.84
  light.data.energy=44
 if mode in ('clay','detail'):
  close('knee-peak','idle',39,1.44,7.014,-14,-1.53,3.02,576,610)
  close('thigh','idle',39,1.28,10.91,29,-.12,2.72,576,610)
 if mode=='detail':
  close('joint','heart',4,1.13,18.06,13,-3.35,2.85)
  sys.exit(0)
 close('reach','hello',40,-1.96,17.96,-11,.17,2.77)
 close('underarm','wave',8,-2.28,17.88,27,.10,2.65)
 close('bend','cross',0,1.80,18.06,33,-.05,2.58)
 close('drape','idle',281,-2.12,17.82,-12,.18,2.75)
 close('upper','clap',6,1.83,17.76,19,.20,2.70)
 close('joint','heart',4,1.13,18.06,13,-3.35,2.85)
 close('legs','rest',0,0,6.24,-32,.2,6.12,570,700)
 close('waist','rest',0,0,13.63,10,.05,3.52,776,540)
 if draft:sys.exit(0)
if mode in ('peak','clay'):
 snap('peakR','idle',212)
 snap('peakL','idle',200)
 if tag=='v24':
  # The Blender pose constraint, including the two different rest frames, must match the exported grant.
  metrics={}
  for act,i in [('idle',0),('idle',212),('idle',200),('wave',8),('hello',40),('clap',6),('pose',24),('cross',0),('heart',4)]:
   pose(act,i)
   for j in (265,266):
    g=bb[j]
    delta=g.parent.matrix.inverted()@g.matrix
    local=g.parent.bone.matrix_local.inverted()@g.bone.matrix_local
    base=g.parent.bone.matrix_local.to_quaternion()
    actual=base@(delta@local.inverted()).to_quaternion()@base.inverted()
    x,y,z,w=clips['clips'][act]['frames'][i].get(str(j),[0,0,0,1])[:4]
    expected=Quaternion((w,x,-z,y))
    err=actual.rotation_difference(expected).angle
    metrics[f'{act}-{i}-{j}']=abs(math.degrees(min(err,math.tau-err)))
  (rev/'shoulder-constraints.json').write_text(json.dumps({'modelSHA256':clips['hash'],'angleErrorsDegrees':metrics},indent=2),'utf8')
  print('max angle error',max(metrics.values()))
  assert max(metrics.values())<.1
 if mode=='peak':sys.exit(0)
if mode=='overview':
 snap('stage-body','idle',0,0,0,11.8,17.1,754,910)
 snap('stage-wave','wave',8,0,0,11.8,17.1,754,910)
 snap('stage-pose','pose',24,0,0,12.6,17.1,900,910)
 sys.exit(0)
snap('idle','idle',0)
snap('raised','idle',281)
snap('breath','idle',241)
snap('high','hello',40,0,-1.85,3.62,17.98,600,480)
snap('wave','wave',8,-18,-1.65,3.42,17.99,600,480,3)
snap('three','idle',0,47,1.52,3.34,17.92,600,480,4)
snap('fold','cross',0,0,0,3.5,18.08,872,462)
snap('back','idle',281,172,0,3.1,18.04,892,423)
snap('rest','rest',0)
if not draft:
 snap('clap','clap',6)
 snap('heart','heart',4)
 snap('side','idle',241,-84,-1.74,3.54,17.94,600,480,3)
 if not gray:
  snap('stage-body','idle',0,0,0,11.8,17.1,754,910)
  snap('stage-wave','wave',8,0,0,11.8,17.1,754,910)
  snap('stage-pose','pose',24,0,0,12.6,17.1,900,910)
