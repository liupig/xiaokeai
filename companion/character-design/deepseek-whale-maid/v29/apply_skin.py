"""Apply the four anatomical atlases and nail colour to the V28 Blender source."""
from pathlib import Path
import bpy

here=Path(__file__).resolve().parent
scene=bpy.context.scene
body=bpy.data.objects['小可爱 · 原始身体及表情']
for index,slot in enumerate(body.data.materials):
    if slot.name not in ('Face_','Up_Skin','QingyiTorso','Down_Skin','Up_Nail'):
        continue
    mat=scene['原脸微调0'] if slot.name=='Face_' else body.material_slots[index].material
    if mat.library:
        mat=mat.copy()
        body.material_slots[index].link='OBJECT'
        body.material_slots[index].material=mat
        if slot.name=='Face_':
            scene['原脸微调0']=mat
    im=bpy.data.images.load(str(here/(slot.name+'.png')))
    im.pack()
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    tex=nodes.get('mmd_base_tex')
    if tex and tex.image:
        previous=tex.image
        for node in nodes:
            if node.type=='TEX_IMAGE' and node.image==previous:
                node.image=im
    else:
        tex=nodes.new('ShaderNodeTexImage')
        tex.name='mmd_base_tex'
        tex.image=im
        bs=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not bs:
            bs=nodes.new('ShaderNodeBsdfPrincipled')
        links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        links.new(bs.outputs['BSDF'],output.inputs['Surface'])
        if slot.name=='Down_Skin':
            bs.inputs['Roughness'].default_value=.67
            bs.inputs['Sheen Weight'].default_value=.10
scene['眉眼版本']='V29 · 桃粉肤色与雾紫薄袜'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·桃粉肤色.blend'),compress=True)
