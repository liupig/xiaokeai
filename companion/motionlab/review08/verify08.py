"""Validate the review package, baseline and record isolation. Never writes live state."""
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from media08 import BASE, FILES, LIBRARY, WD, read, sources
from serve08 import room
ComparisonRoom = room.ScreeningRoom


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    new = read(FILES/'片单.json')
    previous = {r['key']:r for r in read(BASE/'审片素材/片单.json')}
    assert {r['key'] for r in new} == set(previous)
    assert len(new)==21 and len({item['hash'] for item in new})==21
    assert sum(item['floor'] for item in new)==4
    assert sum(item['small'] for item in new)==15
    total = 0
    with ZipFile(LIBRARY/'修订动作-08-21段.zip') as pack:
        assert pack.testzip() is None
        binary = {digest(pack.read(n)) for n in pack.namelist() if n.endswith('.vmd')}
        assert binary == {r['hash'] for r in new}
    for row in new:
        key = row['key']
        old = previous[key]
        assert row['at06']==old['at06'] and row['hash07']==old['hash']
        assert row['hash']!=old['hash'] and 0<row['peak']<row['frames']
        assert sources(row,old),key
        if row['small']:
            facts=read(WD/'renders'/('b-'+key)/'facts.json')
            frame=facts['frames'][str(row['peak'])]
            for side in ('右左' if row['id'] in (210,216) else row['afterSide'][-2]):
                x=frame[side+'手首'][19]
                assert x<0 if side=='右' else x>0
                assert frame[side+'人指先'][21]>frame[side+'親指先'][21], key
        probe = subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                                         'stream=nb_frames,r_frame_rate,width,height','-of','json',str(LIBRARY/row['src'])])
        info = json.loads(probe)['streams'][0]
        assert (info['width'],info['height'],int(info['nb_frames']),info['r_frame_rate'])==(1280,1280,row['frames'],'30/1')
        total += row['frames']
    test = dict(seen=True,flagged=True,note='仅测试',atSec=3.875,tags=['穿模'])
    with TemporaryDirectory() as tmp, ComparisonRoom(0,Path(tmp)) as server:
        patch = dict(entries={'124':test},current='124',format=room.FORMAT)
        server.apply(patch)
        assert server.load()['entries']['124']['note']==test['note']
        try:
            server.apply({**patch,'format':'xiaokeai-review-07'})
        except ValueError:
            pass
        else:
            raise AssertionError('Another edition should not be able to write here')
        assert server.record.parent == Path(tmp)
    default_dir = LIBRARY.parents[1]/'assets/motions/xiaokeai-original'
    baseline = WD.parent/'v6/review-test/default-before.txt'
    if baseline.exists():
        before = dict(line.rsplit(' ',1) for line in baseline.read_text('utf-8-sig').splitlines() if line.strip())
        after = {p.name:digest(p.read_bytes()).upper() for p in default_dir.iterdir() if p.is_file()}
        assert before == after
        print(len(before),'default files unchanged')
    print(len(new),'clips verified;',total,'frames,',round(total/30,2),'seconds')
    print('Previous 07 take hashes and original timestamps verified')


if __name__ == '__main__':
    main()
