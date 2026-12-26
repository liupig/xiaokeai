from bones import *
import time, subprocess as sp
dest=LIB/'正面实录'
dest.mkdir(exist_ok=True,parents=True)
for k in [7,2,14]:
    d=WD/'renders'/f'full{k}'
    c=catalog[k-1]
    for i in range(300):
        if (d/'facts.json').is_file():break
        time.sleep(2)
    f=json.loads((d/'facts.json').read_bytes())
    assert f['hash']==hashlib.sha256((WD/'clips'/f'{k}.vmd').read_bytes()).hexdigest()
    dst=dest/f"{k:02d}·{c['title']}.mp4"
    sp.run(['ffmpeg','-nostdin','-loglevel','error','-y','-framerate','30','-i',str(d/'frame%d.jpg'),'-an','-frames:v',str(c['frames']),'-vf','scale=out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-threads','4','-crf','14','-movflags','+faststart',str(dst)],check=True)
    stream,=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(dst)]))['streams']
    assert int(stream['nb_frames'])==c['frames'] and stream['codec_type']=='video'
    print(k,dst,flush=True)
