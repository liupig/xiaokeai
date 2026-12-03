from pathlib import Path
import bpy,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'v6'))
from foundation import body,scene
import importlib.util
spec=importlib.util.spec_from_file_location('whale_portrait_camera',root.parent/'v7/portrait.py')
camera=importlib.util.module_from_spec(spec);spec.loader.exec_module(camera)
study=bpy.data.objects['试衣底模 · 小可爱']

def choose_face(original):
    palette='发布原脸' if original else '原脸微调'
    for i in range(13):
        mat=scene[palette+str(i)]
        for o in (body,study):o.material_slots[i].material=mat
    bpy.context.view_layer.update()

def render(mode,angle,zone,path,samples=24):
    original=mode.startswith('source-')
    choose_face(original)
    camera.render(mode.removeprefix('source-'),angle,zone,path,samples)

if __name__=='__main__':
    modes=sys.argv[sys.argv.index('--')+1:]
    for key in modes:
        mode,zone,a=key.rsplit('-',2);render(mode,int(a),zone,root/(key+'.png'))
