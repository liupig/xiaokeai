"""Build the editable, packed Blender master from the same geometry as the PMX."""
import json
import os
from math import radians, cos, sin
from pathlib import Path
import sys
from uuid import uuid4

import bpy
from mathutils import Vector, Quaternion

here=Path(__file__).resolve().parent
runtime=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path[:0]=[str(here.parents[1]/"tools"),str(here.parents[1]/"tools/python-packages")]
import mmd_tools

bpy.ops.wm.read_factory_settings(use_empty=True)
mmd_tools.register()
working_directory=Path.cwd()
toon_directory=here.parents[1]/'tools/mmd_tools/externals/MikuMikuDance'
try:
    os.chdir(toon_directory)
    bpy.ops.mmd_tools.import_model(filepath=str(runtime/'苏貔貅.pmx'),scale=.08,
                                   rename_bones=False,clean_model=False,log_level='WARNING')
finally:
    os.chdir(working_directory)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
mesh=max((o for o in scene.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
rig.name='苏貔貅 · V37 人体与狐尾骨架'
mesh.name='苏貔貅 · 形体、衣装与表情'
rig.show_in_front=False
# Restore the V37 relaxed review pose in the editable rig's local axes.
pose_file=runtime/'preview-pose.json'
if not pose_file.exists():pose_file=here.parent/'deepseek-whale-maid/v37/runtime/preview-pose.json'
pose=json.loads(pose_file.read_text('utf8'))
for name,(d,q,_) in pose.items():
    if (runtime/'preview-pose.json').is_file() and name in {s+n+'D' for s in ('右','左') for n in ('足','ひざ','足首')}:
        # mmd_tools already evaluates the PMX append-rotation constraint on the deformation chain.
        continue
    pb=rig.pose.bones.get(name)
    if pb is None:continue
    bind=pb.bone.matrix_local.to_quaternion()
    world_rotation=Quaternion((q[3],q[0],-q[2],q[1]))
    pb.rotation_mode='QUATERNION'
    pb.rotation_quaternion=bind.inverted() @ world_rotation @ bind
    pb.location=bind.inverted() @ (Vector((d[0],-d[2],d[1]))*.08)
for obj in scene.objects:
    if obj not in (rig,mesh) and obj.type in ('MESH','EMPTY'):
        obj.hide_render=True
        obj.hide_set(True)
profile=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))
finishes=profile['finishes']
recipes={n:r for r in finishes for n in r['materials']}
for mat in mesh.data.materials:
    mm=mat.mmd_material
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    tex=nodes.get('mmd_base_tex')
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    shader=nodes.new('ShaderNodeBsdfPrincipled')
    shader.name='舞台表面';shader.location=(120,260)
    recipe=recipes.get(mat.name,{})
    shader.inputs['Roughness'].default_value=recipe.get('roughness',.55)
    shader.inputs['Metallic'].default_value=recipe.get('metalness',0.)
    shader.inputs['Sheen Weight'].default_value=recipe.get('sheen',0.)
    shader.inputs['Coat Weight'].default_value=recipe.get('coat',0.)
    shader.inputs['Specular IOR Level'].default_value=recipe.get('specular',.32)
    shader.inputs['Base Color'].default_value=(*mm.diffuse_color,1)
    shader.inputs['Alpha'].default_value=mm.alpha
    if tex and tex.image:
        color=nodes.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY'
        color.inputs[0].default_value=1; color.inputs[2].default_value=(*recipe.get('tint',[1,1,1]),1)
        link(tex.outputs['Color'],color.inputs[1]);link(color.outputs[0],shader.inputs['Base Color'])
        if any(s in mat.name for s in ('绯','绛','开衩','绣','前裙','后裙','贝缎')):
            link(color.outputs[0],shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value=.075
        mul=nodes.new('ShaderNodeMath');mul.operation='MULTIPLY'
        mul.inputs[1].default_value=mm.alpha
        link(tex.outputs['Alpha'],mul.inputs[0]);link(mul.outputs[0],shader.inputs['Alpha'])
    if recipe.get('map'):
        file=runtime/'textures'/('yuexiao-'+recipe['map']+'-finish.png')
        im=bpy.data.images.load(str(file),check_existing=True);im.colorspace_settings.name='Non-Color'
        detail=nodes.new('ShaderNodeTexImage');detail.image=im;detail.label='表面 · 高度 / 粗糙度 / 金属线'
        detail.location=(-600,30);sep=nodes.new('ShaderNodeSeparateColor')
        link(detail.outputs['Color'],sep.inputs[0])
        for channel,driver,scale in [('Green','Roughness',recipe.get('roughness',.62)),('Blue','Metallic',recipe.get('metalness',0))]:
            mul=nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=scale
            link(sep.outputs[channel],mul.inputs[0]);link(mul.outputs[0],shader.inputs[driver])
        bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.23
        bump.inputs['Distance'].default_value=recipe.get('bump',0)*.055
        link(sep.outputs['Red'],bump.inputs['Height']);link(bump.outputs['Normal'],shader.inputs['Normal'])
    shader.inputs['Anisotropic'].default_value=recipe.get('anisotropy',0.)
    shader.inputs['Sheen Roughness'].default_value=recipe.get('sheenRough',.5)
    if mat.name.startswith('狐火') and tex and tex.image:
        link(tex.outputs['Color'],shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value=.18
    link(shader.outputs['BSDF'],output.inputs['Surface'])
    mat.surface_render_method='DITHERED'
    mat.use_transparency_overlap=bool(recipe.get('layeredGauze'))

if '--layered' in sys.argv or profile.get('meshLayers'):
    sys.path.insert(0,str(here))
    from layered_scene import build
    output=Path(sys.argv[sys.argv.index('--layered')+1]).resolve() if '--layered' in sys.argv else here/'苏貔貅.blend'
    build(rig,mesh,scene,runtime,output)
    sys.exit(0)
# Camera and lights remain editable and do not enter the PMX package.
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def study_camera(name,w,h,ox,oy,scale,angle):
    data=bpy.data.cameras.new(name)
    cam=bpy.data.objects.new(name,data);scene.collection.objects.link(cam)
    yaw=radians(angle);u=.02825*.08/scale
    centre=Vector(((w/2-ox)*u*cos(yaw),(w/2-ox)*u*sin(yaw),(oy-h/2)*u))
    cam.location=centre+Vector((5.8*sin(yaw),-5.8*cos(yaw),0))
    aim(cam,centre);data.type='ORTHO';data.ortho_scale=h*u
    cam['参考画幅']=[w,h];return cam
scene.camera=study_camera('187 · 正面全身',683,1024,340,950,1.,0)
side_camera=study_camera('186 · 侧面全身',683,1024,467,963,1.074,-56)
rear_camera=study_camera('185 · 背面全身',683,1024,340,950,1.036,180)
study_camera('199 · 头部方幅',680,680,340,358+(950-215.84)*5.56,5.56,0)
study_camera('198 · 眼妆方幅',680,680,335-68*31/5.56,355+(950-215.84+5/5.56)*31,31,0)
study_camera('196 · 发簪侧影',470,680,164,320+(950-215.84)*4.72,4.72,90)
study_camera('193 · 珠光胸衣',680,680,338,318+(950-327)*4.3,4.3,0)
study_camera('191 · 绛金腰封',680,680,335,127+(950-376)*3.85,3.85,0)
for frame,cam,active in [(1,scene.camera,''),(31,side_camera,'ProfileStudy'),(61,rear_camera,'RearStudy')]:
    marker=scene.timeline_markers.new(cam.name,frame=frame);marker.camera=cam
    for n in ('RearStudy','ProfileStudy'):
        key=mesh.data.shape_keys.key_blocks[n]
        key.value=float(n==active);key.keyframe_insert(data_path='value',frame=frame)
action=mesh.data.shape_keys.animation_data.action
for channel in action.fcurves:
    for key in channel.keyframe_points:key.interpolation='CONSTANT'
scene.frame_end=90;scene.frame_set(1)
def area(name,loc,power,size,color):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=loc;aim(ob,(0,0,1))
area('左前 · 柔光',(-2.1,-3.1,3.8),225,3.1,(1,.94,.91))
area('右侧 · 补光',(3.1,-1.4,2.1),100,4.1,(.81,.85,1))
area('发梢 · 轮廓光',(.7,2.7,3.2),245,3.6,(1,.86,.96))
world=bpy.data.worlds.new('暖灰摄影棚');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.78,.72,.73,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.55
# A separate camera-ray background gives the reference sheet its warm white
# paper. Diffuse, glossy and transmission paths still see the studio lighting.
wn=world.node_tree.nodes;wl=world.node_tree.links.new
ray=wn.new('ShaderNodeLightPath');bg=wn.new('ShaderNodeBackground')
bg.inputs[0].default_value=(1,.986,.965,1);bg.inputs[1].default_value=.919
wm=wn.new('ShaderNodeMixShader');wl(ray.outputs['Is Camera Ray'],wm.inputs[0])
wl(wn.get('Background').outputs[0],wm.inputs[1]);wl(bg.outputs[0],wm.inputs[2])
wl(wm.outputs[0],wn.get('World Output').inputs[0])
bpy.ops.mesh.primitive_plane_add(size=20,location=(0,0,-.003))
floor=bpy.context.object;floor.name='摄影棚 · 接触阴影地面'
floor_mat=bpy.data.materials.new('地面 · 接触阴影');floor_mat.use_nodes=True
floor.data.materials.append(floor_mat);fn=floor_mat.node_tree.nodes;fl=floor_mat.node_tree.links.new
ao=fn.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.24;ao.samples=16
shadow=fn.new('ShaderNodeBsdfDiffuse');shadow.inputs['Color'].default_value=(.18,.14,.16,1)
through=fn.new('ShaderNodeBsdfTransparent');fm=fn.new('ShaderNodeMixShader')
fl(ao.outputs['AO'],fm.inputs[0]);fl(shadow.outputs[0],fm.inputs[1]);fl(through.outputs[0],fm.inputs[2])
fl(fm.outputs[0],fn.get('Material Output').inputs['Surface'])
studio=study_camera('摄影棚 · 落影全身',683,1024,340,950,1.,0)
centre=Vector((.0034,0,.990));studio.location.z+=.20;aim(studio,centre)
scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=True
scene.render.resolution_x=1024;scene.render.resolution_y=1536;scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard';scene.view_settings.exposure=.035
scene.render.image_settings.file_format='PNG'
close_scene=bpy.data.scenes.new('角色近景 · 方幅')
for collection in scene.collection.children:close_scene.collection.children.link(collection)
for ob in scene.collection.objects:close_scene.collection.objects.link(ob)
close_scene.camera=bpy.data.objects['199 · 头部方幅'];close_scene.world=world
close_scene.render.engine='CYCLES';close_scene.cycles.samples=24;close_scene.cycles.use_denoising=True
close_scene.render.resolution_x=1200;close_scene.render.resolution_y=1200;close_scene.render.resolution_percentage=100
close_scene.view_settings.view_transform=scene.view_settings.view_transform;close_scene.view_settings.exposure=scene.view_settings.exposure
if len(sys.argv)>sys.argv.index('--')+2:
    sys.path.insert(0,str(here))
    from embroidery import in_blender
    in_blender(Path(sys.argv[sys.argv.index('--')+2]).resolve(),scene)
scene['造型来源']='yuhu 181–200，定妆以 187、199 为主；大肥鱼 V37 身体、骨架和表情。'
scene['操作']='时间线第 1、31、61 帧为正、侧、背定妆。在「角色近景 · 方幅」场景可切换相机。198 眼妆可将 EyeStudy 设为 1，196 发簪可将 TempleStudy 设为 1。188 绣样有独立场景。'
for screen in bpy.data.screens:
    for area_ in screen.areas:
        if area_.type=='VIEW_3D':
            sp=area_.spaces.active;sp.region_3d.view_perspective='CAMERA'
            sp.overlay.show_overlays=False;sp.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
mesh.hide_set(False);mesh.select_set(True);bpy.context.view_layer.objects.active=mesh
for im in bpy.data.images:
    if Path(im.filepath).name.lower()=='toon01.bmp' and not im.packed_file:
        im.filepath=str(here.parents[1]/'tools/mmd_tools/externals/MikuMikuDance/toon01.bmp')
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
assert len(mesh.data.shape_keys.key_blocks)>=14
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE' and i.users and i.size[0])
staged=here/('苏貔貅-'+uuid4().hex+'.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True)
os.replace(staged,here/'苏貔貅.blend')
