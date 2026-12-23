"""Evaluate the final skinned meshes at fixed poses, including head rotation and a trailing swing."""
from pathlib import Path
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np,json
exec((Path(__file__).parent/'views.py').read_text('utf8').split("if mode in ['full'")[0])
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
 hair=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('03 Hair·') and o.data.materials[0].name=='Hair']
 target=[o for o in sc.objects if o.type=='MESH' and (o.name=='Torso' or o.name.startswith('05 Swim·'))]
 def bvh(obs,limit):
  P=[];F=[];names=[]
  for o in obs:
   M=o.evaluated_get(deps).data
   p=np.empty(len(M.vertices)*3,dtype=np.float32);M.vertices.foreach_get('co',p);p=p.reshape(-1,3)/.08
   f=np.empty(len(M.polygons)*3,dtype=np.int32);M.polygons.foreach_get('vertices',f);f=f.reshape(-1,3)
   low,high=limit
   f=f[(np.max(p[f,2],axis=1)>low)&(np.min(p[f,2],axis=1)<high)]
   if not len(f):continue
   F.extend((f+len(P)).tolist());P.extend(p.tolist());names.extend([o.name]*len(f))
  return BVHTree.FromPolygons(P,F,all_triangles=True),np.array(P)[np.array(F)].mean(1),names
 a,q,n=bvh(hair,(12.85,19.15));b,_,m=bvh(target,(12.62,19.41))
 hits=a.overlap(b);clash={}
 for i,j in hits:
  name=n[i].split(' ·')[0].split('.')[0]+' / '+m[j]
  clash.setdefault(name,[]).append(q[i])
 return {k:[len(v),np.mean(v,axis=0).round(3).tolist()] for k,v in clash.items()}
poses=[(0,0,0),(-32,-7,0),(-32,-7,3),(32,5,0),(32,5,-3),(0,-14,-1),(0,13,1),(0,0,0)]
result={}
for i,par in enumerate(poses):
 pose(*par)
 contact=test();print('POSE',par,contact,flush=True)
 result[i]=dict(headDegrees=par,intersections=contact)
 if mode=='motion' and i in [0,1,2,3,4,5,6,7]:
  take('pose'+str(i),-26 if i in [1,2] else 150 if i in (3,4) else 0,10.95,672,765,18.02,.0,count=6)
(rev/'clearance.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
