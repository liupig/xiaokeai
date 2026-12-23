"""Face-only diagnostic rig or full reopened model, using the same camera for both releases."""
from pathlib import Path
from mathutils import Quaternion,Vector
import sys,math,json
work=Path(__file__).resolve().parent
tag,mode=sys.argv[-2:]
draft=mode in ('trial','study','speech')
if draft:
 code=(work/'studio.py').read_text('utf8').split('def save(')[0]
 code=code.replace("native=args[0]=='native';gray=native or args[0]=='gray'","native=False;gray=mode=='trial'").replace("work/('native.dat' if native else 'refined.dat' if gray else 'look.dat')","work/'temp'/(tag+'.dat')")
 exec(code)
 rev=review
 script=(work/'views.py').read_text('utf8')
 exec(script[script.index('def key('):])
 sc.render.use_persistent_data=True
else:exec((work/'views.py').read_text('utf8'))
arm=next(o for o in sc.objects if o.type=='ARMATURE');arm.hide_set(False)
def angle(n,tilt,fac):
 b=arm.pose.bones[n];r=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=r.inverted()@Quaternion((1,0,0),math.radians(tilt*fac))@r
def shot(label,az,h,w,H,y,z,tilt=0,pitch=0,expr={}):
 global X
 for name in ['あ','い','う','え','お','口閉じ','にこり','まばたき','怒り','困る','笑い']:key(name,expr.get(name,0.))
 for bone,fac in [('首',.30),('頭',.70)]:angle(bone,tilt,fac)
 bpy.context.view_layer.update()
 X=0
 take(('clay-' if gray else 'skin-' if draft else '')+label,az,h,w,H,y,z,pitch,7 if draft else 10)
if gray:
 light=sc.objects['Pearl'];light.location=Vector((-.23,-.51,2.48));light.rotation_euler=(Vector((0,-.08,1.60))-light.location).to_track_quat('-Z','Y').to_euler()
 light.data.size=.83;light.data.energy=27
 sc.objects['Bounce'].data.energy=3
if mode=='speech':
 for j,k in enumerate('あいうえお'):
  shot('check'+str(j),-38,1.00,516,408,19.704,-1.04,2,0,{k:1})
 sys.exit(0)
shot('lip',-43,.81,702,440,19.779,-1.134,0,5)
shot('jaw',-86,1.42,780,508,19.772,-.693)
shot('nod',-76,1.68,754,558,19.38,-.777,22,2,{'まばたき':1.,'にこり':.55})
shot('cheek',-47,1.37,717,540,19.82,-.875,4,5)
shot('front',0,261/130,918,783,20.46-46.5/130,0)
shot('side',90,261/130,918,783,20.46-46.5/130,-86/130)
shot('lift',-62,1.76,708,575,20.036,-.52,-19,0,{'あ':.26})
if draft:sys.exit(0)
shot('right',47,1.73,706,590,19.90,-.69,7,1,{'にこり':.5})
shot('other',74,1.75,706,590,19.60,-.80,13,2,{'まばたき':1})
shot('portrait',-39,3.36,858,955,20.04,-.44,4,3)
shot('close',-47,1.24,678,486,19.702,-.993,4,1,{'口閉じ':1})
if not gray and tag=='v25':
 for j,k in enumerate(['あ','い','う','え','お','にこり','口閉じ','怒り','困る']):
  shot('emotion'+str(j),-38,1.00,516,408,19.704,-1.04,2,0,{k:1})
