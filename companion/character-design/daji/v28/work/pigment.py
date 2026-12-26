"""Bake the designed material ramps in Blender for the real time PMX."""
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.use_denoising=False
bpy.ops.mesh.primitive_plane_add()
obj=bpy.context.object
def node(kind):
 return nt.nodes.new('ShaderNode'+kind)
def launch():
 global nt,uv,x,y
 mat=bpy.data.materials.new('Contour');mat.use_nodes=True
 obj.data.materials.clear();obj.data.materials.append(mat);nt=mat.node_tree;nt.nodes.clear()
 uv=node('TexCoord').outputs['UV'];sep=node('SeparateXYZ');nt.links.new(uv,sep.inputs[0]);x,y=sep.outputs[:2]
def feed(v,k):
 if hasattr(v,'node'):nt.links.new(v,k)
 else:k.default_value=v
def calc(kind,a,b=0.):
 n=node('Math');n.operation=kind;feed(a,n.inputs[0]);feed(b,n.inputs[1]);return n.outputs[0]
def add(a,b):return calc('ADD',a,b)
def mul(a,b):return calc('MULTIPLY',a,b)
def ramp(key,stops):
 n=node('ValToRGB');feed(key,n.inputs[0]);r=n.color_ramp;r.interpolation='EASE'
 r.elements.remove(r.elements[1])
 for i,(t,c) in enumerate(stops):
  k=r.elements.new(t) if i else r.elements[0];k.position=t
  k.color=tuple(((b/255+.055)/1.055)**2.4 for b in bytes.fromhex(c))+(1.,)
 return n.outputs[0]
def blend(t,a,b):
 m=node('MixRGB');feed(t,m.inputs[0]);feed(a,m.inputs[1]);feed(b,m.inputs[2]);return m.outputs[0]
def bake(name,w,h,src):
 dest=bpy.data.images.new(name,width=w,height=h,alpha=False)
 target=node('TexImage');target.image=dest;nt.nodes.active=target
 emit=node('Emission');feed(src,emit.inputs[0]);feed(emit.outputs[0],node('OutputMaterial').inputs[0])
 bpy.ops.object.bake(type='EMIT',margin=0,use_clear=True)
 dest.file_format='PNG';dest.filepath_raw=str(root/'runtime/textures'/(name+'.png'));dest.save()
launch()
skin=ramp(x,[(0,'ffede7'),(.16,'ffddd4'),(.31,'f8cdc4'),(.46,'efb6ae'),(.65,'d28e83'),(.82,'ad6054'),(1,'743d39')])
bake('EarSkin',512,32,skin)
launch()
def noise(u,v,scale):
 n=node('CombineXYZ');feed(u,n.inputs[0]);feed(v,n.inputs[1])
 g=node('TexNoise');feed(n.outputs[0],g.inputs[0]);g.inputs['Scale'].default_value=scale;g.inputs['Detail'].default_value=2.8
 return add(g.outputs[0],-.5)
grain=noise(add(x,mul(.021,noise(x,y,4))),mul(y,.047),154)
cloud=noise(x,mul(y,.23),14)
h=add(y,add(mul(.145,cloud),mul(.115,grain)))
center=ramp(h,[(0,'ae90a6'),(.21,'c7aabb'),(.39,'e1cfd9'),(.57,'e8dfe9'),(.67,'c4bfd7'),(.84,'485685'),(1,'111e47')])
dark=ramp(h,[(0,'a08da7'),(.41,'a48ba5'),(.57,'8d809d'),(.745,'383c68'),(.9,'293462'), (1,'0a153e')])
light=ramp(h,[(0,'d3c6d9'),(.37,'e4ddef'),(.55,'d4d2ea'),(.718,'818cba'),(.89,'263661'),(1,'101a44')])
def fade(q,a,b):
 n=node('MapRange');n.clamp=True;n.interpolation_type='SMOOTHERSTEP';feed(q,n.inputs[0])
 for i,v in enumerate([a,b,0.,1.]):n.inputs[1+i].default_value=v
 return n.outputs[0]
dist=add(calc('ABSOLUTE',add(mul(2.,x),-1.)),add(mul(.18,grain),mul(.14,cloud)))
f=blend(fade(dist,.20,.62),center,dark)
f=blend(fade(dist,.64,.88),f,light)
tone=node('MixRGB');tone.blend_type='MULTIPLY';tone.inputs[0].default_value=1
feed(f,tone.inputs[1]);feed(add(1,mul(.7,grain)),tone.inputs[2])
bake('IrisDown',1024,1024,tone.outputs[0])
