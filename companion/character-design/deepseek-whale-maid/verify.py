"""Reopen the packed source, then test deformation and render the exported GLB separately."""
import bpy,sys,math
from mathutils import Vector
from pathlib import Path

folder,cache=map(Path,sys.argv[sys.argv.index('--')+1:])
folder=folder.resolve()
bpy.ops.wm.open_mainfile(filepath=str(folder/'DeepSeek-Whale-Maid.blend'))
images=[i for i in bpy.data.images if i.source=='FILE' and i.users]
assert images and all(i.packed_file for i in images)
print('Packed texture images:',len(images),flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(folder/'DeepSeek-Whale-Maid.glb'))
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
print('Imported mesh objects:',len(objs),[o.name for o in objs if not o.name[:2].isdigit()],flush=True)
objs=[o for o in objs if o.name[:2].isdigit()]
assert len(objs)==76, [o.name for o in objs]
assert all(any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) for o in objs)
assert all(len(v.groups)>0 for o in objs for v in o.data.vertices)
def pos(obj,index):
    dep=bpy.context.evaluated_depsgraph_get();e=obj.evaluated_get(dep)
    return e.matrix_world@e.data.vertices[index].co
for part,bone in [('22_Fluke_1','Tail.1'),('12_Palm_R','Forearm.R')]:
    ob=next(o for o in objs if o.name.startswith(part))
    index=len(ob.data.vertices)//2
    p=pos(ob,index);b=rig.pose.bones[bone]
    b.rotation_mode='XYZ';b.rotation_euler.y=.38;b.rotation_euler.z=.26
    bpy.context.view_layer.update()
    shift=(p-pos(ob,index)).length
    assert shift>.008,(part,shift)
    b.rotation_euler=(0,0,0);bpy.context.view_layer.update()
    assert (p-pos(ob,index)).length<.0001
    print('Pose and reset:',part,round(shift,4),flush=True)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=7;scene.cycles.use_denoising=True
scene.view_settings.view_transform='Standard'
world=bpy.data.worlds.new('Studio');scene.world=world;world.use_nodes=True
bg=world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.70,.73,.83,1);bg.inputs[1].default_value=.66
for loc,energy in [((-2,-3,3.8),135),((2,1,2),60)]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object;o.data.energy=energy;o.data.shape='DISK';o.data.size=3
    o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(1.8,-3.9,.87))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,.09,.87))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=1.89;scene.camera=cam
scene.render.resolution_x=620;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.film_transparent=True;scene.render.image_settings.color_mode='RGBA'
scene.render.filepath=str(cache/'reimport.png')
bpy.ops.render.render(write_still=True)
print('Verified GLB:',len(objs),'meshes,',len(rig.data.bones),'bones',flush=True)
