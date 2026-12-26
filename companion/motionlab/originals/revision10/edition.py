"""Read each take from its most recent review pack. No active motion paths."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'out'


def baseline():
    clips={}
    for n,name in [(6,'原创日常动作库-06'),(8,'手势与盘腿复审-08'),(9,'指尖和脚踝复审-09')]:
        book=ROOT.parent/'artifacts'/name/'审片素材/片单.json'
        for row in json.loads(book.read_bytes()):
            clips[row['key']]=dict(row,ver=f'{n:02d}')
    files=json.loads((WORK/'v6/pack/manifest.json').read_bytes())['motions']
    assert len(clips)==283
    for k,c in clips.items():
        base=Path('v'+str(int(c['ver'])))
        if c['ver']!='06':
            base=base/'build'
        path=base/('seated' if k.startswith('S') else 'pack')/files[c['id']-1]['file']
        assert (WORK/path).resolve().is_relative_to(WORK.resolve())
        assert hashlib.sha256((WORK/path).read_bytes()).hexdigest()==c['hash'],k
        c['path']=str(path)
    return clips
