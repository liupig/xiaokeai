"""Build the editable, packed Blender master from the same geometry as the PMX."""
import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector, Quaternion

here=Path(__file__).resolve().parent
runtime=Path(sys.argv[sys.argv.index('--')+1]).resolve()
sys.path[:0]=[str(here.parents[1]/"tools"),str(here.parents[1]/"tools/python-packages")]
import mmd_tools

bpy.ops.wm.read_factory_settings(use_empty=True)
mmd_tools.register()
bpy.ops.mmd_tools.import_model(filepath=str(runtime/'苏貔貅.pmx'),scale=.08,
                               rename_bones=False,clean_model=False,log_level='WARNING')
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
mesh=max((o for o in scene.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
rig.name='苏貔貅 · V37 人体与狐尾骨架'
mesh.name='苏貔貅 · 形体、衣装与表情'
rig.show_in_front=False
# Restore the V37 relaxed review pose in the editable rig's local axes.
pose=json.loads((here.parent/'deepseek-whale-maid/v37/runtime/preview-pose.json').read_text('utf8'))
for name,(d,q,_) in pose.items():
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
finishes=json.loads((runtime/'xiaokeai-pbr.json').read_text('utf8'))['finishes']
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
    shader.inputs['Specular IOR Level'].default_value=.32
    shader.inputs['Base Color'].default_value=(*mm.diffuse_color,1)
    shader.inputs['Alpha'].default_value=mm.alpha
    if tex and tex.image:
        color=nodes.new('ShaderNodeMixRGB');color.blend_type='MULTIPLY'
        color.inputs[0].default_value=1; color.inputs[2].default_value=(*recipe.get('tint',[1,1,1]),1)
        link(tex.outputs['Color'],color.inputs[1]);link(color.outputs[0],shader.inputs['Base Color'])
        mul=nodes.new('ShaderNodeMath');mul.operation='MULTIPLY'
        mul.inputs[1].default_value=mm.alpha
        link(tex.outputs['Alpha'],mul.inputs[0]);link(mul.outputs[0],shader.inputs['Alpha'])
    link(shader.outputs['BSDF'],output.inputs['Surface'])
    mat.surface_render_method='DITHERED'
    mat.use_transparency_overlap=False

# Camera and lights remain editable and do not enter the PMX package.
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

camera=bpy.data.cameras.new('全身 · 正交')
cam=bpy.data.objects.new('苏貔貅 · 全身相机',camera);scene.collection.objects.link(cam)
cam.location=(0,-5.8,.955);aim(cam,(0,0,.955));camera.type='ORTHO';camera.ortho_scale=2.12
scene.camera=cam
def area(name,loc,power,size,color):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=loc;aim(ob,(0,0,1))
area('左前 · 柔光',(-2.5,-3.8,4),280,4,(1,.89,.84))
area('右侧 · 补光',(3,-2,2.3),200,3,(.83,.88,1))
area('发梢 · 轮廓光',(.7,2.7,3),310,2.5,(1,.80,.91))
world=bpy.data.worlds.new('暖灰摄影棚');scene.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.78,.72,.73,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.55
scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=True
scene.render.resolution_x=850;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'
scene['造型来源']='yuhu 181–200，定妆以 187、199 为主；大肥鱼 V37 身体、骨架和表情。'
scene['操作']='衣装与发尾可按材质选择网格。狐耳与十尾可在姿态模式中独立调整。'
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
bpy.ops.wm.save_as_mainfile(filepath=str(here/'苏貔貅.blend'),compress=True)
