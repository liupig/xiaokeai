"""Verify the rendered VMD sources, review packs, limb motion and record isolation."""
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from media10 import BASE, WORK, WD, FILES, LIBRARY, read, sources
from audit10 import check, data
from serve10 import room
from build10 import read_tracks, time, rot


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def inspect_media(c):
    assert sources(c)
    path=LIBRARY/c['src']
    raw=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=nb_frames,r_frame_rate,width,height','-of','json',str(path)])
    info=json.loads(raw)['streams'][0]
    assert (info['width'],info['height'],int(info['nb_frames']),info['r_frame_rate'])==(1280,1280,c['frames'],'30/1')
    subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-threads','2','-i',str(path),'-f','null','-'],check=True)


def geometry(c):
    k=c['key']
    d,p,q=data('b-'+k)
    assert d['hash']==c['hash']
    assert read(WD/'renders'/('cb-'+k)/'facts.json')['job']['noHair']==c['back']
    if c['group']=='双手比心' and c['id'] not in (197,214):
        f=c['peak']
        for finger in ('人','中' if k=='209' else '親'):
            gap=np.linalg.norm(p['右'+finger+'指先'][f]-p['左'+finger+'指先'][f])
            assert gap<7,(k,finger,gap)
        if k=='209':
            assert max(np.degrees(q[s+'手首'].magnitude()).max()for s in '右左')<55
        if k=='211':
            for finger in ('人','親'):
                tip=finger+'指先'
                span=np.linalg.norm((p['右'+tip]-p['左'+tip])[43:81],axis=1)
                assert span.max()<7,(k,finger,span.max())
    if c['group']=='合掌':
        for finger in ('人','中'):
            tip=finger+'指先'
            x=(p['右'+tip]-p['左'+tip])[c['peak'],0]
            assert -14<x<0,(k,finger,x)
    if c['ver']=='09':
        # Only the supporting arm or the lead-in changes. Compare the hand
        # performing the accepted gesture in the original presentation frame.
        prev=read(WORK/'v9'/'build/index.json')
        assert next(r for r in prev if r['key']==k)['hash']==c['prior']
        _,before,_=data('a-'+k)
        f=BASE[k]['peak']
        sides=('右左' if k=='216' else BASE[k]['afterSide'][-2])
        for side in sides:
            for bone in ('手首','親指先','人指先','中指先'):
                assert np.linalg.norm(p[side+bone][f]-before[side+bone][f])<.2,(k,side,bone)


def archive(path,expected):
    with ZipFile(path)as z:
        assert z.testzip() is None
        rows=json.loads(z.read('动作索引.json'))
        assert len(rows)==len(expected) and set(r['key']for r in rows)==set(expected)
        assert len({r['file'] for r in rows})==len(rows)
        for r in rows:
            k=r['key']
            raw=z.read(r['file'])
            assert digest(raw)==r['hash']==expected[k]['hash']
            tracks,tail=read_tracks(raw)
            assert max(time(t[-1]) for t in tracks.values())==r['frames']
            if r['version']=='10':
                prior=(WORK/BASE[k]['path']).read_bytes()
                prev,old_end=read_tracks(prior)
                assert raw[:50]==prior[:50] and tail==old_end and tracks.keys()==prev.keys()
                for name,t in tracks.items():
                    if not name.startswith(('右','左')) or name[1:].startswith(('足','ひざ','つま先')):
                        assert t==prev[name],(k,name)
                    else:
                        assert abs(np.dot(rot(t[0]),rot(t[-1])))>0.99999,(k,name)
            else:
                assert r['hash']==BASE[k]['hash']


def main():
    clips=read(FILES/'片单.json')
    changed={r['key']:r for r in clips}
    assert len(changed)==55
    assert sum(c['back']for c in clips)==36
    assert sum(c['heart']for c in clips)==12
    assert all(r['hash']!=BASE[k]['hash']==r['prior'] for k,r in changed.items())
    for c in clips:
        geometry(c)
    archive(LIBRARY/'仅修订-55段.zip',changed)
    archive(LIBRARY/'原创动作全库-283段.zip',{**BASE,**changed})
    final=[]
    for k,original in BASE.items():
        new=changed.get(k)
        row=check(k,'b-' if new else 'scan-',(new or original)['hash'])
        row.update(title=original['title'],previous=original['hash'],reviewedVersion=original['ver'],
                   revision=new['group'] if new else None)
        assert row['rotation'][0]<15.3 and row['ankle'][0]<52,(k,row)
        final.append(row)
    (FILES/'全库检查.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf8')
    default=LIBRARY.parents[1]/'assets/motions/xiaokeai-original'
    before=dict(line.rsplit(' ',1)for line in (WORK/'v6/review-test/default-before.txt').read_text('utf-8-sig').splitlines()if line.strip())
    after={p.name:digest(p.read_bytes()).upper()for p in default.iterdir()if p.is_file()}
    assert before==after
    with TemporaryDirectory()as tmp,room.ScreeningRoom(0,Path(tmp))as server:
        assert server.load()['current']=='080'
        patch=dict(format=room.FORMAT,current='080',entries={'080':dict(flagged=True,seen=True,note='test',tags=[],atSec=1.7)})
        server.apply(patch)
        assert server.load()['entries']['080']['note']=='test'
        for prev in ('06','07','08','09'):
            try:
                server.apply({**patch,'format':'xiaokeai-review-'+prev})
            except ValueError:
                continue
            raise AssertionError(prev)
    print('reviewed',len(final),'takes',sum(r['frames']+1 for r in final),'samples. Preserved',len(before),'default files',flush=True)
    with ThreadPoolExecutor(max_workers=4)as pool:
        list(pool.map(inspect_media,clips))
    print('all',len(clips),'synchronized comparisons decoded')


if __name__=='__main__':
    main()
