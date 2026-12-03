"""Bundle the runtime model and only its referenced images, with the donor credits."""
import importlib.util
import argparse
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--model',type=Path,default=root/'model')
parser.add_argument('--archive',type=Path,default=root/'深蓝鲸女仆-PMX.zip')
args = parser.parse_args()
model = args.model.resolve()
spec = importlib.util.spec_from_file_location('pmx',root.parents[2]/'tools/mmd_tools/core/pmx/__init__.py')
pmx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pmx)
main = model / '深蓝鲸女仆.pmx'
files = {main, *(Path(tex.path) for tex in pmx.load(str(main)).textures)}
files.update(model / f for f in ['Readme.txt','xiaokeai-pbr.json','preview-pose.json'])
profile = json.loads((model / 'xiaokeai-pbr.json').read_text(encoding='utf8'))
files.add(model / profile['strandGroom'])
maps = {finish['map'] for finish in profile['finishes'] if finish.get('map')}
maps.update(profile.get('skinZones', {}).values())
files.update(model / 'textures' / f'yuexiao-{name}-finish.png' for name in maps)
archive = args.archive.resolve()
temporary = archive.with_suffix('.tmp')
with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for file in sorted(files):
        z.write(file,file.relative_to(model))
temporary.replace(archive)
print(len(files), archive.stat().st_size)
