from common import *
import json,hashlib,zipfile,collections
archive=root/'Daji-PMX.zip'
asset=Path((work/'asset.txt').read_text('utf8'))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for n in z.namelist():
  assert z.read(n)==(out/n).read_bytes()
  if n!='Readme.txt':assert z.read(n)==(asset.parent/n).read_bytes()
pm=pmx.load(str(asset))
bad=[]
for j,v in enumerate(pm.vertices):
 if not all(0<=i<len(pm.bones) for i in v.weight.bones) or not all(map(np.isfinite,v.co+v.normal+v.uv)):bad.append(j)
assert not bad
assert len(pm.vertices)==sum(len(row[2]) for row in load('look.dat')[0]) and len(pm.morphs)==14 and '口閉じ' in {a.name for a in pm.morphs}
assert all(b.parent<len(pm.bones) for b in pm.bones)
assert all(0<=v.index<len(pm.vertices) for mo in pm.morphs for v in mo.offsets)
r=dict(archiveSHA256=hashlib.sha256(archive.read_bytes()).hexdigest(),modelSHA256=hashlib.sha256(asset.read_bytes()).hexdigest(),installedMatches=True,vertices=len(pm.vertices),faces=len(pm.faces),bones=len(pm.bones),rigidBodies=len(pm.rigids),joints=len(pm.joints),morphs={mo.name:len(mo.offsets) for mo in pm.morphs},materials=len(pm.materials),invalidVertices=len(bad))
print(r);(rev/'check-runtime.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
