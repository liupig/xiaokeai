from pathlib import Path
import sys,json,math
import bpy,numpy as np
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from foundation import body,rig,root,show,coordinates
study=bpy.data.objects['试衣底模 · 小可爱'];assert study.visible_get() and body.hide_render
assert body.data==study.data and body.data.library==rig.data.library and not body.data.library.is_missing
assert len(body.data.shape_keys.key_blocks)==136
assert body.modifiers['身形精修 · 绑定前'].node_group==study.modifiers['身形精修 · 绑定前'].node_group
def evaluated(o):return o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
def xyz(o):return coordinates(evaluated(o))
me=evaluated(study);points=coordinates(me)
feet=np.unique([i for f in me.polygons if f.material_index==38 for i in f.vertices]);foot=points[feet]
for side in (-1,1):
    one=foot[foot[:,0]*side>0]
    for y in (-.02,.1):
        floor=one[abs(one[:,1]-y)<.011,2].min()
        assert -.004<floor<.004
show('dressed');assert body.visible_get() and study.hide_render
me=evaluated(body);points=coordinates(me);rest=np.empty_like(points)
me.attributes['makeup_rest'].data.foreach_get('vector',rest.ravel())
ids=np.unique([i for f in me.polygons if f.material_index==30 for i in f.vertices])
for side,lr,lab in ((1,'左','R'),(-1,'右','L')):
    sleeve=bpy.data.objects['07_泡袖_'+lab];cuff=bpy.data.objects['09_翻边袖口_'+lab]
    sm=evaluated(sleeve);q=coordinates(sm)
    tree=BVHTree.FromPolygons(q.tolist(),[f.vertices[:] for f in sm.polygons])
    skin=points[ids[(rest[ids,0]*side>.22)&(points[ids,2]>1.095)&(points[ids,2]<1.345)]]
    ease=[]
    for x,y,z in skin:
        at=q[abs(q[:,2]-z)<.0025]
        if len(at)<4:continue
        cx,cy=(at[:,:2].min(0)+at[:,:2].max(0))*.5
        r=Vector((x-cx,y-cy,0));length=r.length
        if length<.001:continue
        d=r.normalized();center=Vector((cx,cy,z));hit,*_=tree.ray_cast(center+.105*d,-d,.105)
        if hit is not None:ease.append(1000*((hit-center).dot(d)-length))
    print('Sleeve clearance (mm):',lab,len(ease),np.percentile(ease,[0,1,50]).round(2),flush=True)
    assert len(ease)>300 and min(ease)>0
    bone=rig.pose.bones[lr+'腕'];rot=bone.rotation_quaternion.copy()
    initial=[xyz(o) for o in (body,sleeve,cuff)]
    bone.rotation_quaternion=rot@Quaternion(Vector((0,0,1)),.34);bpy.context.view_layer.update()
    for o,p in zip((body,sleeve,cuff),initial):assert np.linalg.norm(xyz(o)-p,axis=1).max()>.035
    bone.rotation_quaternion=rot;bpy.context.view_layer.update()
    for o,p in zip((body,sleeve,cuff),initial):assert np.abs(xyz(o)-p).max()<.0001
stats=json.loads((root/'section-fit.json').read_text(encoding='utf8'))
assert .90<stats['body_after_mm']['1.27'][0]/stats['body_before_mm']['1.27'][0]<1.01
assert stats['body_after_mm']['1.41'][1]<stats['body_before_mm']['1.41'][1]-20
for k in ('1.25','1.28'):assert all(2<g<8 for g in stats['ease_mm'][k]['new_cloth_to_new_skin'])
print('PASS same linked donor, 136 expression keys, bilateral sole contact, sleeve and wrist follow, waist clearance')
