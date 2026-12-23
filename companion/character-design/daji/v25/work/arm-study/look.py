from pathlib import Path
import sys, json, math, bpy
from mathutils import Vector, Quaternion
here=Path(__file__).resolve().parent
work=here.parent;root=work.parent;rev=root/'review'/'arm-study'
for tag in sys.argv[sys.argv.index('--')+1:]:
 bpy.ops.wm.open_mainfile(filepath=str(root.parent/tag/'Daji.blend'),load_ui=False)
 sc=bpy.context.scene;cam=sc.camera
 cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
 for dev in cp.devices:dev.use=dev.type=='OPTIX'
 if any(x.use for x in cp.devices):sc.cycles.device='GPU'
 arm=next(o for o in sc.objects if o.type=='ARMATURE')
 arm.hide_set(False)
 clips=json.loads((here/(tag+'.json')).read_text('utf8'))
 info=json.loads((work/'temp'/'v25-clips.json').read_text('utf8'))
 bb=[arm.pose.bones[n] for n in info['names'][:min(267,len(arm.pose.bones))]]
 frame=clips['frames'][28]['record']
 clips={'clips':{'jong':{'frames':[frame]}}}
 exec((work/'joints.py').read_text('utf8'))
 pose('jong',0)
 sc.render.resolution_percentage=100
 sc.render.resolution_x=690;sc.render.resolution_y=875
 sc.render.film_transparent=False
 bg=sc.world.node_tree.nodes.get('Background')
 nt=sc.world.node_tree;node=nt.nodes
 mix=node.new('ShaderNodeMixShader');back=node.new('ShaderNodeBackground');rays=node.new('ShaderNodeLightPath')
 back.inputs[0].default_value=(.048,.078,.142,1);back.inputs[1].default_value=.78
 nt.links.new(rays.outputs[0],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(back.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],next(n for n in node if n.type=='OUTPUT_WORLD').inputs[0])
 target=Vector((-.04,.0,20.76))*.08
 cam.location=target+Vector((0,-1.765,0))
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.type='PERSP';cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=32;cam.data.lens=32*1.765/(9.34*.08)
 sc.cycles.samples=10;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPTIX'
 sc.render.filepath=str(rev/(tag+'-look.png'));bpy.ops.render.render(write_still=True)
