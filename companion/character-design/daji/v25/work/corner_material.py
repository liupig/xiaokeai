"""Bake a local cheek pigment transition on the face UV using the original Blender material."""
import bpy,numpy as np,pickle
from pathlib import Path
root=Path(__file__).resolve().parents[1]
work=root/'work'
A,_=pickle.load(open(work/'temp/v25.dat','rb'))
name,_,p,f,w,uv,n,k=next(r for r in A if r[0]=='Face_')
def sm(a,b,x):
 t=np.clip((x-a)/(b-a),0,1)
 return t*t*(3-2*t)
u=p[:,0]*390-2.45;a=abs(u);y=252+(20.46-p[:,1])*390+.016*u;z=717+p[:,2]*390
# Clear the old lateral pigment above the corner only. Keep the point, lip border and glints.
top=485.2+5.45*np.exp(-(a/11.5)**2)+30.2*sm(16,102,a)-2.75*np.exp(-((a-96)/11)**2)
mask=sm(38,81,a)*sm(142,108,a)*sm(444,484,y)*sm(0,12,top-y)*sm(359,312,z)
tri=f[(mask[f]>0).any(1)]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.use_denoising=False
mesh=bpy.data.meshes.new('Commissure material');mesh.from_pydata(p.tolist(),[],tri.tolist());mesh.update()
o=bpy.data.objects.new('Upper lip',mesh);sc.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
tex=mesh.uv_layers.new();coords=uv[tri].copy();coords[:,:,1]=1-coords[:,:,1];tex.data.foreach_set('uv',np.ascontiguousarray(coords,'f').ravel())
m=bpy.data.materials.new('Face • cheek transition');mesh.materials.append(m);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
att=mesh.attributes.new('Blend','FLOAT','POINT');att.data.foreach_set('value',np.ascontiguousarray(.83*mask,'f'))
def node(name):return nt.nodes.new('ShaderNode'+name)
attr=node('Attribute');attr.attribute_name='Blend'
tex=node('TexImage');tex.image=bpy.data.images.load(str(root.parent/'v24/runtime/textures/Face.png'))
target=tex.image.copy();target.filepath_raw=str(root/'runtime/textures/Face.png')
mix=node('MixRGB');nt.links.new(attr.outputs['Fac'],mix.inputs[0]);nt.links.new(tex.outputs[0],mix.inputs[1])
mix.inputs[2].default_value=(*[((i/255.+.055)/1.055)**2.4 for i in (255,207,203)],1.)
emit=node('Emission');nt.links.new(mix.outputs[0],emit.inputs['Color']);nt.links.new(emit.outputs[0],node('OutputMaterial').inputs[0])
active=node('TexImage');active.image=target;nt.nodes.active=active
bpy.ops.object.bake(type='EMIT',margin=0,use_clear=False)
target.file_format='PNG';target.save()
print('Baked',len(tri),'triangles',target.size[:])
