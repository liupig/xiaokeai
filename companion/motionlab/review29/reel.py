"""Make a silent front/side reel from the verified stage playback, 30 fps."""
from studio29 import *
from PIL import Image,ImageFont,ImageDraw
def reel():
    ART.mkdir(parents=True,exist_ok=True)
    cmd=['ffmpeg','-y','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','-','-an','-c:v','libx264','-threads','5','-crf','16','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(WORK/'preview.mp4')]
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',25);small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for j,k in enumerate(keys):
            path=WORK/f'renders/v{j+1}'
            assert read(path/'facts.json')['hash']==sha(clip(k))
            stage=Image.new('RGB',(1280,720),'#f5f6fa')
            draw=ImageDraw.Draw(stage)
            label=('并膝交叠坐' if k.endswith('124') else '侧坐看云')+(' · 挥手' if k.startswith('S') else '')
            draw.text((30,19),k+'    '+label,fill='#253151',font=font)
            draw.text((1240,39),'日常动作    /    V29       '+str(j+1)+'  /  4',anchor='rm',fill='#5352bd',font=small)
            draw.rectangle((0,708,1280,720),fill='#dbdcef')
            for f in range(catalog[k]['frames']):
                for i,prefix in enumerate(['frame','side']):
                    source=Image.open(path/f'{prefix}{f}.jpg')
                    u=max(0.,min(1.,(min(f,catalog[k]['frames']-f)-15)/52))
                    blend=u*u*(3-2*u)
                    # Keep the feet in view, and leave lateral space for the tail.
                    span=640-blend*(146 if i else 258)
                    cx=320+((64 if k.endswith('264') else 54) if i else 0)*blend
                    crop=(cx-span/2,640-span,cx+span/2,640)
                    stage.paste(source.resize((640,640),Image.Resampling.LANCZOS,box=crop),(i*640,68))
                    x=i*640+20
                    draw.rounded_rectangle((x,85,x+70,122),radius=6,fill='#f6f9ff')
                    draw.text((x+35,102),['正面','侧面'][i],anchor='mm',fill='#343d62',font=small)
                draw.rectangle((638,68,641,708),fill='#f5f6fa')
                draw.rectangle((0,708,round(1280*(f+1)/catalog[k]['frames']),720),fill='#6968d7')
                enc.stdin.write(stage.tobytes())
            print(k,'rendered',flush=True)
        enc.stdin.close()
        assert enc.wait()==0
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(WORK/'preview.mp4')]))
    assert len(info['streams'])==1 and int(info['streams'][0]['nb_frames'])==sum(catalog[k]['frames'] for k in keys)
    shutil.copyfile(WORK/'preview.mp4',ART/'坐姿正侧面-29.mp4')
if __name__=='__main__':reel()
