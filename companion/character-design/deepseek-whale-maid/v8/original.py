from pathlib import Path
import bpy,numpy as np,sys,zipfile,hashlib
from mathutils import Matrix
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'v6'))
from foundation import body,rig,scene,show
study=bpy.data.objects['试衣底模 · 小可爱']
def restore():
    # Use the source object's overrides if present, not just its mesh slots.
    lib=body.data.library
    with bpy.data.libraries.load(bpy.path.abspath(lib.filepath),link=True) as (names,dst):
        dst.objects=[n for n in names.objects if n.endswith(('strapless-edit_arm','strapless-edit_mesh'))]
    src=next(o for o in dst.objects if o.type=='MESH')
    arm=next(o for o in dst.objects if o.type=='ARMATURE')
    assert src.data==body.data and arm.data==rig.data
    for o in (body,study):
        mod=o.modifiers.get('静态笑容 · 原表情')
        if mod:o.modifiers.remove(mod)
        for i in range(13):
            s=o.material_slots[i];s.link='OBJECT';s.material=src.material_slots[i].material
    for name in ('頭','首','左目','右目'):
        b=rig.pose.bones.get(name)
        if b:b.matrix_basis=arm.pose.bones[name].matrix_basis.copy()
    # The release archive and linked Blender source must agree about the art.
    archive=root.parents[1]/'qingyi'/'小可爱.zip'
    with zipfile.ZipFile(archive) as z:
        for i in (0,3,4,10,12):
            m=src.material_slots[i].material;im=m.node_tree.nodes['mmd_base_tex'].image
            art=next(n for n in z.namelist() if Path(n).name.casefold()==Path(bpy.path.abspath(im.filepath)).name.casefold())
            assert hashlib.sha256(z.read(art)).digest()==hashlib.sha256(im.packed_file.data).digest(),art
    bpy.context.view_layer.update()
    return src
