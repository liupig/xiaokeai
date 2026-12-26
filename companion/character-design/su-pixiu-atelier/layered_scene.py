"""Organize the imported, weighted mesh into independently switchable objects."""
from pathlib import Path
from math import radians
import json
import numpy as np
import bpy
from mathutils import Vector, Quaternion

def trim_materials(ob):
    slots=ob.data.materials
    face_ids=np.empty(len(ob.data.polygons),np.int32)
    ob.data.polygons.foreach_get('material_index',face_ids)
    used=set(np.unique(face_ids))
    before=[s.name for s in slots]
    for index in reversed(range(len(slots))):
        if index not in used:slots.pop(index=index)
    shifted=np.empty_like(face_ids)
    ob.data.polygons.foreach_get('material_index',shifted)
    keep=[before[i] for i in sorted(used)]
    assert [s.name for s in slots]==keep
    assert np.array_equal(shifted,np.searchsorted(sorted(used),face_ids))

def build(rig,mesh,scene,runtime,output):
    groups=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))['meshLayers']
    names=['人体','衣装','头发','狐耳狐尾','首饰']
    cols={}
    for name in names:
        col=bpy.data.collections.new(name);scene.collection.children.link(col);cols[name]=col
    def move(ob,col):
        for prev in list(ob.users_collection):prev.objects.unlink(ob)
        col.objects.link(ob)
    def mat_group(mat):
        return groups.get(mat.mmd_material.name_j,groups.get(mat.name))
    m=mesh.data
    assert all(mat_group(mat) for mat in m.materials)
    expected={}
    counts=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get('material_index',counts)
    for name in names:
        expected[name]=int(sum(np.isin(counts,[k for k,mat in enumerate(m.materials) if mat_group(mat)==name])))
    del counts
    orig=m.attributes.new('pmx_source_index','INT','POINT')
    orig.data.foreach_set('value',np.arange(len(m.vertices),dtype=np.int32))
    original_keys={}
    for k in m.shape_keys.key_blocks:
        if k.name.startswith('Basis.'):continue
        a=np.empty(len(m.vertices)*3,'f');k.data.foreach_get('co',a)
        original_keys[k.name]=a.reshape(-1,3)
    original_basis=next(iter(original_keys.values()))
    bpy.context.tool_settings.mesh_select_mode=(False,False,True)
    bpy.ops.object.select_all(action='DESELECT')
    objects={}
    for name in names[1:]:
        bpy.context.view_layer.objects.active=mesh;mesh.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='DESELECT');bpy.ops.object.mode_set(mode='OBJECT')
        data=mesh.data;slots=np.array([mat_group(mat)==name for mat in data.materials])
        indices=np.empty(len(data.polygons),np.int32);data.polygons.foreach_get('material_index',indices)
        data.polygons.foreach_set('select',slots[indices]);data.update()
        before=set(bpy.data.objects)
        bpy.ops.object.mode_set(mode='EDIT')
        result=bpy.ops.mesh.separate(type='SELECTED')
        bpy.ops.object.mode_set(mode='OBJECT')
        fresh=set(bpy.data.objects)-before
        assert 'FINISHED' in result and len(fresh)==1,(result,len(fresh),name)
        part=fresh.pop();assert len(part.data.polygons)==expected[name],(name,len(part.data.polygons),expected[name])
        part.name='苏貔貅 · '+name
        move(part,cols[name]);objects[name]=part
        bpy.ops.object.select_all(action='DESELECT')
    mesh.name='苏貔貅 · 人体';move(mesh,cols['人体']);objects['人体']=mesh
    assert len(mesh.data.polygons)==expected['人体']==76590
    for group,ob in objects.items():
        trim_materials(ob)
        assert any(m.type=='ARMATURE' and m.object==rig for m in ob.modifiers)
        ids=np.empty(len(ob.data.vertices),np.int32)
        ob.data.attributes['pmx_source_index'].data.foreach_get('value',ids)
        actual=np.empty(len(ids)*3,'f');ob.data.vertices.foreach_get('co',actual)
        assert np.max(abs(actual.reshape(-1,3)-original_basis[ids]))<.000002,group
        ref=original_basis[ids]
        for keyname,coords in list(original_keys.items())[1:]:
            delta=coords[ids]
            keys=ob.data.shape_keys.key_blocks
            key=keys.get(keyname)
            if np.array_equal(delta,ref):
                if key:ob.shape_key_remove(key)
            else:
                if key is None:key=ob.shape_key_add(name=keyname,from_mix=False)
                key.data.foreach_set('co',np.ascontiguousarray(delta).ravel())
                test=np.empty_like(actual);key.data.foreach_get('co',test)
                assert np.array_equal(test,delta.ravel()),(group,keyname)
        for key in list(ob.data.shape_keys.key_blocks)[1:]:
            if key.name.startswith('Basis.'):ob.shape_key_remove(key)
        if group=='人体':
            assert not any(k.name in ('RearStudy','ProfileStudy','TempleStudy') for k in ob.data.shape_keys.key_blocks)
        print(group,len(ob.data.vertices),len(ob.data.polygons),flush=True)
    # Store fitting and relaxed poses as named frames of the same skeleton.
    saved={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones if not pb.matrix_basis.is_identity}
    for name,mat in saved.items():
        pb=rig.pose.bones[name];pb.rotation_mode='QUATERNION';pb.matrix_basis.identity()
        from mathutils import Matrix
        pb.matrix_basis=Matrix.Identity(4)
        pb.keyframe_insert(data_path='location',frame=1);pb.keyframe_insert(data_path='rotation_quaternion',frame=1)
        pb.matrix_basis=mat
        pb.keyframe_insert(data_path='location',frame=31);pb.keyframe_insert(data_path='rotation_quaternion',frame=31)
    scene.frame_start=1;scene.frame_end=31
    scene.timeline_markers.new('原始绑定姿势',frame=1);scene.timeline_markers.new('自然站姿',frame=31)
    scene.frame_set(1)
    def aim(ob,target): ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    def camera(name,location):
        data=bpy.data.cameras.new(name);ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob)
        ob.location=location;aim(ob,(0,0,.90));data.type='ORTHO';data.ortho_scale=2.18;return ob
    scene.camera=camera('正面',(0,-5,.90))
    camera('侧面',(5,0,.90));camera('背面',(0,5,.90))
    for name,loc,power,size,color in [('主光',(-2,-3,3.6),220,3.2,(1,.95,.91)),('补光',(2,-2,2.4),90,3.5,(.83,.89,1)),('轮廓光',(1,2.8,3),210,3.0,(1,.89,.88))]:
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
        ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=loc;aim(ob,(0,0,1))
    world=bpy.data.worlds.new('摄影棚');world.use_nodes=True;scene.world=world
    world.node_tree.nodes['Background'].inputs[0].default_value=(.81,.80,.77,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.65
    scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
    scene.render.resolution_x=900;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
    full=bpy.context.view_layer;full.name='完整着装'
    body=scene.view_layers.new('仅看人体')
    for name in names[1:]:body.layer_collection.children[cols[name].name].exclude=True
    # F12 renders whichever layer the user inspects from the viewport.
    scene.render.use_single_layer=True
    for item in bpy.data.images:
        if Path(item.filepath).name.lower()=='toon01.bmp' and not item.packed_file:
            item.filepath=str(Path(__file__).resolve().parents[2]/'tools/mmd_tools/externals/MikuMikuDance/toon01.bmp')
    bpy.ops.file.pack_all()
    assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.users and i.size[0])
    rig.hide_set(True,view_layer=full);rig.hide_set(True,view_layer=body)
    parts=set(objects.values())
    for ob in scene.objects:
        if ob.type in ('MESH','EMPTY') and ob not in parts:
            ob.hide_set(True,view_layer=body);ob.hide_set(True,view_layer=full)
    bpy.context.window.view_layer=body
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.overlay.show_overlays=False
                sp.shading.type='SOLID';sp.shading.color_type='SINGLE';sp.shading.single_color=(.77,.73,.69)
                sp.shading.light='STUDIO';sp.shading.show_shadows=True;sp.shading.show_cavity=False
                sp.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                sp.region_3d.view_distance=2.75;sp.region_3d.view_location=(0,0,.90);sp.region_3d.view_perspective='ORTHO'
    scene['查看方式']='右上角视图层：仅看人体 / 完整着装。第 1 帧是原始绑定姿势，第 31 帧是自然站姿。'
    scene['人体来源']='大肥鱼 V37 实存 53,278 面，同源 V20 恢复裁切前的 23,312 面。'
    profile=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))
    if profile.get('wardrobeParts'):
        from wardrobe_scene import assemble
        assemble(scene,objects,cols,rig,profile,runtime)
        bpy.ops.file.pack_all()
    if profile.get('strandGroups'):
        from silver_strands_scene import install
        install(scene, cols['头发'], rig, runtime, profile)
    if profile.get('sleevePattern')=='200-bias':
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    region=area.spaces.active.region_3d
                    region.view_rotation=scene.camera.rotation_euler.to_quaternion()
                    region.view_location=(0,0,1.10)
                    region.view_distance=1.84
    if profile.get('fittingParts'):
        from wardrobe_scene import fit_arms
        fit_arms(scene,profile)
    bpy.context.preferences.filepaths.save_version=0
    import os, uuid
    staged=output.with_name('character-'+uuid.uuid4().hex+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True)
    os.replace(staged,output)
