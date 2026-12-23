"""Evaluate the final skinned meshes at fixed poses, including head rotation and a trailing swing."""
from pathlib import Path
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np,json
exec((Path(__file__).parent/'views.py').read_text('utf8').split("quick=mode in")[0])
arm=next(o for o in sc.objects if o.type=='ARMATURE')
def rotate(name,ang,tilt,side=0):
 b=arm.pose.bones[name];r=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=r.inverted()@Quaternion((0,0,1),math.radians(ang))@Quaternion((1,0,0),math.radians(tilt))@Quaternion((0,1,0),math.radians(side))@r
def pose(yaw,tilt,trail):
 for name,fac in [('首',.29),('頭',.71)]:rotate(name,yaw*fac,tilt*fac)
 for s in ['左','右']:
  for i in range(1,6):
   rotate('银发'+s+'-'+str(i),-.09*yaw+trail*.44,-.075*tilt-trail*.29,trail*.41)
 bpy.context.view_layer.update()

def test():
 deps=bpy.context.evaluated_depsgraph_get()
 locks=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('03 Hair·') and o.data.materials[0].name in ('MoonSilk','Silk') and o.name.split('·')[1].split(' ·')[0].split('.')[0] in ['Top glint','Return glint','Silvery lift','Lunar fringe','Dew point','Inner petal','Feather return','Soft split','Outer veil','Long crescent','Curved temple','Wing','Temple mist','Temple drop','Cheek line','Wind curl','Parting wisp','Countercurve','Air part','Gossamer','Slipstream']]
 target=[o for o in sc.objects if o.type=='MESH' and (o.name.startswith(('Face_','Eye_','02 Face·')) and o.data.materials[0].name not in ['EarSkin'])]
 def bvh(obs):
  P=[];F=[];names=[]
  for o in obs:
   M=o.evaluated_get(deps).data
   p=np.empty(len(M.vertices)*3,dtype=np.float32);M.vertices.foreach_get('co',p);p=p.reshape(-1,3)/.08
   f=np.empty(len(M.polygons)*3,dtype=np.int32);M.polygons.foreach_get('vertices',f);f=f.reshape(-1,3)
   F.extend((f+len(P)).tolist());P.extend(p.tolist());names.extend([o.name]*len(f))
  return BVHTree.FromPolygons(P,F,all_triangles=True),np.array(P)[np.array(F)].mean(1),names
 a,q,n=bvh(locks);b,_,m=bvh(target)
 hits=a.overlap(b);clash={}
 # Report heights in head space. Forehead root seating is separate from contacts at the eyes.
 b0=arm.pose.bones['頭'];inv=(b0.matrix@b0.bone.matrix_local.inverted()).inverted()
 for i,j in hits:
  name=n[i].split('·')[1].split(' ·')[0].split('.')[0]+' / '+m[j]
  clash.setdefault(name,[]).append(np.array(inv @ Vector(q[i]*.08))/.08)
 return {k:dict(n=len(v),min=np.min(v,axis=0).round(3).tolist(),max=np.max(v,axis=0).round(3).tolist()) for k,v in clash.items()}
poses=[(0,0,0,0,0),(-32,-7,0,0,0),(-32,-7,3,1,0),(32,5,0,0,0),(32,5,-3,0,1),(0,13,1,1,0),(0,-14,-1,0,0),(0,0,0,0,0)]
result={}
for i,(yaw,tilt,trail,eyes,smile) in enumerate(poses):
 pose(yaw,tilt,trail)
 key('まばたき',eyes);key('にこり',smile)
 for name,s in [('狐耳右',-1),('狐耳左',1)]:rotate(name,0,1.3*trail,s*1.83*trail)
 bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get()
 probe=next(o for o in sc.objects if o.name=='03 Hair·Wind curl')
 tip=probe.evaluated_get(deps).data.vertices[-1].co
 b0=arm.pose.bones['頭'];inv=(b0.matrix@b0.bone.matrix_local.inverted()).inverted()
 delta=np.array(inv@tip-probe.data.vertices[-1].co)/.08
 contact=test();print('POSE',i,contact,flush=True)
 result[i]=dict(headDegrees=[yaw,tilt],hairChainTest=trail,blink=eyes,smile=smile,tipDeltaHeadSpace=delta.round(6).tolist(),contacts=contact)
 if mode=='motion':
  take('pose'+str(i),0,5.71,680,718,20.808,.0,count=8)
 if mode=='check':break
(rev/'clearance.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
