from prepare import *
import tempfile, zipfile
if __name__=='__main__':
    edit=LIB/'编舞源码'
    edit.mkdir(exist_ok=True)
    for name in ['dance.py','dances.json']:shutil.copyfile(SRC/name,edit/name)
    rig=(SRC.parent/'rig.py').read_text(encoding='utf8').replace('from lower import lower_body','').replace('leg_solver=lower_body','leg_solver=None')
    (edit/'rig.py').write_text(rig,encoding='utf8')
    shutil.copyfile(HERE/'编舞说明.txt',LIB/'编舞说明.txt')
    rows=load(MEDIA/'片单.json')
    save(LIB/'实机检查.json',[{k:r[k] for k in ('id','name','bpm','beats','pickup','frames','sha256','plantMM','handGapMM','shoeGapMM','headMps','wristMps')} for r in rows])
    files=[(LIB/p,p)for p in ['编舞说明.txt','编舞人台.glb','实机检查.json']]
    files+=[(edit/p,p) for p in ['dance.py','dances.json','rig.py']]
    files+=[(LIB/r['file'],r['file']) for r in rows]
    archive=LIB/'原创短舞-13-可编辑.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path,name in files:z.write(path,'原创短舞-13/'+name)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(tmp)
        d=Path(tmp)/'原创短舞-13'
        with tempfile.TemporaryDirectory(dir=WORK) as standalone:
            for name in ['dance.py','dances.json','rig.py']:shutil.copyfile(d/name,Path(standalone)/name)
            sp.run([sys.executable,'dance.py','--out','rebuilt'],cwd=standalone,check=True)
            for r in rows:
                assert (d/r['file']).read_bytes()==(Path(standalone)/'rebuilt'/f"{r['id']}.vmd").read_bytes()
            sp.run([sys.executable,'dance.py','--only','3','--tempo','0.9'],cwd=standalone,check=True)
    print('All 3 files reproduced from independent source. Archive bytes',archive.stat().st_size)
