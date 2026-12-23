"""Inspect the clothed model at the same key frames as the close-ups."""
from pathlib import Path
from mathutils import Quaternion,Vector
import json,math
exec((Path(__file__).parent/'views.py').read_text('utf8').split('quick=mode in')[0])
arm=next(o for o in sc.objects if o.type=='ARMATURE')
arm.hide_set(False)
clips=json.loads((work/'temp'/(tag+'-clips.json')).read_text('utf8'))
bb=[arm.pose.bones[n] for n in clips['names']]
source=(work/'joints.py').read_text('utf8')
exec(source[source.index('def rot('):source.index('def dot(')])
for act,i in [('hello',40),('pose',24),('cross',0),('clap',6),('idle',241),('wave',8)]:
 pose(act,i)
 X=0
 take('overall-'+act,0,12.4,660,638,16.65,0,count=4)
