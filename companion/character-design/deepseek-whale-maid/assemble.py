"""Blender 4.5 assembly. Run after reconstruct.py with the same cache directory."""
from pathlib import Path
import sys, math
import bpy, bmesh
import numpy as np
from mathutils import Vector

cache, out = map(Path,sys.argv[sys.argv.index('--')+1:])
out=out.resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.view_settings.view_transform='Standard'
scene.world=bpy.data.worlds.new('Cool daylight')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.32,.36,.46,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
character=bpy.data.collections.new('DeepSeek · Whale Maid')
scene.collection.children.link(character)

def world(x,y,z):
    return (x*.0018,(y-978)*.0018,(978-z)*.0018)

arm=bpy.data.armatures.new('Whale Maid skeleton')
rig=bpy.data.objects.new('Whale Maid · rig',arm)
character.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,start,end,parent=None):
    b=arm.edit_bones.new(name)
    b.head=world(*start);b.tail=world(*end)
    if parent:b.parent=arm.edit_bones[parent]
bone('Pelvis',(0,978,465),(0,975,340))
bone('Spine',(0,975,340),(0,971,260),'Pelvis')
bone('Chest',(0,971,260),(0,970,183),'Spine')
bone('Neck',(0,970,183),(0,968,156),'Chest')
bone('Head',(0,968,156),(0,968,39),'Neck')
for sign,lr in [(1,'R'),(-1,'L')]:
    def p(x,y,z):return (x*sign,y,z)
    bone('Clavicle.'+lr,p(0,971,195),p(69,976,202),'Chest')
    bone('UpperArm.'+lr,p(69,976,202),p(92,979,308),'Clavicle.'+lr)
    bone('Forearm.'+lr,p(92,979,308),p(150,980,421),'UpperArm.'+lr)
    bone('Hand.'+lr,p(150,980,421),p(180,980,491),'Forearm.'+lr)
    bone('Thigh.'+lr,p(44,975,464),p(41,975,638),'Pelvis')
    bone('Shin.'+lr,p(41,975,638),p(47,987,862),'Thigh.'+lr)
    bone('Foot.'+lr,p(47,987,862),p(47,934,971),'Shin.'+lr)
tail_anchors=[(0,984,446),(0,1069,510),(0,1163,585),(0,1252,605),(0,1313,568),(0,1373,475)]
for i,(a,b) in enumerate(zip(tail_anchors,tail_anchors[1:])):
    bone('Tail.'+str(i),a,b,'Tail.'+str(i-1) if i else 'Pelvis')
bpy.ops.object.mode_set(mode='OBJECT')
rig.show_in_front=False
arm.display_type='STICK'

def weight_chain(ob,values,centres,names):
    groups={n:ob.vertex_groups.new(name=n) for n in dict.fromkeys(names)}
    index=np.clip(np.searchsorted(centres,values)-1,0,len(centres)-2)
    alpha=np.clip((values-np.array(centres)[index])/(np.diff(centres)[index]),0,1)
    # Bucket by quantized weights for efficient Blender assignment.
    for n,g in groups.items():
        w=np.round(np.where(np.array(names)[index]==n,1-alpha,0)+np.where(np.array(names)[index+1]==n,alpha,0),2)
        for k in np.unique(w[w>0]):
            g.add(np.flatnonzero(w==k).tolist(),float(k),'REPLACE')

def material(name, mesh, data):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.42 if name.startswith(('07','08','21','22')) else .64
    bs.inputs['Specular IOR Level'].default_value=.17
    tex=cache/(name+'.png')
    if tex.exists():
        uv=mesh.uv_layers.new(name='Tailored UV')
        loops=np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',loops)
        uv.data.foreach_set('uv',data['uv'][loops].ravel())
        node=tree.nodes.new('ShaderNodeTexImage')
        node.image=bpy.data.images.load(str(tex));node.image.pack()
    else:
        color=mesh.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='POINT')
        rgb=data['color'].astype('f')/255
        rgba=np.column_stack([rgb,np.ones(len(rgb),'f')]).astype('f')
        color.data.foreach_set('color_srgb',rgba.ravel())
        node=tree.nodes.new('ShaderNodeVertexColor');node.layer_name='Pigment'
    tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
    tree.links.new(node.outputs['Color'],bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value=.36 if tex.exists() else 0
    mesh.materials.append(mat)

for path in sorted(cache.glob('*.npz')):
    data=np.load(path)
    name=path.stem
    verts=data['xyz'];faces=data['faces']
    mesh=bpy.data.meshes.new(name)
    mesh.vertices.add(len(verts));mesh.vertices.foreach_set('co',verts.ravel())
    mesh.loops.add(faces.size);mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype='i'))
    mesh.update(calc_edges=True)
    material(name,mesh,data)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000003)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    ob=bpy.data.objects.new(name,mesh);character.objects.link(ob)
    ob.parent=rig
    coords=np.zeros(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',coords)
    coords=coords.reshape(-1,3)
    z=978-coords[:,2]/.0018
    lr='R' if '_R' in name else 'L'
    num=int(name[:2])
    if num==3 or num==2:
        weight_chain(ob,z,[156,182,224,306,345],['Head','Neck','Chest','Spine','Pelvis'])
    elif num in [9,10,11,12,13]:
        weight_chain(ob,z,[192,220,296,322,411,434],['Clavicle.'+lr,'UpperArm.'+lr,
            'UpperArm.'+lr,'Forearm.'+lr,'Forearm.'+lr,'Hand.'+lr])
    elif num in [6,7,8]:
        weight_chain(ob,z,[620,653,846,877],['Thigh.'+lr,'Shin.'+lr,'Shin.'+lr,'Foot.'+lr])
    elif num in [21,22]:
        weight_chain(ob,coords[:,1]/.0018+978,[1005,1116,1208,1280,1320],['Tail.'+str(i) for i in range(5)])
    else:
        g=ob.vertex_groups.new(name='Head' if num in [1,15,16,17,18,19,20,27] else 'Pelvis')
        g.add(list(range(len(mesh.vertices))),1,'REPLACE')
    mod=ob.modifiers.new('Character rig','ARMATURE');mod.object=rig

def track(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def area(name,position,power,size):
    light=bpy.data.lights.new(name,'AREA');light.energy=power;light.shape='DISK';light.size=size
    ob=bpy.data.objects.new(name,light);scene.collection.objects.link(ob)
    ob.location=position;track(ob,(0,0,.9))

area('Large softbox',(-2.5,-4,4),150,4)
area('Blue-hour fill',(2,0,2.3),65,3.2)
area('Silhouette light',(0,3,3),70,3)
bpy.ops.object.camera_add()
cam=bpy.context.object;cam.name='Portrait orthographic';cam.data.type='ORTHO';cam.data.ortho_scale=1.89
scene.camera=cam
scene.render.resolution_x=620;scene.render.resolution_y=900;scene.render.resolution_percentage=100
def camera(angle):
    a=math.radians(angle)
    target=(0,.18*abs(math.sin(a)),.872)
    cam.location=(target[0]+4*math.sin(a),target[1]-4*math.cos(a),target[2])
    track(cam,target)
camera(0)
for screen in bpy.data.screens:
    for area_ in screen.areas:
        if area_.type=='VIEW_3D':
            sp=area_.spaces.active;sp.region_3d.view_perspective='CAMERA'
            sp.shading.type='MATERIAL';sp.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
for ob in character.objects:ob.select_set(True)
bpy.context.view_layer.objects.active=rig
scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'DeepSeek-Whale-Maid.blend'))
bpy.ops.export_scene.gltf(filepath=str(out/'DeepSeek-Whale-Maid.glb'),export_format='GLB',
    use_selection=True,export_animations=False,export_all_vertex_colors=True,export_yup=True)
for label,angle in [('front',0),('side',90),('quarter',34),('back',166)]:
    camera(angle)
    scene.render.filepath=str(cache/(label+'.png'))
    bpy.ops.render.render(write_still=True)
