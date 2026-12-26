from pathlib import Path
import json,subprocess as sp,hashlib
wd=Path(__file__).resolve().parents[1]/'out/v19'
lib=wd.parents[2]/'artifacts/热门舞蹈成片-19'
cat=json.loads((lib/'审片素材/片单.json').read_bytes())
font=Path('C:/Windows/Fonts')
parts=[]
for c in cat:
    k=c['id']
    d=wd/'renders'/f'cut{k}'
    assert json.loads((d/'facts.json').read_bytes())['hash']==c['hash']
    dest=wd/f'scene{k}.mp4'
    labels=[
      f"drawtext=fontfile=segoeuib.ttf:text='{c['title']}':x=34:y=37:fontsize=32:fontcolor=0x182747",
      f"drawtext=fontfile=segoeui.ttf:text='{c['artist']}':x=36:y=82:fontsize=20:fontcolor=0x475779",
      f"drawtext=fontfile=segoeuib.ttf:text='0{k}   /   04':x=w-tw-34:y=42:fontsize=17:fontcolor=0x475779",
      "drawbox=x=0:y=h-4:w=iw:h=4:color=0x505375:t=fill".replace('y=h-4','y=ih-4'),
      "drawbox=x=0:y=ih-4:w=iw*"+str(k/4)+":h=4:color=0x8ddafa:t=fill"]
    sp.run(['ffmpeg','-v','error','-y','-framerate','30','-i',str(d/'frame%d.jpg'),'-an','-frames:v','270','-vf',','.join(labels),'-pix_fmt','yuv420p','-c:v','libx264','-preset','fast','-crf','16',str(dest)],check=True,cwd=font)
    parts.append(dest)
(wd/'sequence.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts))
sp.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(wd/'sequence.txt'),'-an','-c:v','copy','-movflags','+faststart',str(lib/'四支热舞·36秒预览.mp4')],check=True)
sp.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height,nb_frames,duration','-of','json',str(lib/'四支热舞·36秒预览.mp4')])
