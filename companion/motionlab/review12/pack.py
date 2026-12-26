"""Bundle a self-contained, offline motion authoring kit without reference clips."""
from pathlib import Path
import json, shutil, subprocess as sp, hashlib, sys, tempfile, zipfile
HERE=Path(__file__).resolve().parent
MOTION=HERE.parent/'originals'
WORK=HERE.parent/'out/v12'
LIB=HERE.parents[1]/'artifacts/动作参考底模-12'
EDIT=LIB/'编辑器'
EDIT.mkdir(exist_ok=True)
def read(path):return (MOTION/path).read_text(encoding='utf8')
def put(path,s): (EDIT/path).write_text(s,encoding='utf8')
# Retain the solver and shared serializer, omit the project's existing performances.
rig=read('rig.py').replace('from lower import lower_body','').replace('leg_solver=lower_body','leg_solver=None')
put('rig.py',rig)
put('scores.py',read('scores.py').split('SCORES = [')[0])
put('lower.py',read('lower.py').split('SITTING =')[0])
put('gestures.py','def clavicle(keys):'+read('gestures.py').split('def clavicle(keys):')[1])
support=read('revision06/support.py')
support=support[:support.index('        if i==117:')]+support[support.index('        hip=center+'):]
put('support.py',support)
compiler=read('revision12/build12.py')
compiler=compiler[:compiler.index('def main():')]
compiler=compiler[:compiler.index('sys.path[:0]')]+compiler[compiler.index('from scores import Score'):]
compiler=compiler[:compiler.index('WORK =')]+compiler[compiler.index('def recipe('):]
put('compiler.py',compiler)
shutil.copyfile(HERE/'generate_portable.py',EDIT/'生成动作.py')
shutil.copyfile(HERE/'说明.txt',LIB/'使用说明.txt')
files=[LIB/name for name in ('动作人台.glb','使用说明.txt','原舞16段取舍.txt','动作参数.json')]
files.extend(sorted((LIB/'基础动作VMD').rglob('*.vmd')))
files.extend(EDIT/name for name in ('rig.py','scores.py','lower.py','support.py','gestures.py','compiler.py','生成动作.py'))
assert len(files)==35
archive=LIB/'动作底模-12-可编辑.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for f in files:z.write(f,'动作底模-12/'+f.relative_to(LIB).as_posix())
with tempfile.TemporaryDirectory(dir=WORK) as test:
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(test)
    folder=Path(test)/'动作底模-12'
    manifest=json.loads((WORK/'approved.json').read_bytes())
    for variant,opts in enumerate([[],['--mirror'],['--tempo','0.88','--hold','12']]):
        sp.run([sys.executable,'编辑器/生成动作.py',*opts],cwd=folder,check=True,stdout=sp.DEVNULL)
        latest=max((folder/'新建动作').iterdir())
        for r in manifest:
            if r['variant']!=variant:continue
            assert hashlib.sha256((latest/f"{r['id']}.vmd").read_bytes()).hexdigest()==r['sha256']
            assert hashlib.sha256((folder/r['file']).read_bytes()).hexdigest()==r['sha256']
    sp.run([sys.executable,'编辑器/生成动作.py','--only','1','--mirror','--tempo','0.9','--hold','12'],cwd=folder,check=True,stdout=sp.DEVNULL)
    latest=max((folder/'新建动作').iterdir())
    assert len(list(latest.glob('*.vmd')))==1
print('Recreated all 24 VMDs exactly and tested one new variant from extracted kit',archive.stat().st_size)
