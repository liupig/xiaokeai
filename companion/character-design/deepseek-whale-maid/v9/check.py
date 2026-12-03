from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Quaternion,Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from portrait import hairstyle,donor,show,rig,scene
from foundation import body
groom=bpy.data.collections['靛蓝 · 单根发丝']
old=bpy.data.collections['靛蓝分缝长发']
fibers=[ob for ob in groom.objects if ob.type=='CURVES']
assert sum(len(o.data.curves) for o in fibers)==scene['发丝总数']==33250
assert all(o.parent==rig and o.parent_bone=='頭' for o in fibers)
assert all(len(o.data.points)==58*len(o.data.curves) for o in fibers)
for ob in fibers:
    values=np.empty(len(ob.data.points),'f')
    ob.data.attributes['radius'].data.foreach_get('value',values)
    values=values.reshape(-1,58)
    assert np.all((values[:,26]>values[:,0]) & (values[:,0]>values[:,-1]))
    assert np.isfinite(values).all() and values.min()>0
for mode in ('base','dressed'):
    for previous in (False,True):
        hairstyle(previous)
        show(mode)
        assert all(o.hide_render==previous for o in groom.objects)
        assert all(o.hide_render!=previous for o in old.objects)
    donor.choose_face(False)
    assert all(body.material_slots[i].material==scene['原脸微调'+str(i)] for i in range(13))
hairstyle(False)
show('dressed')
rear=groom.objects['长发 · 分层波浪']
def positions():
    ob=rear.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points=np.empty(len(ob.data.points)*3,'f')
    ob.data.position_data.foreach_get('vector',points)
    return points.reshape(-1,58,3)
scene.frame_set(1)
rest=positions()
scene.frame_set(25)
flow=positions()
scene.frame_set(73)
loop=positions()
assert np.array_equal(rest[:,0],flow[:,0])
displacement=np.linalg.norm(rest[:,-1]-flow[:,-1],axis=-1)
assert .015 < np.median(displacement) < .08, displacement.max()
assert np.max(abs(loop-rest))<.000002
scene.frame_set(1)
head=rig.pose.bones['頭']
first=rear.matrix_world@Vector(rest[600,32])
head.rotation_quaternion=head.rotation_quaternion@Quaternion(Vector((0,1,0)),.24)
bpy.context.view_layer.update()
assert ((rear.matrix_world@Vector(rest[600,32]))-first).length>.01
print('PASS 33250 editable tapered strands, wardrobe and old hairstyle switch, original face materials, head attachment, zero root drift, seamless 72-frame breeze, median tip travel',round(float(np.median(displacement)),4))
