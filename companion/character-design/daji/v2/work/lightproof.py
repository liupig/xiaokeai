from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'Daji-sunset.blend'),load_ui=False)
sc=bpy.context.scene
try:
 cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
 for dev in cp.devices:dev.use=dev.type=='OPTIX'
 if any(d.use for d in cp.devices):sc.cycles.device='GPU'
except Exception as e:print(e)
sc.render.film_transparent=True
sc.render.resolution_percentage=50
sc.render.use_persistent_data=True
sc.cycles.samples=9
lamps=[ob for ob in sc.objects if ob.type=='LIGHT']
def capture(name):
 sc.render.filepath=str(root/'review'/('light-'+name+'.png'));bpy.ops.render.render(write_still=True)
print('Lighting rig',[(l.name,round(l.data.energy,2)) for l in lamps])
capture('full')
for ob in lamps:ob.hide_render=ob.name in ('Sun','Crown','Water bounce','Pearl edge')
capture('soft')
for ob in lamps:ob.hide_render=ob.name not in ('Sun','Crown','Water bounce','Pearl edge')
capture('rim')
for ob in lamps:ob.hide_render=False
clay=bpy.data.materials.new('Grey / studio proof')
clay.use_nodes=True
bs=clay.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.42,.42,.42,1)
bs.inputs['Roughness'].default_value=.61
sc.view_layers[0].material_override=clay
capture('clay')
