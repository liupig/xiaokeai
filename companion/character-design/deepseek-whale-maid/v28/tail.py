from pathlib import Path
import json
import bpy
import numpy as np

here=Path(__file__).resolve().parent
scene=bpy.context.scene
old=bpy.data.objects['21_Whale_tail']
rig=next(m.object for m in old.modifiers if m.type=='ARMATURE')
for name in ['21_Whale_tail','22_Fluke_0','22_Fluke_1']:
    o=bpy.data.objects[name]
    o.hide_render=True
    o.hide_set(True)

def material(name,stem):
    m=bpy.data.materials.new('鲸尾 · '+name);m.use_nodes=True
    nodes=m.node_tree.nodes;link=m.node_tree.links.new
    bs=nodes.get('Principled BSDF')
    for key,img_name in [('Color',name),('Detail',name+'表面')]:
        im=bpy.data.images.load(str(here/(img_name+'.png')))
        if key=='Detail':im.colorspace_settings.name='Non-Color'
        im.pack()
        node=nodes.new('ShaderNodeTexImage');node.name=key;node.image=im
    link(nodes['Color'].outputs['Color'],bs.inputs['Base Color'])
    recipe=dict(roughness=.82,metalness=.20,
                coat=.055,coatRough=.36,specular=.34,env=.24,
                anisotropy=.055,film=.014,
                tint=[4.25]*3,fill=.43*4.25,sheen=.07,sheenTint='#b6bcff',sheenRough=.55,bump=.00008,
                deformedSurfaceNormals=True)
    bs.inputs['Coat Weight'].default_value=recipe['coat']
    bs.inputs['Coat Roughness'].default_value=recipe['coatRough']
    link(nodes['Color'].outputs['Color'],bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value=recipe['fill']
    bs.inputs['Thin Film Thickness'].default_value=155 if stem else 185
    bs.inputs['Thin Film IOR'].default_value=1.28
    for socket in bs.inputs:
        if socket.name in ('Anisotropic IOR Level','Anisotropic Weight','Anisotropic'):
            socket.default_value=recipe['anisotropy']
    sep=nodes.new('ShaderNodeSeparateColor');link(nodes['Detail'].outputs[0],sep.inputs[0])
    for channel,sock in [('Green','Roughness'),('Blue','Metallic')]:
        mult=nodes.new('ShaderNodeMath');mult.operation='MULTIPLY'
        link(sep.outputs[channel],mult.inputs[0]);mult.inputs[1].default_value=recipe[sock.lower() if sock=='Roughness' else 'metalness']
        link(mult.outputs[0],bs.inputs[sock])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00025
    link(sep.outputs['Red'],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    m['woven_detail']=nodes['Detail'].image;m['woven_finish']=json.dumps(recipe)
    return m

data=np.load(here/'尾部裁片.npz')
p,f,w,uv=data['p'],data['f'],data['w'],data['uv'].copy()
mesh=bpy.data.meshes.new('连体尾柄与分叉双鳍')
mesh.from_pydata(p.tolist(),[],f.tolist())
mesh.update()
for i,name in enumerate(('蓝晶鳞','双叶鳍膜')):
    mesh.materials.append(material(name,i==0))
mesh.polygons.foreach_set('material_index',data['mat'])
mesh.polygons.foreach_set('use_smooth',np.ones(len(f),'?'))
layer=mesh.uv_layers.new(name='环向鳞列与放射鳍条')
uv[:,:,1]=1-uv[:,:,1];layer.data.foreach_set('uv',uv.ravel())
o=bpy.data.objects.new('21_鲸尾 · 裙下连体双鳍',mesh);old.users_collection[0].objects.link(o)
o.parent=rig
for i in range(5):
    g=o.vertex_groups.new(name='Tail.'+str(i))
    levels=np.round(w[:,i],5)
    for val in np.unique(levels[levels>0]):
        g.add(np.flatnonzero(levels==val).tolist(),float(val),'REPLACE')
o.modifiers.new('随骨盆发出的五节尾骨','ARMATURE').object=rig
o.shape_key_add(name='Basis')
key=o.shape_key_add(name='鲸尾垂落');key.data.foreach_set('co',data['low'].ravel());key.value=0
o['舞台形态键']=key.name
scene['眉眼版本']='V28 · 裙下蓝晶鲸尾'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(here/'深蓝鲸女仆·蓝晶鲸尾.blend'),compress=True)
