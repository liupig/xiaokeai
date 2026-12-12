from pathlib import Path
import bpy

scene=bpy.context.scene
assert scene.get('卷发导链')
scene['长发贴身碰撞']=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parent/'深蓝鲸女仆·长发碰撞.blend'),compress=True)
