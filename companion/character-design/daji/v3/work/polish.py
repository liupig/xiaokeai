# Scene lighting adjustment and pose-space grooming, isolated from the neutral asset.
from pathlib import Path
from mathutils import Vector, Matrix
import bpy,sys,math
root=Path(__file__).resolve().parents[1];rev=root/'review'
preview='trial' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(root/'Daji-sunset.blend'),load_ui=False)
sc=bpy.context.scene
try:
 cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
 for dev in cp.devices:dev.use=dev.type=='OPTIX'
 if any(d.use for d in cp.devices):sc.cycles.device='GPU'
except Exception as e:print(e)
sc.objects['Pearl'].data.energy=12.85;sc.objects['Pearl'].data.color=(1,.903,.832)
sc.objects['Eyesoft'].data.energy=.41
sc.objects['Crown'].data.energy=19.72
sc.objects['Pearl edge'].data.energy=6.2
sc.objects['Water bounce'].data.energy=16.2
sc.objects['Bounce'].data.energy=9;sc.objects['Bounce'].data.color=(.879,.85,1.)
sc.objects['Sun'].data.energy=92;sc.objects['Sun'].data.size=.481
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.409,.436,.641,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.278
# cool the reflected broad light; add a very thin warm Fresnel response
for k in ['Skin','Face','Hair','Silver','Fur','Satin','Tip','Chiffon','Indigo']:
 mat=bpy.data.materials.get(k)
 if not mat:continue
 nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');add=nt.nodes.new;link=nt.links.new
 u=bs.inputs['Emission Strength'].default_value
 edge=add('ShaderNodeFresnel');edge.location=(-971,-510);edge.inputs['IOR'].default_value=1.19
 r=add('ShaderNodeMath');r.location=(-771,-510);r.operation='POWER';r.inputs[1].default_value=1.071;link(edge.outputs[0],r.inputs[0])
 d=add('ShaderNodeMath');d.operation='MULTIPLY_ADD';d.location=(-551,-514)
 d.inputs[1].default_value={'Skin':1.42,'Face':.41,'Tip':1.,'Satin':.704,'Indigo':.339,'Fur':.39,'Hair':.702,'Silver':.535,'Chiffon':.124}[k]
 d.inputs[2].default_value=u*.67;link(r.outputs[0],d.inputs[0]);link(d.outputs[0],bs.inputs['Emission Strength'])
 col=bs.inputs['Emission Color']
 for a in list(col.links):nt.links.remove(a)
 col.default_value=(1,.728,.517,1) if k not in ('Hair','Silver','Fur','Tip') else (1,.8,.731,1)
 if k=='Skin':bs.inputs['Base Color'].default_value=(.872,.607,.593,1)
 if k=='Chiffon':bs.inputs['Alpha'].default_value=.459
 if k=='Indigo':bs.inputs['Roughness'].default_value=.337
 if k=='Satin':bs.inputs['Roughness'].default_value=.289
# shift the tip with its own tail chain, pivoting about the root
rig=next(o for o in sc.objects if o.type=='ARMATURE')
b=rig.pose.bones['雪尾-1'];c=b.matrix.translation.copy()
b.matrix=Matrix.Translation(c+Vector((.005,0,.059)))@Matrix.Rotation(-.131,4,'Y')@Matrix.Translation(-c)@b.matrix
bpy.context.view_layer.update()
# Preserve the actual ear-loop anchor while draping the tresses behind the earrings.
for ob in sc.objects:
 if not ob.name.startswith(('03 Hair·Down curl','03 Hair·Temple','03 Hair·Nape wave')):continue
 if not ob.data.shape_keys:continue
 q=ob.data.shape_keys.key_blocks.get('Sea breeze')
 if not q:continue
 for pt in q.data:
  v=pt.co;h=v.z/.08;w=math.exp(-((h-19.71)/.499)**4)
  v.x+=.08*math.copysign(.041*w,v.x)
  v.y+=.08*.21*w
# Face the ear drops towards the camera while retaining the upper end of the wire.
for ob in sc.objects:
 if ob.type!='MESH' or not ob.name.startswith('06 Jewels·'):continue
 a=ob.data.vertices[0].co/.08
 if not (.9<abs(a.x)<1.23 and 19.44<a.z<20.254 and -.461<a.y<.01):continue
 if ob.data.shape_keys:continue
 ob.shape_key_add(name='Basis');q=ob.shape_key_add(name='Earring swing')
 for pt in q.data:
  v=pt.co;u=max(0,min(1,(-v.y/.08-.05)/.167)) if 'Hook' in ob.name else 1.
  v.x-=math.copysign(.185*.08*u,v.x);v.y-=.08*(.367+max(0,20.11-v.z/.08)*.224)*u
  v.z-=.08*(.047+max(0,20.1-v.z/.08)*.226)*u
 q.value=1.
if preview:
 sc.render.resolution_percentage=50;sc.cycles.samples=8;sc.render.filepath=str(rev/'tonal.png')
else:
 sc.render.resolution_percentage=100;sc.cycles.samples=32;sc.render.filepath='//review/Daji-sunset.png'
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(root/'Daji-sunset.blend'),compress=True)
 sc.render.filepath=str(rev/'Daji-sunset.png')
bpy.ops.render.render(write_still=True)
