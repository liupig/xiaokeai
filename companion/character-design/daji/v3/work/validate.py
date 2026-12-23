from pathlib import Path
import hashlib, json
from PIL import Image
root=Path(__file__).resolve().parents[1];rev=root/'review';out=root/'验收对照'
parse=lambda n:json.loads((rev/n).read_text('utf-8-sig'))
pm=parse('check-runtime.json');bl=parse('check-blender.json');au=parse('audit.json')
assert pm['installedMatches'] and pm['invalidVertices']==0
assert bl['Daji']['vertices']==pm['vertices'] and bl['Daji']['triangles']==pm['faces']
assert all(not s['missing'] and not s['unbound'] for s in bl.values())
assert not au['missing'] and not au['unmatched_finish_slots']
assert 'lagoon.png' in bl['Daji-sunset']['packed']
assert len(pm['morphs'])==13
assert Image.open(rev/'Daji-sunset.png').size==(1536,2304)
for n in range(1,51):assert len(list(out.glob('%02d-*.jpg'%n)))==1,n
for p in list(out.glob('*.jpg'))+list(rev.glob('*.png'))+list(rev.glob('*.jpg')):
 with Image.open(p) as im:im.verify()
s=(rev/'stage.log').read_text('utf8')
assert f"255, {pm['vertices']}, 25, 30" in s and 'validation' in s and s.split('validation')[-1].count('true')>=3
assert all((rev/('stage-'+k+'.png')).is_file() for k in 'front side face toon blink pose physics settled idle nod shake wave reload'.split())
hashes={}
for n in ['review/Daji-face-match.jpg','review/Daji-body-match.jpg','review/contours.json','review/orbit.json','Daji.blend','Daji-sunset.blend','01-Daji-clay.blend','Daji-PMX.zip','runtime/Daji.pmx','review/Daji-sunset.png','review/Daji-turnaround.jpg','review/Daji-match.jpg']:
 hashes[n]=hashlib.sha256((root/n).read_bytes()).hexdigest()
assert hashes['Daji-PMX.zip']==pm['archiveSHA256'] and hashes['runtime/Daji.pmx']==pm['modelSHA256']
summary=dict(sha256=hashes,plates=len(list(out.glob('*.jpg'))),vertices=pm['vertices'],triangles=pm['faces'],materials=pm['materials'],blenderFiles=list(bl),testedStageMorphs=13,usage='local only',visualParityVerified=False)
(rev/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
print(summary)
