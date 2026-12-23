"""Bake the arm skin shader into the PMX body atlas in a native Blender scene."""
import bpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.use_denoising=False
mesh=bpy.data.meshes.new('Forearm pigment');mesh.from_pydata([(0,0,0),(1,0,0),(1,.205,0),(0,.205,0)],[],[(0,1,2,3)]);mesh.update()
o=bpy.data.objects.new('Arm palette',mesh);sc.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
tex=mesh.uv_layers.new();tex.data.foreach_set('uv',[0.,0.,1.,0.,1.,.205,0.,.205])
m=bpy.data.materials.new('Porcelain / natural elbow');mesh.materials.append(m);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
def node(name):return nt.nodes.new('ShaderNode'+name)
def color(rgb):return tuple(((k/255+.055)/1.055)**2.4 for k in rgb)+(1.,)
def scale(src,low,hi,a,b):
 q=node('MapRange');q.clamp=True;nt.links.new(src,q.inputs[0])
 for i,v in enumerate([low,hi,a,b]):q.inputs[i+1].default_value=v
 return q.outputs[0]
coord=node('TexCoord');sep=node('SeparateXYZ');nt.links.new(coord.outputs['UV'],sep.inputs[0])
tint=node('MixRGB');tint.inputs[1].default_value=color((246,158,155));tint.inputs[2].default_value=color((207,156,153))
nt.links.new(scale(sep.outputs[0],.05,.95,0,1),tint.inputs[0])
skin=node('MixRGB');skin.inputs[1].default_value=color((247,205,195));nt.links.new(tint.outputs[0],skin.inputs[2])
nt.links.new(scale(sep.outputs[1],.175,.023,0,.54),skin.inputs[0])
target=bpy.data.images.load(str(root.parent/'v25/runtime/textures/Skin.png')).copy();target.filepath_raw=str(root/'runtime/textures/Skin.png')
emit=node('Emission');nt.links.new(skin.outputs[0],emit.inputs['Color']);nt.links.new(emit.outputs[0],node('OutputMaterial').inputs[0])
active=node('TexImage');active.image=target;nt.nodes.active=active
bpy.ops.object.bake(type='EMIT',margin=0,use_clear=False)
target.file_format='PNG';target.save()
print('Baked arm pigment',target.size[:])
