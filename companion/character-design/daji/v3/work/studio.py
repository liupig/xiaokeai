import bpy,sys,pickle,math,os
from mathutils import Vector,Quaternion
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1];work=root/'work';review=root/'review'
args=sys.argv[sys.argv.index('--')+1:]
gray=args[0]=='gray'
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=5;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.transparent_max_bounces=12
try:
 cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
 for dev in cp.devices:dev.use=dev.type=='OPTIX';print(dev.name,dev.use)
 if any(d.use for d in cp.devices):sc.cycles.device='GPU'
except Exception as e:print(e)
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.render.film_transparent=True
sc.world=bpy.data.worlds.new('Skylight');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.68,.76,1,1);bg.inputs[1].default_value= .385
def xyz(p):return Vector((p[0],p[2],p[1]))*.08
def obj(n,d,coll=None):
 o=bpy.data.objects.new(n,d);(coll or sc.collection).objects.link(o);return o
def aim(o,t):o.rotation_euler=(xyz(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,loc,watts,size,col,t=(0,14,0)):
 d=bpy.data.lights.new(n,'AREA');d.energy=watts;d.shape='DISK';d.size=size;d.color=col;o=obj(n,d);o.location=xyz(loc);aim(o,t);return o
key=light('Pearl',(-12,29,-19),34,1.6,(1,.875,.80))
rim=light('Sun',(11,26,11),57,1.25,(1,.82,.69))
fill=light('Bounce',(6,10,-16),10,1.6,(.77,.82,1))
cam=obj('Daji | Orthographic',bpy.data.cameras.new('Model sheet'));sc.camera=cam;cam.data.type='ORTHO'
def camera(az=0,H=24.58,t=(0,11.21,0),w=550,h=1024,el=0):
 a=math.radians(az);cam.location=xyz(t)+Vector((math.sin(a)*6,-math.cos(a)*6,el));aim(cam,t);cam.data.ortho_scale=H*.08*max(w/h,1);sc.render.resolution_x=w;sc.render.resolution_y=h
def render(n):
 sc.render.filepath=str(review/(n+'.png'));bpy.ops.render.render(write_still=True)
parts,bones=pickle.load(open(work/('refined.dat' if gray else 'look.dat'),'rb'))
rig=obj('妲己 | Daji',bpy.data.armatures.new('V37 • fitted'));bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
bb=[]
for i,(name,parent,pos) in enumerate(bones):
 b=rig.data.edit_bones.new(name);b.head=xyz(pos);b.tail=b.head+Vector((0,0,.025));bb.append(b)
for i,(name,parent,pos) in enumerate(bones):
 if parent>=0:bb[i].parent=bb[parent]
 child=next((j for j,(nm,pa,p) in enumerate(bones) if pa==i and (xyz(p)-bb[i].head).length>.001),None)
 if child!=None:bb[i].tail=bb[child].head
bpy.ops.object.mode_set(mode='OBJECT');rig.show_in_front=False;rig.data.display_type='STICK';rig.hide_set(True)
mats={};cols={};objects={}
def material(k):
 if k in mats:return mats[k]
 mat=bpy.data.materials.new(k);mats[k]=mat;mat.use_nodes=True;nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');inp=bs.inputs
 c={'Brow':.12,'Lash':.036,'Line':.21,'White':.68,'Iris':.105,'Iris2':.14,'Glint':.94,'Mouth':.11,'Lip':.09}.get(k,.485)
 inp['Base Color'].default_value=(c,c,c,1);inp['Roughness'].default_value=.63
 if gray and k=='Glint':inp['Base Color'].default_value=(.12,.12,.12,1)
 if not gray:shade(k,mat,nt,bs,inp)
 mat.diffuse_color=inp['Base Color'].default_value
 return mat
if not gray:exec((work/'shade.py').read_text('utf8'))
for name,k,p,f,W,uv,N,K in parts:
 group=name.split('·')[0] if '·' in name else '01 Body'
 if group not in cols:cols[group]=bpy.data.collections.new(group);sc.collection.children.link(cols[group])
 mesh=bpy.data.meshes.new(name);o=obj(name,mesh,cols[group]);objects[name]=o
 coords=p[:,[0,2,1]]*.08
 mesh.from_pydata(coords.tolist(),[],f[:,::-1].tolist());mesh.update();mesh.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
 mesh.materials.append(material(k))
 tex=mesh.uv_layers.new();us=uv[f[:,::-1]].copy();us[:,:,1]=1-us[:,:,1];tex.data.foreach_set('uv',np.ascontiguousarray(us,'f').ravel())
 mesh.normals_split_custom_set_from_vertices(N[:,[0,2,1]].tolist())
 if K:
  o.shape_key_add(name='Basis')
  for nm,(ids,D) in K.items():
   q=o.shape_key_add(name=nm);v=coords.copy();v[ids]+=D[:,[0,2,1]]*.08;q.data.foreach_set('co',np.ascontiguousarray(v,'f').ravel())
 groups={}
 for j,row in enumerate(W):
  for i,w in row:
   if i not in groups:groups[i]=o.vertex_groups.new(name=bones[i][0])
   groups[i].add([j],float(w),'REPLACE')
 mod=o.modifiers.new('Daji','ARMATURE');mod.object=rig;o.parent=rig
def pose(i,axis,angle):
 b=rig.pose.bones[bones[i][0]];q=b.bone.matrix_local.to_quaternion();b.rotation_quaternion=q.inverted()@Quaternion(axis,angle)@q
def morph(n,v):
 for o in objects.values():
  if o.data.shape_keys and n in o.data.shape_keys.key_blocks:o.data.shape_keys.key_blocks[n].value=v
def save(n):
 bpy.context.preferences.filepaths.save_version=0
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   a=area.spaces.active;a.overlay.show_overlays=False;a.region_3d.view_location=Vector((0,0,.92));a.region_3d.view_rotation=Quaternion((1,0,0),math.pi/2);a.region_3d.view_distance=3.25;a.region_3d.view_perspective='ORTHO';a.shading.color_type='MATERIAL'
 bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(root/(n+'.blend')),compress=True)
if gray:
 camera();save('01-Daji-clay')
 for a,n in [(0,'front'),(90,'side'),(180,'back')]:camera(a);render('clay-'+n)
 for a,n in [(0,'face'),(90,'profile')]:camera(a,3.51,(0,20.848,-.294 if a else 0),656,736);render('clay-'+n)
 pose(83,(1,0,0),-1.12);pose(211,(1,0,0),-.37);pose(212,(1,0,0),.82);morph('まばたき',1);morph('あ',.82);camera(32);bpy.context.view_layer.update()
 for o in objects.values():
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=np.array([v.co for v in ev.data.vertices])/.08;f=np.array([v.vertices for v in ev.data.polygons]);d=np.linalg.norm(p[f[:,0]]-p[f[:,1]],axis=1)
  if d.max()>.7:print('CHECK',o.name,d.max(),p[f[d.argmax()]])
 render('clay-bend');camera(20,3.51,(0,20.848,-.111),656,736);render('clay-blink')
 camera(90,3.61,(0,20.814,-.25),608,692);render('clay-speech')
 camera(52,3.61,(0,20.814,-.217),608,692);render('clay-turn')
else:exec((work/'shots.py').read_text('utf8'))
