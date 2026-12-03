"""Bake the existing strand breeze with the revised outfit visibly worn."""
from pathlib import Path
import bpy,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from portrait import render
out=root.parent/'work/tmp/v10-breeze-final'
out.mkdir(exist_ok=True)
scene=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for device in prefs.devices:device.use=device.type=='OPTIX'
        scene.cycles.device='GPU'
except (TypeError,RuntimeError):
    scene.cycles.device='CPU'
scene.render.use_persistent_data=True
for i in range(36):
    scene.frame_set(1+2*i)
    render('dressed',0,'bust',out/f'{i:03d}.png',14,63)
