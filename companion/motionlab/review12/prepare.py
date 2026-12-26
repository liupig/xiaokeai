"""Prepare only the new authored curves for the mannequin and compare them to stage captures."""
from pathlib import Path
import sys,struct,json,hashlib,subprocess as sp,shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'originals/revision12'))
from build12 import WORK, LIBRARY
SRC=WORK/'clips'
MEDIA=LIBRARY/'审片素材'
FILES=LIBRARY/'基础动作VMD'
load=lambda p: json.loads(p.read_bytes())
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def transform(row):
    i=row['slot']
    src=SRC/f'{i}.vmd'
    data=src.read_bytes()
    p=WORK/'renders'/f'final{i}'
    fact=load(p/'facts.json')
    assert hashlib.sha256(data).hexdigest()==fact['hash']==row['sha256']
    a=np.asarray(fact['trace']).reshape(row['frames']+1,-1,3)[:-1]
    assert np.isfinite(a).all() and len(a)==row['frames']
    hands=np.linalg.norm(a[:,[2,6,12,14,16,20,22],None,:]-a[:,None,[3,7,13,15,17,21,23],:],axis=-1)
    slip=np.max(np.linalg.norm(a[:,[4,5,10,11]]-a[0:1,[4,5,10,11]],axis=-1))
    wrist=np.max(np.linalg.norm(np.diff(a[:,2:4],axis=0),axis=-1))
    assert hands.min()>.015 and slip<.006 and wrist<.065,(i,hands.min(),slip,wrist)
    tracks=defaultdict(list)
    count=struct.unpack_from('<I',data,50)[0]
    for name,t,dx,dy,dz,x,y,z,w in struct.iter_unpack('<15sI3f4f48x16x',data[54:54+111*count]):
        key=name.split(b'\0')[0].decode('shift_jis')
        tracks[key].append([t,-x,-y,z,w])
        if key=='センター':
            tracks['offset'].append([t,dx*.08,dy*.08,-dz*.08])
    for k,keys in tracks.items():
        assert keys[0][0]==0 and keys[-1][0]==row['frames'] and np.allclose(keys[0][1:],keys[-1][1:],atol=1e-6)
    base=f"{row['id']:02} {row['name']}.vmd"
    dest=FILES if row['variant']==0 else FILES/row['edition']
    dest.mkdir(exist_ok=True)
    shutil.copyfile(src,dest/base)
    row.update(key=f'{i:03}',file=(dest/base).relative_to(LIBRARY).as_posix(),title=row['name']+' · '+row['edition'],hash=row['sha256'],group='动作底模',
               src=f'审片素材/b{i}.mp4',separationMM=round(hands.min()*1000,2),footMM=round(slip*1000,2),
               maxWristCM=round(wrist*100,2))
    return tracks

def encode(row):
    i=row['slot']
    out=LIBRARY/row['src']
    p=WORK/'renders'/f'final{i}'
    sp.run(['ffmpeg','-y','-loglevel','error','-framerate','30','-i',str(p/'frame%d.jpg'),
            '-frames:v',str(row['frames']),'-an','-vf','scale=out_range=tv,format=yuv420p','-c:v','libx264',
            '-crf','14','-preset','fast','-g','10','-threads','4','-movflags','+faststart',str(out)],check=True)
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(out)]))['streams'][0]
    assert int(stream['nb_frames'])==row['frames'] and stream['avg_frame_rate']=='30/1'

if __name__=='__main__':
    for path in (MEDIA,FILES):path.mkdir(parents=True,exist_ok=True)
    rows=[]
    for n,edition in enumerate(('标准版','换手版','舒缓版')):
        source=SRC if n==0 else WORK/f'variant{n}'
        for row in load(source/'index.json'):
            row.update(variant=n,edition=edition,slot=10*n+row['id'],clip=len(rows))
            rows.append(row)
    tracks=[dict(id=r['slot'],name=r['name']+' '+r['edition'],tracks=transform(r))for r in rows]
    save(WORK/'tracks.json',tracks)
    save(WORK/'approved.json',rows)
    for r in rows: print(r['name'],r['separationMM'],r['footMM'],r['maxWristCM'])
    if '--no-video' not in sys.argv:
        with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(encode,rows))
