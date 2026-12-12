"""Read just the delivery mesh channels used to check the portrait."""
from pathlib import Path
import runpy,tempfile,zipfile,numpy as np
root=Path(__file__).resolve().parent
work=root.parent/'work/tmp'
parser=runpy.run_path(str(root.parents[2]/'tools/mmd_tools/core/pmx/__init__.py'))
with zipfile.ZipFile(root.parents[1]/'qingyi/小可爱.zip') as archive,tempfile.TemporaryDirectory(dir=work) as scratch:
    path=Path(scratch)/'source.pmx';path.write_bytes(archive.read('小可爱.pmx'))
    pmx=parser['load'](str(path))
v=np.array([k.co for k in pmx.vertices])
offset=0;out={}
for m in pmx.materials:
    n=m.vertex_count//3
    if m.name.startswith(('Face_','Face+','Eye_')):
        f=np.asarray(pmx.faces[offset:offset+n]);out[m.name]=v[f][:,:,[0,2,1]]*.08
    offset+=n
np.savez_compressed(work/'v8-release.npz',**out)
print('Release head:',len(out),'materials;',sum(len(a) for a in out.values()),'triangles')
