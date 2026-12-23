"""Read-only ear study of the two local forms, without exporting their assets."""
from pathlib import Path
import bpy,sys,math,json
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from common import *
files=sorted((root.parents[2]/'assets/models').glob('鸣潮_心*/**/*.pmx'))
data=[]
for j,src in enumerate(files):
 m=pmx.load(str(src))
 geo={};ofs=0;f=np.array(m.faces)
 for mat in m.materials:
  g=f[ofs:ofs+mat.vertex_count//3];ofs+=len(g)
  if mat.name not in ['Cloth_Ear','Fur_Ear','Fur_Ear_Trans']:continue
  ids=np.unique(g);p=np.array([m.vertices[i].co for i in ids])
  geo[mat.name]=dict(vertices=len(ids),faces=len(g),heightRange=p[:,1].min().item(),highest=p[:,1].max().item(),map=Path(m.textures[mat.texture].path).name)
  if j:continue
  me=bpy.data.meshes.new(mat.name);ob=bpy.data.objects.new(mat.name,me);bpy.context.scene.collection.objects.link(ob)
  co=p[:,[0,2,1]]*.08
  me.from_pydata(co.tolist(),[],np.searchsorted(ids,g).tolist());me.update();me.polygons.foreach_set('use_smooth',np.ones(len(g),bool))
  n=np.array([m.vertices[i].normal for i in ids]);me.normals_split_custom_set_from_vertices(n[:,[0,2,1]].tolist())
  uv=np.array([m.vertices[i].uv for i in ids]);uv[:,1]=1-uv[:,1]
  me.uv_layers.new().data.foreach_set('uv',np.ascontiguousarray(uv[np.searchsorted(ids,g)],'f').ravel())
  M=bpy.data.materials.new(mat.name);me.materials.append(M);M.use_nodes=True;nt=M.node_tree;bs=nt.nodes.get('Principled BSDF')
  im=nt.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(m.textures[mat.texture].path);nt.links.new(im.outputs['Color'],bs.inputs['Base Color']);nt.links.new(im.outputs['Color'],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.36
  if mat.name.endswith('Trans'):nt.links.new(im.outputs['Alpha'],bs.inputs['Alpha'])
  bs.inputs['Roughness'].default_value=.58
 earids={i for i,b in enumerate(m.bones) if 'Ear_' in b.name or 'EarFur_' in b.name}
 data.append(dict(source=src.name,parts=geo,bones=[m.bones[i].name for i in sorted(earids)],bodies={r.name:r.mode for r in m.rigids if r.bone in earids}))
(rev/'reference.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
sc=bpy.context.scene
for ob in list(sc.objects):
 if ob.name not in ('Cloth_Ear','Fur_Ear','Fur_Ear_Trans'):bpy.data.objects.remove(ob,do_unlink=True)
cam=bpy.data.objects.new('Study',bpy.data.cameras.new('Read-only'));sc.collection.objects.link(cam);sc.camera=cam
sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=True;sc.render.resolution_percentage=100;sc.world.use_nodes=True;sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.24,.26,.34,1)
sc.view_settings.view_transform='AgX'
for i,loc in enumerate([(-3,-4,5),(2,2,4)]):
 light=bpy.data.lights.new(str(i),'AREA');light.energy=475;light.size=3
 ob=bpy.data.objects.new(str(i),light);sc.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector((0,0,1.75))-ob.location).to_track_quat('-Z','Y').to_euler()
for x,yaw,w in [(0,0,646),(1.02,67,400),(1.02,166,400)]:
 target=Vector((x,.47,21.98))*.08;a=math.radians(yaw);cam.location=target+Vector((math.sin(a),-math.cos(a),0))*4
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=.08*3.55
 sc.render.resolution_x=w;sc.render.resolution_y=646;sc.render.filepath=str(work/'temp'/('study%d.png'%yaw));bpy.ops.render.render(write_still=True)
