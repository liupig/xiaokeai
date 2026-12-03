from pathlib import Path
import sys
import bpy
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from portrait import render
out=root.parent/'work/tmp/v9-breeze'
out.mkdir(exist_ok=True)
scene=bpy.context.scene
scene.render.use_persistent_data=True
# Render one loop at twelve fps, sampling the 24 fps Blender timeline.
for i in range(36):
    scene.frame_set(1+2*i)
    render('dressed',0,'bust',out/f'{i:03d}.png',14,63)
