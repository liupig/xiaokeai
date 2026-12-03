from pathlib import Path
import sys
import bpy,numpy as np
from mathutils import Quaternion,Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from portrait import pattern,prior
from foundation import show,body,rig,scene,coordinates
new=bpy.data.collections['深蓝 · 上衣裁片']
old=[o for o in bpy.data.collections['靛蓝女仆 · 衣装裁片'].objects if o.get('上版上衣')]
assert len(new.objects)==scene['上衣裁片数']
assert sum(len(o.data.curves) for o in bpy.data.collections['靛蓝 · 单根发丝'].objects if o.type=='CURVES')==33250
assert len(body.data.shape_keys.key_blocks)==136
for previous in (True,False):
    pattern(previous)
    for wardrobe in ('base','dressed'):
        show(wardrobe)
        assert all(o.hide_render==(wardrobe=='base' or previous) for o in new.objects)
        assert all(o.hide_render==(wardrobe=='base' or not previous) for o in old)
prior.donor.choose_face(False)
assert all(body.material_slots[i].material==scene['原脸微调'+str(i)] for i in range(13))
dg=bpy.context.evaluated_depsgraph_get()
for o in new.objects:
    assert o.modifiers[0].object.name=='衣装跟随骨架'
    assert all(abs(sum(g.weight for g in v.groups)-1)<.0015 for v in o.data.vertices)
    assert np.isfinite(coordinates(o.evaluated_get(dg).data)).all()
skin=body.evaluated_get(dg).data
tree=BVHTree.FromPolygons(coordinates(skin).tolist(),[p.vertices[:] for p in skin.polygons if p.material_index in (30,38,70)])
bib=new.objects['白胸襟 · 纵向细褶']
cloth=BVHTree.FromObject(bib,dg)
samples=[]
for z in np.linspace(1.347,1.503,30):
    for x in np.linspace(-.098,.098,53):
        c=cloth.ray_cast((x,-.28,z),(0,1,0))[0]
        b=tree.ray_cast((x,-.28,z),(0,1,0))[0]
        if c is not None and b is not None:samples.append(b.y-c.y)
assert len(samples)>980 and min(samples)>-.0004,(len(samples),min(samples))
# Every cuff and both puff tops must follow their original donor arm.
for label,lr in [('R','左'),('L','右')]:
    sleeve=new.objects['分段灯笼袖 '+label]
    p=rig.pose.bones[lr+'ひじ']
    rot=p.rotation_quaternion.copy()
    before=coordinates(sleeve.evaluated_get(dg).data).copy()
    p.rotation_quaternion=rot@Quaternion(Vector((0,1,0)),.21)
    bpy.context.view_layer.update()
    after=coordinates(sleeve.evaluated_get(dg).data)
    delta=np.linalg.norm(after-before,axis=1)
    # Compare a forearm-weighted cuff vertex to the displacement prescribed by
    # its actual bone, while the shoulder end stays on the upper-arm bone.
    fore=sleeve.modifiers[0].object.pose.bones['Forearm.'+label]
    rest=sleeve.data.vertices[0].co
    expected=fore.matrix@fore.bone.matrix_local.inverted()@rest
    assert np.linalg.norm(after[0]-expected)<.00005
    assert np.linalg.norm(after[0]-before[0])>.001 and delta.min()<.0003
    p.rotation_quaternion=rot
    bpy.context.view_layer.update()
print('PASS',len(new.objects),'bound clothing pieces;',len(samples),'front clearance rays; minimum',round(min(samples)*1000,2),'mm; both wardrobes and sleeve rigs; original face and strands')
