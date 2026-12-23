"""Cycles material bake on the V16 face mesh and its independent chin UV patch."""
import bpy, numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'runtime/textures'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.use_denoising=False
sc.render.bake.margin_type='EXTEND'
def init(o):
 global nt
 m=bpy.data.materials.new(o.name+' · diffuse master');o.data.materials.append(m)
 m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
def node(kind,*values):
 s=nt.nodes.new('ShaderNode'+kind)
 for i,v in enumerate(values):
  if isinstance(v,bpy.types.NodeSocket):nt.links.new(v,s.inputs[i])
  else:s.inputs[i].default_value=v
 return s
def combine(f,a,b,method='MIX'):
 t=node('MixRGB',f,a,b);t.blend_type=method;return t.outputs[0]
def math(op,x,y=0):
 t=node('Math',x,y);t.operation=op;return t.outputs[0]
def bake(file,socket,size,base,linear=False):
 emit=node('Emission',socket);output=node('OutputMaterial',emit.outputs[0])
 im=bpy.data.images.new(file,*size,alpha=False,float_buffer=True)
 if linear:im.colorspace_settings.name='Non-Color'
 im.generated_color=(*base,1.)
 tex=node('TexImage');tex.image=im;nt.nodes.active=tex
 bpy.ops.object.bake(type='EMIT',margin=16,use_clear=False)
 im.filepath_raw=str(out/(file+'.png'));im.file_format='PNG';im.save()
 nt.nodes.remove(output);nt.nodes.remove(emit);nt.nodes.remove(tex)
a=np.load(root/'work/temp/surface.npz')
mesh=bpy.data.meshes.new('Skin study');o=bpy.data.objects.new('Daji',mesh)
bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
F=a['faces'];mesh.from_pydata(a['verts'].tolist(),[],F.tolist());mesh.update()
for name in ['source','uv']:
 uv=mesh.uv_layers.new(name=name)
 coords=a[name][F].copy();coords[:,:,1]=1-coords[:,:,1]
 uv.data.foreach_set('uv',np.ascontiguousarray(coords,'f').ravel())
mesh.uv_layers.active_index=1;mesh.uv_layers[1].active_render=True
init(o)
def field(name):
 attr=mesh.attributes.new(name,'FLOAT_VECTOR','POINT')
 attr.data.foreach_set('vector',np.ascontiguousarray(a[name],'f').ravel())
 x=node('Attribute');x.attribute_name=name;return x.outputs['Vector']
ref=node('UVMap');ref.uv_map='source'
orig=node('TexImage',ref.outputs[0]);orig.image=bpy.data.images.load(str(root.parent/'v15/runtime/textures/Face.png'))
