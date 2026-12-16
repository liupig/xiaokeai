"""Package the skinned model and its live material dependencies for the stage."""
import argparse
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from model import pmx
from study import motion


def package(runtime):
    here=Path(__file__).resolve().parent
    runtime=runtime.resolve()
    path=runtime/'苏貔貅.pmx'
    model=pmx.load(str(path))
    pbr=runtime/'xiaokeai-pbr.json'
    material=json.loads(pbr.read_text('utf8'))
    files={path,pbr,runtime/'角色说明.txt',runtime/'底模原说明.txt'}
    files.update(Path(entry.path) for entry in model.textures)
    files.update(runtime/'textures'/('yuexiao-'+recipe['map']+'-finish.png') for recipe in material['finishes'] if recipe.get('map'))
    text=model.comment+'\n\n造型参考 yuhu 181 至 200。\n'
    text+='小可爱舞台导入本 ZIP，开启 PBR 材质。另将配套 VMD 导入动作列表即可切换参考站姿。\n'
    text+='187 正面用正面设定站姿，186 侧面用侧面设定站姿，185 背面用背面设定站姿。\n'
    text+='实模对照使用默认人物灯光预设，方向 -22、对比度 18、光色 #FFF4F2，关闭卡通着色与轮廓线。\n'
    text+='侧面构图约为正面向侧方旋转 56 度。196 发簪侧影可切换收鬓动作，198 眼部特写另附开眼与扬眉表情。\n底模出处与原说明随模型保存。\n'
    (runtime/'角色说明.txt').write_text(text,'utf-8-sig')
    output=here/'苏貔貅-PMX.zip'
    if material.get('meshLayers'):
        temp=output.with_suffix('.zip.tmp')
        with ZipFile(temp,'w',ZIP_DEFLATED,compresslevel=6) as archive:
            for item in sorted(files):
                archive.write(item,item.resolve().relative_to(runtime))
        temp.replace(output)
    else:
        # The illustration-fitting intermediate contains the old silhouette.
        # Restore and verify the shared fitting body before publishing its PMX.
        from restore_body import run
        del model
        with TemporaryDirectory(dir=runtime.parent,prefix='spx-body-') as tmp:
            run(runtime,Path(tmp),here)
    poses=[('正面设定站姿',''),('侧面设定站姿','ProfileStudy'),('背面设定站姿','RearStudy'),('眼部特写表情','EyeStudy'),('发簪侧影收鬓','TempleStudy')]
    with ZipFile(here/'设定站姿VMD.zip','w',ZIP_DEFLATED) as archive:
        for caption,key in poses:
            file=here/(caption+'.vmd');motion(file,key);archive.write(file,file.name)
    print(len(files),'runtime files;',len(poses),'poses')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('runtime',type=Path)
    package(parser.parse_args().runtime)
