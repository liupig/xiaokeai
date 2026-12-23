"""Replay the recorded PMX physics sample poses on the matching skinned Blender geometry."""
from pathlib import Path
from mathutils import Quaternion
import json
exec((Path(__file__).parent/'views.py').read_text('utf8').split("quick=mode in")[0])
arm=next(o for o in sc.objects if o.type=='ARMATURE')
samples=json.loads((rev/'physics.json').read_text('utf8'))
def transform(name,rot,pos=Vector((0,0,0))):
 b=arm.pose.bones[name];r=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=r.inverted()@rot@r
 b.location=r.inverted()@pos
def vec(v):
 x,y,z=v;return Vector((x,-z,y))*.08
tips={}
for s in ('左','右'):
 ob=next(o for o in sc.objects if o.name.startswith('04 Ears·耳窝'+s))
 tips[s]=(ob,max(ob.data.vertices,key=lambda v:v.co.z).index)
results=[]
for i,row in enumerate(samples['snaps']):
 transform('頭',Quaternion((0,0,1),row['yaw'])@Quaternion((1,0,0),row['tilt']))
 for name,d in row['bones'].items():
  x,y,z,w=d['q']
  transform(name,Quaternion((w,x,-z,y)),vec(d['t']))
 key('まばたき',1.0 if i in (2,5) else 0.)
 bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get()
 b=arm.pose.bones['頭'];inv=(b.matrix@b.bone.matrix_local.inverted()).inverted()
 error={}
 for s,(o,j) in tips.items():
  p=o.evaluated_get(deps).data.vertices[j].co
  q=inv@p-b.bone.head_local
  ref=vec(row['points']['tip'+s])
  error[s]=(ref-q).length*1000
 results.append(dict(frame=row['i'],pmxToBlenderTipErrorMM=error))
 print('TIP MATCH',i,error,flush=True)
 if mode=='motion':take('pose'+str(i),0,5.67,620,689,21.149,0,count=8)
(rev/'pose-match.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
assert max(max(d['pmxToBlenderTipErrorMM'].values()) for d in results)<.04
