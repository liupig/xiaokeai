"""Bake a soft contact tint for the throat only. The lower UV domain stays white.
Real lights, pearl reflections and cast shadows are evaluated separately."""
import bpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES'
sc.cycles.samples=1;sc.cycles.use_denoising=False
bpy.ops.mesh.primitive_plane_add(size=2)
o=bpy.context.active_object;m=bpy.data.materials.new('Submental bounce')
o.data.materials.append(m);m.use_nodes=True
nt=m.node_tree;nt.nodes.clear()
def node(k,*v):
 n=nt.nodes.new('ShaderNode'+k)
 for i,u in enumerate(v):
  if isinstance(u,bpy.types.NodeSocket):nt.links.new(u,n.inputs[i])
  else:n.inputs[i].default_value=u
 return n
def calc(op,a,b=1):
 n=node('Math',a,b);n.operation=op;return n.outputs[0]
def mul(a,b):return calc('MULTIPLY',a,b)
def sub(a,b):return calc('SUBTRACT',a,b)
def add(a,b):return calc('ADD',a,b)
def sq(a):return mul(a,a)
def g(x,s):return calc('EXPONENT',mul(-1,sq(mul(1/s,x))))
u,t,_=node('SeparateXYZ',node('TexCoord').outputs['UV']).outputs[:3]
v=sub(1,t)
# V11 cylindrical body UV, the centre of the neck is at u=.50.
a=calc('ABSOLUTE',sub(u,.5))
mid=sub(.075,mul(.039,sub(1,g(a,.148))))
broad=mul(g(a,.249),g(sub(v,mid),.031))
floor=mul(g(a,.147),g(sub(v,mid),.0165))
mask=mul(calc('MINIMUM',1,calc('MAXIMUM',0,mul(95,sub(.127,v)))),add(mul(.52,broad),mul(.28,floor)))
shade=node('MixRGB',mask,(1,1,1,1),(.685,.528,.548,1)).outputs[0]
node('OutputMaterial',node('Emission',shade).outputs[0])
target=bpy.data.images.new('Neck · contact',512,1024,alpha=False)
bake=node('TexImage');bake.image=target;nt.nodes.active=bake;bake.select=True
bpy.ops.object.bake(type='EMIT',margin=1,use_clear=True)
target.file_format='PNG';target.filepath_raw=str(root/'runtime/textures/Skin.png');target.save()
