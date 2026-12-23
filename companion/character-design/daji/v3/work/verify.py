import bpy,sys,json,pickle
from pathlib import Path
root=Path(__file__).resolve().parents[1]
results={}
for file in ('01-Daji-clay','Daji','Daji-sunset'):
 bpy.ops.wm.open_mainfile(filepath=str(root/(file+'.blend')),load_ui=False)
 scene=bpy.context.scene
 mesh=[o for o in scene.objects if o.type=='MESH']
 rig=next(o for o in scene.objects if o.type=='ARMATURE')
 imgs=[i for i in bpy.data.images if i.type=='IMAGE']
 missing=[i.name for i in imgs if not (i.packed_file or Path(bpy.path.abspath(i.filepath)).is_file())]
 keys={k.name for o in mesh if o.data.shape_keys for k in o.data.shape_keys.key_blocks}
 invalid=[o.name for o in mesh if o.find_armature()!=rig]
 assert 'まばたき' in keys and 'あ' in keys
 assert not missing and not invalid,(missing,invalid)
 results[file]=dict(objects=len(mesh),vertices=sum(len(o.data.vertices) for o in mesh),triangles=sum(len(o.data.polygons) for o in mesh),rig=len(rig.data.bones),shapes=sorted(keys),materials=len(bpy.data.materials),packed=[i.name for i in imgs if i.packed_file],missing=missing,unbound=invalid)
 if file=='Daji':assert results[file]['vertices']==sum(len(row[2]) for row in pickle.load(open(root/'work/look.dat','rb'))[0])
 if file=='Daji-sunset':assert 'Sea breeze' in keys
(root/'review/check-blender.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
