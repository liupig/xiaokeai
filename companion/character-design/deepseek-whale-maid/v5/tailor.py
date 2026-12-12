from pathlib import Path
import json,math,sys
import numpy as np
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent;cache=root.parent/'work/v5-patterns'
scene=bpy.context.scene
rig=bpy.data.objects['小可爱 · 原始骨架'];arm=bpy.data.objects['衣装跟随骨架']
body=bpy.data.objects['小可爱 · 原始身体及表情']
collection=bpy.data.collections.new('靛蓝女仆 · 衣装裁片');scene.collection.children.link(collection)
prefixes=('03_','04_','05_','10_','11_','24_','25_','26_','白色立领','领结','缝制金纽','扇形肩褶','肩褶','双折缎结','袖口波浪','胸衣门襟','围裙','裙侧小结','金扣细圈','抽褶泡袖','立领翻折')
for ob in list(scene.objects):
    if ob.type=='MESH' and ob.name.startswith(prefixes):ob.hide_render=True;ob.hide_set(True)

def locate_bone(bone,at):
    mat=bone.matrix.copy();mat.translation=Vector(at);bone.matrix=mat;bpy.context.view_layer.update()
def point_bone(bone,child,at):
    a=(child.head-bone.head).normalized();b=(Vector(at)-bone.head).normalized()
    m=bone.matrix.copy();m2=a.rotation_difference(b).to_matrix().to_4x4()@m;m2.translation=m.translation;bone.matrix=m2
    bpy.context.view_layer.update()
for s,lr in ((1,'左'),(-1,'右')):
    top,elbow,hand=[rig.pose.bones[lr+b] for b in ('腕','ひじ','手首')]
    locate_bone(top,(s*.119,.033,1.486));point_bone(top,elbow,(s*.177,.026,1.254))
    point_bone(elbow,hand,(s*.295,.025,1.043))

# The low curls rest behind the sleeve and back sash in the source profile.
# Move only the strands in contact with those two pieces in this outfit.
for ob in scene.objects:
    if ob.hide_render or ob.type!='MESH' or not ob.name.startswith(('侧后垂卷','逐束海浪','深海波浪')):continue
    q=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',q.ravel())
    mat=np.array(ob.matrix_world);pos=q@mat[:3,:3].T+mat[:3,3]
    x,y,z=pos.T
    k=np.clip((1.53-z)/.085,0,1)*np.clip((z-.995)/.13,0,1)*np.clip((abs(x)-.095)/.075,0,1)
    delta=.73*k*np.maximum(0,.179-y)
    q+=delta[:,None]*np.array(ob.matrix_world.to_3x3().inverted()@Vector((0,1,0)))
    ob.data.vertices.foreach_set('co',q.ravel());ob.data.update()

def rest_bind(ob,bone):
    ob.parent=rig;ob.parent_type='BONE';ob.parent_bone=bone
    ob.matrix_parent_inverse=(rig.pose.bones[bone].matrix@Matrix.Translation((0,rig.data.bones[bone].length,0))).inverted()

def garment_material(name,kind):
    m=bpy.data.materials.new(name+' · 布料');m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
    tex=nt.nodes.new('ShaderNodeTexImage');file=cache/(name+'.png')
    corrected=cache/(name+'-graded.png')
    tex.image=bpy.data.images.load(str(corrected if '--use-grade' in sys.argv else file))
    tex.image.pack();tex.extension='EXTEND';ln=nt.links.new
    ln(tex.outputs[0],b.inputs['Base Color']);ln(tex.outputs[0],b.inputs['Emission Color'])
    # Painted fibre variation remains attached to the UV. Diffuse shadow, sheen
    # and the grazing-angle reflection all respond to studio/stage lighting.
    b.inputs['Emission Strength'].default_value=0
    satin=kind in ('skirt','sleeve','bow','accent','belt','whitebow')
    b.inputs['Roughness'].default_value=.44 if satin else .58
    b.inputs['Specular IOR Level'].default_value=.15 if satin else .095
    b.inputs['Sheen Weight'].default_value=.09 if satin else .055
    b.inputs['Anisotropic'].default_value=.32 if satin else .12
    tc=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=830
    noise.inputs['Detail'].default_value=1.6;ln(tc.outputs['UV'],noise.inputs[0])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.13;bump.inputs['Distance'].default_value=.00011
    ln(noise.outputs['Fac'],bump.inputs['Height']);ln(bump.outputs[0],b.inputs['Normal'])
    return m

def arm_weights(z,binding):
    if binding.startswith('arm'):
        lower=np.clip((z-292)/43,0,1);lower=lower**2*(3-2*lower)
        return [('UpperArm.'+binding[-1],1-lower),('Forearm.'+binding[-1],lower)]
    if binding=='chest':
        spine=np.clip((z-270)/33,0,1)
        return [('Chest',1-spine),('Spine',spine)]
    name={'pelvis':'Pelvis','spine':'Spine','neck':'Neck'}.get(binding)
    if not name:name=('UpperArm.' if binding.startswith('upper') else 'Hand.')+binding[-1]
    return [(name,np.ones_like(z))]

def world(p):return (np.asarray(p)-[462,966,975])*[.00190,.00190,-.00190]
def skin_surfaces():
    me=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    verts=[v.co.copy() for v in me.vertices]
    xyz=np.asarray(verts);which=np.zeros(len(verts),np.int8)
    groups={g.index for g in body.vertex_groups if any(w in g.name for w in ('腕','ひじ','手首','手捩','指'))}
    faces=[[],[],[]]
    polys=[f.vertices[:] for f in me.polygons if f.material_index in (30,70) and .98<verts[f.vertices[0]].z<1.58]
    for i in set(i for poly in polys for i in poly):
        if sum(g.weight for g in me.vertices[i].groups if g.group in groups)>.31:
            which[i]=1 if xyz[i,0]>0 else 2
    for poly in polys:
        faces[int(np.median(which[list(poly)]))].append(poly)
    return [BVHTree.FromPolygons(verts,fs) for fs in faces]
surfaces=skin_surfaces()
def fit(P,trees):
    h,w=P.shape[:2];xyz=world(P)
    center=(xyz.max(1)+xyz.min(1))*.5
    radial=xyz[:,:,:2]-center[:,None,:2];r=np.linalg.norm(radial,axis=-1)
    direction=radial/np.maximum(r,.0001)[:,:,None]
    extra=np.zeros_like(r)
    for i in range(h):
        for j in range(w):
            dx,dy=direction[i,j];cx,cy=center[i,:2];z=xyz[i,j,2]
            for tree in trees:
                limit=r[i,j]+(.052 if z>1.40 else .016)
                hit,*_=tree.ray_cast((cx+limit*dx,cy+limit*dy,z),(-dx,-dy,0),limit)
                if hit is not None:extra[i,j]=max(extra[i,j],(hit-Vector((cx,cy,z))).length+.0035-r[i,j])
    # Upper envelope of a smooth allowance keeps the darts rounded at the bust.
    margin=extra.copy()
    for _ in range(8):
        pad=np.pad(margin,((1,1),(0,0)),mode='edge')
        margin=np.maximum(extra,.25*margin+.185*(pad[2:]+pad[:-2])+.19*(np.roll(margin,1,axis=1)+np.roll(margin,-1,axis=1))+.00010)
    xyz[:,:,:2]+=margin[:,:,None]*direction
    return xyz.reshape(-1,3)
def posed_surface(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.data
    return BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[f.vertices[:] for f in me.polygons])
meshes={}
for name,kind,binding in json.loads((cache/'parts.json').read_text(encoding='utf8')):
    P=np.load(cache/(name+'.npz'))['xyz'];h,w=P.shape[:2];xyz=world(P.reshape(-1,3))
    if kind=='bodice':xyz=fit(P,[surfaces[0]])
    if kind=='sleeve':xyz=fit(P,[surfaces[1 if binding.endswith('R') else 2]])
    if kind=='belt':
        bpy.context.view_layer.update()
        xyz=fit(P,[posed_surface(meshes['01_胸衣']),posed_surface(meshes['02_钟形外裙'])])
    if kind in ('bow','collar','shoulder'):
        bpy.context.view_layer.update();shell=posed_surface(meshes['01_胸衣'])
        q=xyz.reshape(h,w,3)
        if kind=='bow':
            for row in q:
                center=row.mean(axis=0);hit,*_=shell.ray_cast((center[0],-.5,center[2]),(0,1,0))
                if hit is not None:row[:,1]+=min(0,hit.y-.007-center[1])
        elif kind=='shoulder':
            sign=1 if name.endswith('R') else -1
            for row in q:
                for pt in row:
                    for tree in (shell,surfaces[1 if sign>0 else 2],surfaces[0]):
                        hit,*_=tree.ray_cast((sign*.49,pt[1],pt[2]),(-sign,0,0),.49)
                        if hit is not None:
                            pt[0]=sign*max(sign*pt[0],sign*hit.x+.0023)
        else:
            for i,row in enumerate(q):
                sign=1 if i<(h-1)*.55 else -1
                for pt in row:
                    hit,*_=shell.ray_cast((pt[0],-.5*sign,pt[2]),(0,sign,0))
                    if hit is not None:pt[1]+=sign*min(0,sign*(hit.y-pt[1])-.0018)
    if kind=='whitebow' and name.startswith('12_'):
        bpy.context.view_layer.update();shell=posed_surface(meshes['02_钟形外裙'])
        for row in xyz.reshape(h,w,3):
            for pt in row:
                hit,*_=shell.ray_cast((pt[0],.65,pt[2]),(0,-1,0),.65)
                if hit is not None:pt[1]=max(pt[1],hit.y+.005)
    if kind=='accent':
        shell=posed_surface(meshes['02_钟形外裙']);q=xyz.reshape(h,w,3)
        offset=np.zeros(h)
        for i,row in enumerate(q):
            for x,y,z in row:
                hit,*_=shell.ray_cast((x,-.5,z),(0,1,0))
                if hit is not None:offset[i]=min(offset[i],hit.y-.0036-y)
        offset=np.convolve(np.pad(offset,(3,3),mode='edge'),np.ones(7)/7,mode='valid')
        q[:,:,1]+=offset[:,None]-.0015
    np.save(cache/(name+'-posed.npy'),xyz.reshape(h,w,3).astype('f'))
    ids=np.arange(h*w).reshape(h,w)
    polys=np.stack([ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]],-1).reshape(-1,4)
    weights=arm_weights(P[:,:,2].flatten(),binding);deform=np.zeros((len(xyz),4,4))
    for group,weight in weights:
        pb=arm.pose.bones[group];deform+=weight[:,None,None]*np.asarray(pb.matrix@pb.bone.matrix_local.inverted())
    posed=np.concatenate([xyz,np.ones((len(xyz),1))],axis=1)
    rest=np.linalg.solve(deform,posed[:,:,None])[:,:3,0]
    me=bpy.data.meshes.new(name);me.from_pydata(rest.tolist(),[],polys.tolist());me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(polys),bool))
    v,u=np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w),indexing='ij')
    uv=me.uv_layers.new();uv.data.foreach_set('uv',np.stack([u,1-v],-1).reshape(-1,2)[polys.ravel()].astype('f').ravel())
    ob=bpy.data.objects.new(name,me);collection.objects.link(ob);me.materials.append(garment_material(name,kind))
    ob.parent=arm
    for group,weight in weights:
        vg=ob.vertex_groups.new(name=group)
        for val in np.unique(weight.round(3)):
            if val>0:vg.add(np.flatnonzero(weight.round(3)==val).tolist(),float(val),'REPLACE')
    mod=ob.modifiers.new('小可爱舞台骨架跟随','ARMATURE');mod.object=arm
    meshes[name]=ob

def bvh(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],[f.vertices[:] for f in ev.data.polygons])
bpy.context.view_layer.update()
shirt=bvh(meshes['01_胸衣']);gold=bpy.data.materials['淡金扣'];blue=bpy.data.materials['蓝晶石']
def button(name,x,z,r,mat,bone,tree):
    xx,_,zz=world([x,966,z])
    p,*_=tree.ray_cast((xx,-.5,zz),(0,1,0))
    if p is None:return
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=16,location=(p.x,p.y-.0015,p.z))
    ob=bpy.context.object;ob.name=name;ob.scale=(r*.0019,r*.00105,r*.0019)
    for c in list(ob.users_collection):c.objects.unlink(ob)
    collection.objects.link(ob);ob.data.materials.append(mat);rest_bind(ob,bone)
    for f in ob.data.polygons:f.use_smooth=True
for x,z,r in [(464,202,1.7),(464,217.8,2.3),(464,235,2.2),(463,260,2.4),(445,280,3.8),(480,280,3.8),(445,297,3.8),(480,297,3.8)]:
    button('缝扣',x,z,r,gold,'上半身2' if z<274 else '上半身',shirt)
button('领结镶石',464,189,3.7,blue,'上半身2',bvh(meshes['14_领结_R']))
for label,lr,x in [('R','左',609),('L','右',315)]:
    button('袖扣',x,405,2.0,gold,lr+'手首',bvh(meshes['09_翻边袖口_'+label]))

scene.world.node_tree.nodes['Background'].inputs[1].default_value=.40
for name,loc,energy,size in [('Area',(-1.15,-2.35,3.05),77,1.55),('Area.001',(1.40,-1.60,2.0),29,1.72),('Area.002',(.65,1.15,2.50),51,1.18)]:
    ob=bpy.data.objects[name];ob.location=loc;ob.data.energy=energy;ob.data.size=size
    ob.rotation_euler=(Vector((0,0,1.19))-ob.location).to_track_quat('-Z','Y').to_euler()
# A broad lateral bounce reaches the pale ribbons tucked under the curls.
# Keep the exterior key on the skin and hair at its original exposure.
silk=bpy.data.collections.new('白缎与肩饰 · 侧补光')
for name,ob in meshes.items():
    if name.startswith(('05_','06_','08_','09_','10_','11_','12_','16_')):
        silk.objects.link(ob)
for s in (-1,1):
    light=bpy.data.lights.new('侧方柔光箱','AREA');light.energy=11;light.shape='DISK';light.size=.63
    light.color=(1,.92,.90)
    ob=bpy.data.objects.new('白缎侧补光',light);scene.collection.objects.link(ob)
    ob.location=(s*.56,.26,1.41)
    ob.rotation_euler=(Vector((s*.09,.10,1.24))-ob.location).to_track_quat('-Z','Y').to_euler()
    ob.light_linking.receiver_collection=silk;ob.light_linking.blocker_collection=collection
bpy.context.preferences.filepaths.save_version=0
target=(root/'深蓝鲸女仆·靛蓝礼裙.blend') if '--use-grade' in sys.argv else (cache/'fitting.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
