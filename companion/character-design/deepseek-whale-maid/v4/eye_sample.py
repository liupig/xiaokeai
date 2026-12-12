import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from mathutils.geometry import barycentric_transform
m=bpy.data.objects['小可爱 · 原始身体及表情'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data
m.calc_loop_triangles()
ts=[t for t in m.loop_triangles if t.material_index in range(13)]
tree=BVHTree.FromPolygons([v.co for v in m.vertices],[t.vertices[:] for t in ts],all_triangles=True)
at=m.attributes['makeup_rest'].data
for py in [476,483,491]:
    for px in [370,380,390,400,410,420,430]:
        x=(px-330)*.0005;z=1.674+(430-py)*.0005
        pos,_,i,_=tree.ray_cast((x,-1,z),(0,1,0))
        if pos is None:continue
        tri=ts[i];ids=tri.vertices[:]
        uv=barycentric_transform(pos,*[m.vertices[j].co for j in ids],*[at[j].vector for j in ids])
        print(px,py,tri.material_index,[round(n,5) for n in uv])
