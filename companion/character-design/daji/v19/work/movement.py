"""Evaluate the final skinned meshes at fixed poses, including head rotation and a trailing swing."""
from pathlib import Path
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
import numpy as np,json
exec((Path(__file__).parent/'views.py').read_text('utf8').split("if mode in ('base'")[0])
arm=next(o for o in sc.objects if o.type=='ARMATURE')
def rotate(name,ang,tilt,side=0):
 b=arm.pose.bones[name];r=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=r.inverted()@Quaternion((0,0,1),math.radians(ang))@Quaternion((1,0,0),math.radians(tilt))@Quaternion((0,1,0),math.radians(side))@r

def contact():
 deps=bpy.context.evaluated_depsgraph_get()
 target=[sc.objects['Torso']]
 wear=[o for o in sc.objects if o.type=='MESH' and o.name.startswith(('05 Swim·','07 Veil·','06 Jewels·Festoon','06 Jewels·Pearl string'))]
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

 a,q,n=bvh(wear,(2.5,19.1));b,_,m=bvh(target,(2.5,19.1))
 hits=a.overlap(b);clash={}
 for i,j in hits:clash.setdefault(n[i].split('.')[0],[]).append(q[i])
 return {k:[len(v),np.mean(v,axis=0).round(3).tolist(),np.min(v,axis=0).round(3).tolist(),np.max(v,axis=0).round(3).tolist()] for k,v in clash.items()}
B=next(o for o in sc.objects if o.type=='ARMATURE')
from pickle import load
bones=load(open(work/'look.dat','rb'))[1]
def pose(angle,tilt,step,flutter):
 for i,k in [(19,.35),(20,.29),(21,.36)]:
  rotate(bones[i][0],angle*k,tilt*k,.15*angle*k)
 for i,s in [(207,-1),(211,1)]:rotate(bones[i][0],0,s*step,0)
 for i,s in [(42,-1),(78,1)]:rotate(bones[i][0],0,-s*step,-s*abs(angle)*.6)
 for i in [217,222,227,232]:
  for k in range(5):rotate(bones[i+k][0],.17*flutter,.31*flutter,(-1 if i>226 else 1)*flutter*(.44 if k==0 else .16))
 bpy.context.view_layer.update()
poses=[(0,0,0,0),(-17,4,0,2.5),(16,-3,0,3),(0,0,10,3.2),(9,3,-10,2),(0,0,0,0)]
res={}
for i,angles in enumerate(poses):
 pose(*angles);result=contact()
 print('CHECK',i,result,flush=True);res[i]={'angles':angles,'intersections':result}
 if mode=='motion':
  if i==5:key('まばたき',1.)
  take('pose'+str(i),[0,-33,32,125,-40,0][i],19.94,642,958,12.87,.0,count=8)
 if mode=='probe':break
(rev/('fit-'+tag+'-'+mode+'.json')).write_text(json.dumps(res,ensure_ascii=False,indent=2),'utf8')
