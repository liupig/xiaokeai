"""Editable fitted pattern objects from a skinned Blender mesh, with a separate design-sheet scene."""
from collections import defaultdict
from pathlib import Path
import json
import numpy as np
import bpy
from mathutils import Vector

def array(data,property,shape,dtype='f'):
    a=np.empty(shape,dtype=dtype);data.foreach_get(property,a.ravel());return a


def fit_arms(scene,profile):
    """Make a reversible fitting view from the same dressed, fully rigged objects."""
    labels={part['label']:set(part['materials']) for part in profile['fittingParts']}
    wardrobe=bpy.data.collections['穿戴总成']
    fox=bpy.data.collections['狐耳狐尾']
    visible=scene.view_layers['完整着装']
    bpy.context.window.view_layer=visible
    animal=next(o for o in fox.objects if o.type=='MESH')
    def material_names(obj):
        return [m.mmd_material.name_j or m.name for m in obj.data.materials]
    slots=np.array([n in labels['狐尾'] for n in material_names(animal)])
    mids=array(animal.data.polygons,'material_index',(len(animal.data.polygons),),'i')
    chosen=slots[mids]
    assert chosen.any() and not chosen.all()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=animal;animal.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    animal.data.polygons.foreach_set('select',chosen);animal.data.update()
    before=set(bpy.data.objects)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.separate(type='SELECTED');bpy.ops.object.mode_set(mode='OBJECT')
    tail,=set(bpy.data.objects)-before
    from layered_scene import trim_materials
    trim_materials(animal);trim_materials(tail)
    animal.name='苏貔貅 · 狐耳';tail.name='苏貔貅 · 狐尾'
    assert len(tail.data.polygons)==np.count_nonzero(chosen)
    hidden={}
    for label,names in labels.items():
        parent=fox if label=='狐尾' else wardrobe
        col=bpy.data.collections.new(label);parent.children.link(col)
        matches=[tail] if label=='狐尾' else [
            ob for ob in wardrobe.all_objects if ob.type=='MESH' and set(material_names(ob)).intersection(names)]
        assert matches,label
        for ob in matches:
            assert set(material_names(ob))<=names,(label,ob.name)
            for old in list(ob.users_collection):
                if old==parent or old.name in parent.children:old.objects.unlink(ob)
            col.objects.link(ob)
        hidden[label]=parent.name
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.scene.view_layer_add(type='COPY')
    fitting=bpy.context.window.view_layer;fitting.name='人物 · 查看双臂'
    for label,parent in hidden.items():
        fitting.layer_collection.children[parent].children[label].exclude=True
    scene['操作']='人物 · 查看双臂是默认视图。展开穿戴总成，分别勾选左袖、右袖、腕饰。展开狐耳狐尾可单独勾选狐尾。'

def split_wearables(source,records,target):
    mesh=source.data;poly=mesh.polygons;nv=len(mesh.vertices);nf=len(poly)
    assert len(mesh.loops)==3*nf
    points=array(mesh.vertices,'co',(nv,3))
    triangles=array(mesh.loops,'vertex_index',(nf,3),'i')
    mids=array(poly,'material_index',(nf,),'i')
    uv=array(mesh.uv_layers.active.data,'uv',(nf,3,2))
    normals=array(mesh.corner_normals,'vector',(nf,3,3))
    native=array(mesh.attributes['pmx_source_index'].data,'value',(nv,),'i')
    keys={k.name:array(k.data,'co',(nv,3)) for k in mesh.shape_keys.key_blocks} if mesh.shape_keys else {}
    weightlist=[[(source.vertex_groups[g.group].name,g.weight) for g in v.groups if g.weight>0 and source.vertex_groups[g.group].name!='mmd_vertex_order'] for v in mesh.vertices]
    by_piece=defaultdict(list)
    for j,mat in enumerate(mesh.materials):
        entry=records[mat.mmd_material.name_j or mat.name]
        by_piece[(entry['collection'],entry['piece'])].append(j)
    result=[];total=0
    for (group,name),used in by_piece.items():
        face=np.flatnonzero(np.isin(mids,used));fs=triangles[face];vid,iv=np.unique(fs,return_inverse=True)
        tri=iv.reshape(-1,3);n=len(vid);nf=len(tri);new=bpy.data.meshes.new(name)
        new.from_pydata(points[vid].tolist(),[],tri.tolist())
        new.polygons.foreach_set('use_smooth',np.ones(nf,dtype=bool))
        for slot in used:new.materials.append(mesh.materials[slot])
        new.polygons.foreach_set('material_index',np.searchsorted(used,mids[face]).astype('i'))
        new.update(calc_edges=True)
        layer=new.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv',np.ascontiguousarray(uv[face]).ravel())
        new.normals_split_custom_set(np.ascontiguousarray(normals[face]).reshape(-1,3).tolist())
        attr=new.attributes.new('pmx_source_index','INT','POINT')
        attr.data.foreach_set('value',native[vid])
        ob=bpy.data.objects.new(name,new);target[group].objects.link(ob)
        ob.parent=source.parent;ob.matrix_parent_inverse=source.matrix_parent_inverse.copy();ob.matrix_basis=source.matrix_basis.copy()
        for mod in source.modifiers:
            if mod.type=='ARMATURE':
                skin=ob.modifiers.new('共用角色骨架','ARMATURE');skin.object=mod.object;skin.use_deform_preserve_volume=mod.use_deform_preserve_volume
        batch=defaultdict(lambda:defaultdict(list))
        for v,i in enumerate(vid):
            for bone,weight in weightlist[i]:batch[bone][weight].append(v)
        for bone,cluster in batch.items():
            vg=ob.vertex_groups.new(name=bone)
            for weight,indices in cluster.items():vg.add(indices,weight,'REPLACE')
        for key,coords in keys.items():
            if key=='Basis' or np.array_equal(coords[vid],points[vid]):continue
            if not ob.data.shape_keys:ob.shape_key_add(name='Basis',from_mix=False)
            block=ob.shape_key_add(name=key,from_mix=False);block.data.foreach_set('co',np.ascontiguousarray(coords[vid]).ravel())
        ob['穿戴部位']=group
        ob.asset_mark();ob.asset_data.description=group+' · 苏貔貅独立衣饰，保留原位和骨骼权重'
        result.append(ob);total+=nf
        assert np.array_equal(array(new.vertices,'co',(n,3)),points[vid])
        assert np.array_equal(native[vid][tri],native[fs])
    assert total==len(mesh.polygons)
    return result

def fitting_samples(main,folder):
    entries=json.loads((folder/'samples.json').read_text('utf8'))
    scene=bpy.data.scenes.new('设定单品 · 188 与 194');scene.world=main.world
    col=bpy.data.collections.new('独立样饰');scene.collection.children.link(col)
    for j,e in enumerate(entries):
        data=np.load(folder/(e['file']+'.npz'));p,f,uv,mask=[data[k] for k in ('p','f','uv','mat')]
        mesh=bpy.data.meshes.new(e['name']);mesh.from_pydata(p.tolist(),[],f.tolist());mesh.update()
        im=bpy.data.images.load(str(folder/(e['file']+'.png')),check_existing=True);im.pack()
        for k in (0,1):
            mat=bpy.data.materials.new(e['name']+(' · 金工' if k==0 else ' · 面料'));mat.use_nodes=True
            node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im
            bs=mat.node_tree.nodes.get('Principled BSDF');link=mat.node_tree.links.new;link(node.outputs['Color'],bs.inputs['Base Color'])
            bs.inputs['Metallic'].default_value=.70 if k==0 else .05;bs.inputs['Roughness'].default_value=.36 if k==0 else .46
            bs.inputs['Anisotropic'].default_value=.35
            if k==1 and j<4:link(node.outputs['Alpha'],bs.inputs['Alpha'])
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',np.asarray(mask,dtype='i'))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
        layer=mesh.uv_layers.new(name='设定纹样');uv=uv.copy();uv[:,1]=1-uv[:,1];layer.data.foreach_set('uv',np.asarray(uv[f],dtype='f').ravel())
        ob=bpy.data.objects.new(e['name'],mesh);col.objects.link(ob)
        ob.location=((j%3-1)*.55,0,.26 if j<3 else -.26)
        ob['设定原图']=e['plate'];ob.asset_mark();ob.asset_data.description=f"图 {e['plate']} 独立设定单品"
    data=bpy.data.cameras.new('样饰正面');cam=bpy.data.objects.new(data.name,data);scene.collection.objects.link(cam)
    cam.location=(0,-3,0);cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO';data.ortho_scale=1.74;scene.camera=cam
    for name,pt,energy,size in [('样品柔光',(-1,-1.7,2),70,2.3),('样品补光',(1.3,-1.2,.2),36,2.)]:
        d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.size=size
        o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=pt;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
    scene.render.resolution_x=1440;scene.render.resolution_y=920;scene.render.resolution_percentage=100
    return scene

def assemble(scene,objects,cols,rig,profile,runtime):
    # Category collections retain the complete worn transforms and can be appended as one outfit.
    records=profile['wardrobeParts'];full=scene.view_layers['完整着装'];body=scene.view_layers['仅看人体']
    bpy.context.window.view_layer=full
    wardrobe=bpy.data.collections.new('穿戴总成');scene.collection.children.link(wardrobe)
    cats={}
    for label in dict.fromkeys(r['collection'] for r in records.values()):
        c=bpy.data.collections.new(label);wardrobe.children.link(c);cats[label]=c
    allparts=[]
    for label in ('衣装','首饰'):
        src=objects[label];allparts+=split_wearables(src,records,cats)
        bpy.data.objects.remove(src,do_unlink=True)
        bpy.data.collections.remove(cols[label])
    body.layer_collection.children[wardrobe.name].exclude=True
    alone=scene.view_layers.new('仅看衣饰')
    for label in ('人体','头发','狐耳狐尾'):
        alone.layer_collection.children[cols[label].name].exclude=True
    visible_parts=set(allparts)|{objects[n] for n in ('人体','头发','狐耳狐尾')}
    for layer in (alone,body,full):
        for ob in scene.objects:
            if ob.type in ('EMPTY','ARMATURE','MESH') and ob not in visible_parts and ob.name in layer.objects:
                ob.hide_set(True,view_layer=layer)
    scene.frame_set(31);bpy.context.window.view_layer=full
    if (runtime.parent/'samples/samples.json').exists():fitting_samples(scene,runtime.parent/'samples')
    sc=.02825*.08/.852
    scene.render.resolution_x=800;scene.render.resolution_y=1200
    for label,x,y,span,square in [('200 · 正面全身',266.5,400,800,False),('193 · 白缎叠瓣',267,237+27*.143,800*.143,True),('191 · 交襟腰封',266,280+230*.18,800*.18,True)]:
        cd=bpy.data.cameras.new(label);cam=bpy.data.objects.new(label,cd);scene.collection.objects.link(cam)
        cd.type='ORTHO';cd.ortho_scale=span*sc;z=(765-y)*sc
        cam.location=((x-267)*sc,-4,z);cam.rotation_euler=(Vector(((x-267)*sc,0,z))-cam.location).to_track_quat('-Z','Y').to_euler()
        cam['参考图尺寸']='800 × 800' if square else '533 × 800'
        if not square:scene.camera=cam
    if any(r.get('map') in ('190-cuff-satin', 'tailored-ivory', 'pearl-bell') for r in profile['finishes']):
        for label,x,y,span in [('192 · 右肩纱卷边',201,254,145),('190 · 右阔袖与桃绡',162,377,230)]:
            cd=bpy.data.cameras.new(label);cam=bpy.data.objects.new(label,cd)
            scene.collection.objects.link(cam);cd.type='ORTHO';cd.ortho_scale=span*sc
            cam.location=((x-267)*sc,-4,(765-y)*sc)
            cam.rotation_euler=scene.camera.rotation_euler.copy()
        receiver=bpy.data.collections.new('袖绡柔光受光件')
        for ob in allparts:
            if any(s in ob.name for s in ('肩纱','阔袖','袖口','腕后','垂袖')):
                receiver.objects.link(ob)
        data=bpy.data.lights.new('袖缎条形柔光','AREA')
        data.shape='RECTANGLE';data.size=.36;data.size_y=1.35
        data.energy=17;data.color=(1,.88,.83)
        lamp=bpy.data.objects.new(data.name,data);scene.collection.objects.link(lamp)
        lamp.location=(-1.05,-1.25,1.96)
        lamp.rotation_euler=(Vector((-.19,0,1.20))-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.light_linking.receiver_collection=receiver
    scene['操作']='穿戴总成可整体隐藏。展开后可逐件选择、隐藏和编辑。视图层提供完整着装、仅看衣饰、仅看人体。另一个场景陈列 188 和 194 的设定单品。'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.shading.type='MATERIAL'
                sp.shading.use_scene_lights=True;sp.shading.use_scene_world=True
                sp.region_3d.view_distance=3.5;sp.region_3d.view_location=(0,0,.97)
    print('WEARABLES',len(allparts),sum(len(ob.data.polygons) for ob in allparts),flush=True)
