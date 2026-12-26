"""Render the exact same 30 fps frame on both sides. No source audio or video."""
from bones import *
import subprocess as sp, time
def make():
    dirs=[WD/'renders'/tag for tag in ('library','matched')]
    deadline=time.monotonic()+360
    while not all((d/'facts.json').is_file() for d in dirs):
        if time.monotonic()>deadline:raise TimeoutError('stage export')
        time.sleep(2)
    records=[json.loads((d/'facts.json').read_bytes()) for d in dirs]
    assert records[0]['hash']==hashlib.sha256((HERE.parents[1]/'assets/motions/gokuraku-jodo.vmd').read_bytes()).hexdigest()
    assert records[1]['hash']==hashlib.sha256((WD/'clips/9.vmd').read_bytes()).hexdigest()
    for k in ('lens','stepSize','stop','at','lead','settle'):
        assert records[0]['job'][k]==records[1]['job'][k]
    for folder in dirs:
        assert len(list(folder.glob('frame*.jpg')))==6542
    out=LIB/'极乐净土·同步对比.mp4'
    args=['ffmpeg','-y','-loglevel','error','-nostdin']
    for d in dirs:args+=['-threads','2','-framerate','30','-i',str(d/'frame%d.jpg')]
    filt="[0:v][1:v]hstack=inputs=2,drawbox=x=799:y=0:w=2:h=800:color=white@0.86:t=fill"
    for offset,title,color in ((0,'默认库 · 单人版','0x243552'),(800,'新版 · 对齐后','0x41439b')):
        filt+=f",drawtext=fontfile=msyhbd.ttc:text='{title}':x={offset+34}:y=32:fontsize=25:fontcolor={color}"
        filt+=f",drawtext=fontfile=msyh.ttc:text='极乐净土':x={offset+35}:y=71:fontsize=18:fontcolor=0x586682"
    filt+=",format=yuv420p[v]"
    args+=['-filter_complex',filt,'-map','[v]','-an','-frames:v','6542','-movflags','+faststart']
    fontdir=Path('C:/Windows/Fonts')
    try:
        sp.run(args+['-c:v','h264_nvenc','-preset','p4','-cq','17','-b:v','0',str(out)],check=True,cwd=fontdir)
    except sp.CalledProcessError:
        sp.run(args+['-c:v','libx264','-preset','veryfast','-threads','7','-crf','17',str(out)],check=True,cwd=fontdir)
    s=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,nb_frames,duration,r_frame_rate,width,height','-of','json',str(out)]))['streams']
    assert len(s)==1 and s[0]['codec_type']=='video' and int(s[0]['nb_frames'])==6542
    print(s,flush=True)
if __name__=='__main__':make()
