"""Encode only verified local PMX frames. No audio or external media inputs."""
from pathlib import Path
import json,subprocess as sp,sys,time,hashlib
HERE=Path(__file__).resolve().parent
WD=HERE.parent/'out/v15'
LIB=HERE.parents[1]/'artifacts/热门舞蹈复现-15'
def export(k):
    d=WD/'renders'/('polish3' if k==3 else 'render'+str(k))
    src=WD/'clips'/f'{k}.vmd'
    f=json.loads((d/'facts.json').read_bytes())
    assert f['hash']==hashlib.sha256(src.read_bytes()).hexdigest()
    count=f['job']['stop']
    assert len(f['trace'])==count+1
    dest=LIB/'审片素材'/f'{k:03d}.mp4'
    dest.parent.mkdir(parents=True,exist_ok=True)
    work=WD/f'silent{k}.mp4'
    cmd=['ffmpeg','-v','error','-nostdin','-y','-threads','3','-framerate','30','-i',str(d/'frame%d.jpg'),'-an','-frames:v',str(count),'-vf','scale=out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-threads','5','-crf','14','-g','15','-movflags','+faststart',str(work)]
    sp.run(cmd,check=True)
    stream,=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(work)]))['streams']
    assert (stream['codec_name'],stream['nb_frames'],stream['width'],stream['height'],stream['avg_frame_rate'])==('h264',str(count),800,800,'30/1')
    work.replace(dest)
    (WD/str(k)/'video.hash').write_text(f['hash'])
    print('video',k,dest.stat().st_size,count,stream['duration'],flush=True)
if __name__=='__main__':
    todo=list(map(int,sys.argv[1:])) or [1,2,3,4,5,6]
    until=time.monotonic()+1600
    while todo and time.monotonic()<until:
        for k in todo[:]:
            if (WD/'renders'/('polish3' if k==3 else f'render{k}')/'facts.json').is_file():
                export(k)
                todo.remove(k)
        if todo:time.sleep(2)
    if todo:raise RuntimeError(todo)
