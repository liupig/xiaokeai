"""Run on the V29 Blender source. Give this edition its own editable loop normals."""
from pathlib import Path
import sys
import bpy
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from jaw import jaw_weight,relief_normal

scene=bpy.context.scene
body=bpy.data.objects['小可爱 · 原始身体及表情']
mesh=body.data.copy()
body.data=mesh
count=len(mesh.loops)
loops=np.empty(count,'i')
mesh.loops.foreach_get('vertex_index',loops)
co=np.empty((len(mesh.vertices),3),'f')
mesh.vertices.foreach_get('co',co.ravel())
normal=np.empty((count,3),'f')
mesh.corner_normals.foreach_get('vector',normal.ravel())
face_slot=next(i for i,m in enumerate(mesh.materials) if m.name=='Face_')
faceloops=np.concatenate([np.arange(p.loop_start,p.loop_start+p.loop_total) for p in mesh.polygons
                          if p.material_index==face_slot])
coords=co[loops[faceloops]][:,[0,2,1]]/.08
use=jaw_weight(coords,True)>1e-5
affected=faceloops[use]
normal[affected]=relief_normal(coords[use],normal[affected][:,[0,2,1]])[:,[0,2,1]]
mesh.normals_split_custom_set(normal)
for index,slot in enumerate(mesh.materials):
    if slot.name not in ('Face_','Up_Skin'):continue
    mat=scene['原脸微调0'] if slot.name=='Face_' else body.material_slots[index].material
    nodes=mat.node_tree.nodes
    old=nodes['mmd_base_tex'].image
    image=bpy.data.images.load(str(here/(slot.name+'.png')))
    image.pack()
    for n in nodes:
        if n.type=='TEX_IMAGE' and n.image==old:n.image=image
bpy.context.preferences.filepaths.save_version=0
scene['眉眼版本']='V30 · 柔化下颌缘'
print('Adjusted jaw corners',len(affected),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·柔光下颌.blend'),compress=True)
