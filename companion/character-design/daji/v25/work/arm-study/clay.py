"""Render mesh data read from the PMX files through the actual stage loader."""
import sys,json,bpy,math,numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).resolve().parent
work=here.parent;root=work.parent;rev=root/'review'/'arm-study'
def tr(p):return np.asarray(p)[...,[0,2,1]]*np.array([1,-1,1])
def scene():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True;sc.cycles.max_bounces=3
 cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
 for dev in cp.devices:dev.use=dev.type=='OPTIX'
 if any(x.use for x in cp.devices):sc.cycles.device='GPU'
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.world=bpy.data.worlds.new('Sky');sc.world.use_nodes=True;nt=sc.world.node_tree
 bg=nt.nodes.get('Background');bg.inputs[0].default_value=(.73,.80,1.,1);bg.inputs[1].default_value=.255
 mix=nt.nodes.new('ShaderNodeMixShader');back=nt.nodes.new('ShaderNodeBackground');rays=nt.nodes.new('ShaderNodeLightPath')
 back.inputs[0].default_value=(.048,.078,.142,1);back.inputs[1].default_value=.78
 nt.links.new(rays.outputs[0],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(back.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],next(n for n in nt.nodes if n.type=='OUTPUT_WORLD').inputs[0])
 def light(name,loc,watts,size,color):
  d=bpy.data.lights.new(name,'AREA');d.energy=watts;d.shape='DISK';d.size=size;d.color=color
  o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=Vector(loc);o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
 light('Key',(-5,-4,6),680,5.4,(1.,.875,.78))
 light('Rim',(3,3,2),550,3.8,(.64,.775,1.))
 light('Fill',(5,-5,1),195,4.6,(.80,.84,1.))
 cam=bpy.data.objects.new('Parallel',bpy.data.cameras.new('Parallel'));sc.collection.objects.link(cam);sc.camera=cam;cam.data.type='ORTHO'
 sc.render.resolution_percentage=100
 return sc,cam
def add(tag,part,center,col):
 a=np.fromfile(here/(tag+'-'+part+'.bin'),np.float32).reshape(-1,20)
 f=np.fromfile(here/(tag+'-'+('' if part=='arm' else part+'-')+'f.bin'),np.uint32).reshape(-1,3)
 v=tr(a[:,6:9]-center);n=tr(a[:,9:12])
 mesh=bpy.data.meshes.new(part);o=bpy.data.objects.new(part,mesh);sc.collection.objects.link(o)
 mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update()
 mesh.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
 mesh.normals_split_custom_set_from_vertices(n.tolist())
 mat=bpy.data.materials.new(part);mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Roughness'].default_value=.55;mesh.materials.append(mat)
 return o
def take(file,yaw=0,pitch=0,h=7.54,w=384,hpx=768,mid=(0,0,0)):
 a=math.radians(yaw);b=math.radians(pitch);cam.location=Vector(mid)+Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)))*22
 cam.rotation_euler=(Vector(mid)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=h*max(1,w/hpx);sc.render.resolution_x=w;sc.render.resolution_y=hpx
 sc.render.filepath=str(rev/(file+'.png'));bpy.ops.render.render(write_still=True)
for tag in ['native','v22','v23','v24','v25']:
 sc,cam=scene()
 pos=np.array(json.loads((here/(tag+'.json')).read_text('utf8'))['frames'][28]['positions'])
 shoulder=pos[3];center=shoulder+[-.16,2.58,1.92]
 add(tag,'arm',center,(.56,.53,.53))
 take(tag+'-arm')
 if tag=='native':
  for j in [69,78,79,80,81]:add(tag,'sleeve'+str(j),center,(.065,.13,.26) if j==69 else (.54,.62,.77))
  take(tag+'-sleeve')
 else:
  take(tag+'-root',34,-4,2.85,500,510,(0,1.54,-2.06))
  take(tag+'-axis',15,-40,8.94,393,800,(.03,.0,.38))
