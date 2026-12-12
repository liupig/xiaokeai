"""Apply the same fit as the Blender exporter to a released model without re-exporting geometry."""
from pathlib import Path
import importlib.util,json,struct,sys,zipfile

here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'web'))
from hair_contacts import fit_hair_contacts
spec=importlib.util.spec_from_file_location('pmx',root.parents[1]/'tools/mmd_tools/core/pmx/__init__.py')
P=importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)
with zipfile.ZipFile(next((root/'v32').glob('*.zip'))) as old:
    runtime=here/'runtime'
    old.extractall(runtime)
pmx,=runtime.glob('*.pmx')
model=P.load(str(pmx))
raw=pmx.read_bytes()
encoding=('utf-16le','utf8')[raw[9]]
bonefmt={1:'b',2:'h',4:'i'}[raw[14]]
def string(s):
    s=s.encode(encoding)
    return struct.pack('<i',len(s))+s
def serialize(rigids):
    data=[struct.pack('<i',len(rigids))]
    for r in rigids:
        data.extend([string(r.name),string(r.name_e),
                     struct.pack('<'+bonefmt+'BHB14fB',r.bone,r.collision_group_number,r.collision_group_mask,r.type,
                                 *r.size,*r.location,*r.rotation,r.mass,r.velocity_attenuation,r.rotation_attenuation,
                                 r.bounce,r.friction,r.mode)])
    return b''.join(data)
before=serialize(model.rigids)
assert raw.count(before)==1
fit_hair_contacts(P,model)
assert len(model.rigids)<128
pmx.write_bytes(raw.replace(before,serialize(model.rigids),1))
manifest=runtime/'xiaokeai-pbr.json'
p=json.loads(manifest.read_text('utf8'))
p['strandPhysics']['surfaceContact']=True
manifest.write_text(json.dumps(p,ensure_ascii=False),encoding='utf8')
print('Rigid bodies:',len(model.rigids),'joints:',len(model.joints),flush=True)
