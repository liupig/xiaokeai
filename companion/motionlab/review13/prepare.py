"""Package only motion authored in revision13 and stage renders matched by SHA256."""
from pathlib import Path
import base64, hashlib, json, shutil, struct, subprocess as sp, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.io.wavfile import read

HERE=Path(__file__).resolve().parent
LIB=HERE.parents[1]/'artifacts/原创短舞-13'
WORK=HERE.parent/'out/v13'
SRC=HERE.parent/'originals/revision13'
MEDIA=LIB/'审片素材'
AUDIO=LIB/'试听配乐'
VMD=LIB/'舞蹈VMD'

def load(p):return json.loads(p.read_bytes())
def save(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
def ff(*args):sp.run(['ffmpeg','-loglevel','error','-y',*map(str,args)],check=True)
def check(p,frames,channels=2):
    ff('-xerror','-i',p,'-f','null','-')
    tracks=load_streams(p)
    v,a=tracks
    assert int(v['nb_frames'])==frames and v['avg_frame_rate']=='30/1' and v['height']==768
    assert a['channels']==channels and abs(float(a['duration'])-frames/30)<.025

def load_streams(p):
    return json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(p)]))['streams']

def analyze(row,score):
    i=row['id']
    src=WORK/'clips'/f'{i}.vmd'
    raw=src.read_bytes()
    f=load(WORK/'renders'/f'final{i}'/'facts.json')
    assert hashlib.sha256(raw).hexdigest()==row['sha256']==f['hash']
    a=np.array(f['trace']).reshape(row['frames']+1,-1,3)[:-1]
    assert np.isfinite(a).all()
    t=(np.arange(len(a))-row['pickup'])*row['bpm']/1800
    def gap(l,r):
        d=np.linalg.norm(a[:,l,None,:]-a[:,None,r,:],axis=-1)
        return round(float(np.min(d))*1000,2)
    def fastest(ids):return round(float(np.linalg.norm(np.diff(a[:,ids],axis=0),axis=-1).max()*30),3)
    slips=[]
    free=np.zeros(len(t),dtype=int)
    for j,side in enumerate('RL'):
        prev=-1
        for at,d,foot,*_ in score['steps']+[[score['beats'],0,side]]:
            if foot!=side:continue
            free+=((t>at-d)&(t<at))
            plant=a[(t>=prev+.09)&(t<=at-d-.09)][:,[4+j,10+j]]
            if len(plant)>1:slips.append(np.linalg.norm(np.ptp(plant,axis=0),axis=1).max())
            prev=at
    assert free.max()<=1
    row.update(plantMM=round(float(max(slips))*1000,2),handGapMM=gap([2,6,12,14,16,20,22],[3,7,13,15,17,21,23]),
               shoeGapMM=gap([4,10],[5,11]),wristMps=fastest([2,3]),headMps=fastest([1]))
    assert row['plantMM']<4 and row['handGapMM']>20 and row['shoeGapMM']>70 and row['wristMps']<3.15
    assert a[:,10:12,1].min()>.020 and a[:,4:6,1].min()>.112
    fname=f"{i:02} {row['name']}"
    shutil.copyfile(src,VMD/(fname+'.vmd'))
    row.update(title=row['name'],group='短舞',key=f'{i:03}',hash=row['sha256'],file='舞蹈VMD/'+fname+'.vmd',
               src=f'审片素材/front{i}.mp4',alt=f'审片素材/side{i}.mp4',sound='试听配乐/'+fname+'.wav')
    tracks=defaultdict(list)
    count=struct.unpack_from('<I',raw,50)[0]
    for name,t,dx,dy,dz,x,y,z,w in struct.iter_unpack('<15sI3f4f64x',raw[54:54+111*count]):
        key=name.split(b'\0')[0].decode('shift_jis')
        tracks[key].append([t,-x,-y,z,w])
        if key=='センター':
            # The mannequin's pivot sits at the hips. The stage's is lower and 1.3 mm farther back.
            offset=np.array([dx,dy,-dz])*.08*11.9103/11.91
            shift=np.array([0,0,.001296])
            offset+=R.from_quat([-x,-y,z,w]).apply(shift)-shift
            tracks['offset'].append([t,*offset])
    for k,x in tracks.items():
        assert x[0][0]==0 and x[-1][0]==row['frames'] and np.allclose(x[0][1:],x[-1][1:],atol=1e-6),k
    print(row['name'],row['plantMM'],row['wristMps'],row['handGapMM'])
    return dict(id=i,name=row['name'],tracks=tracks)

def encode(row):
    i=row['id']
    p=WORK/'renders'/f'final{i}'
    wav=LIB/row['sound']
    source,tail=[(16,.26),(25,.39),(15,.26)][i-1]
    duration=row['frames']/30
    audio,=list((WORK/'sound').glob(f'music-{source}s-*.wav'))
    ff('-i',audio,'-af',f'atrim=end={duration},afade=t=in:d=0.006,afade=t=out:st={duration-tail}:d={tail}','-ar',48000,wav)
    sr,x=read(wav)
    assert sr==48000 and len(x)==row['frames']*1600 and np.max(np.abs(x))<32767 and np.max(np.abs(x[-1]))<10
    ff('-i',wav,'-c:a','libmp3lame','-q:a',2,wav.with_suffix('.mp3'))
    assert abs(float(load_streams(wav.with_suffix('.mp3'))[0]['duration'])-duration)<.065
    ff('-xerror','-i',wav.with_suffix('.mp3'),'-f','null','-')
    for k,stem in [('src','frame'),('alt','side')]:
        out=LIB/row[k]
        ff('-framerate',30,'-i',p/(stem+'%d.jpg'),'-i',wav,'-map','0:v','-map','1:a',
           '-vf','scale=out_range=tv,format=yuv420p','-c:v','libx264','-preset','fast','-crf',15,'-g',15,
           '-threads',4,'-c:a','aac','-b:a','224k','-movflags','+faststart',out)
        check(out,row['frames'])

if __name__=='__main__':
    for p in [MEDIA,VMD,AUDIO]:p.mkdir(exist_ok=True,parents=True)
    rows=load(WORK/'clips/index.json')
    book=load(SRC/'dances.json')
    tracks=[analyze(row,d) for row,d in zip(rows,book['dances'],strict=True)]
    save(WORK/'tracks.json',tracks)
    save(MEDIA/'片单.json',rows)
    if '--skip' not in sys.argv:
        if '--concert-only' not in sys.argv:
            with ThreadPoolExecutor(3) as pool:list(pool.map(encode,rows))
        concat=WORK/'concert.txt'
        concat.write_text(''.join("file '"+(LIB/r['src']).as_posix()+"'\n" for r in rows),encoding='utf8')
        # One video stream without generation loss. Concatenate PCM before AAC encoding.
        out=LIB/'三支短舞·正面连播.mp4'
        # Concat demuxer starts at the priming packet of AAC. Cancel that leading
        # offset when copying video and using the uncompressed soundtrack inputs.
        ff('-itsoffset',-1024/48000,'-f','concat','-safe',0,'-i',concat,*[a for r in rows for a in ('-i',LIB/r['sound'])],
           '-filter_complex','[1:a][2:a][3:a]concat=n=3:v=0:a=1[a]','-map','0:v','-map','[a]',
           '-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart',out)
        check(out,sum(row['frames'] for row in rows))
        assert all(abs(float(track['start_time']))<.002 for track in load_streams(out))
