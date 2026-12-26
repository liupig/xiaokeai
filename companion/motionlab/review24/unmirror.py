"""Normalize a single horizontally reversed tutorial once, before both trackers."""
from pathlib import Path
import subprocess as sp,json
wd=Path(__file__).resolve().parent.parent/'out'
key='BV1v7411M76w'
src=wd/'v23/ref'/(key+'.mp4')
dst=wd/'v24/ref'/src.name
assert json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type','-of','json',str(src)]))['streams']==[{'codec_type':'video'}]
args=['ffmpeg','-loglevel','error','-y','-threads','2','-i',str(src),'-map','0:v:0','-an','-vf','hflip','-fps_mode','passthrough','-pix_fmt','yuv420p']
if sp.call(args+['-c:v','h264_nvenc','-preset','p3','-cq','19',str(dst)]):
 sp.run(args+['-c:v','libx264','-threads','3','-preset','fast','-crf','18',str(dst)],check=True)
meta=json.loads(src.with_suffix('.json').read_bytes())
meta['normalized']='unmirrored once before inference'
dst.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf8')
