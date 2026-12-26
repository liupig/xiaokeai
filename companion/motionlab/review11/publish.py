"""Assemble the local VMD references, matching previews, and a two-angle reel."""
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import shutil
import subprocess as sp
import sys
from extract import HERE, ROOT, WORK, LIBRARY

MEDIA = LIBRARY / '审片素材'
REFS = LIBRARY / '参考片段VMD'
REEL = LIBRARY / '舞蹈取样·双视角连播.mp4'
READ = lambda path: json.loads(path.read_bytes())
SAVE = lambda path, obj: path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')
DIGEST = lambda file: hashlib.sha256(file.read_bytes()).hexdigest()


def encode(task):
    row, view = task
    src = WORK/'renders'/(view+row['key'])
    file = MEDIA/(view+row['key']+'.mp4')
    fact = READ(src/'facts.json')
    if fact['hash'] != row['hash'] or len(fact['trace']) != row['frames']+1:
        raise ValueError('Mismatched render '+str(src))
    sp.run(['ffmpeg','-nostdin','-loglevel','error','-y','-framerate','30','-i',str(src/'frame%d.jpg'),
            '-frames:v',str(row['frames']),'-an','-vf','scale=out_range=tv,format=yuv420p',
            '-c:v','libx264','-preset','fast','-crf','15','-threads','4','-g','15','-movflags','+faststart',str(file)],check=True)
    verify(file, row['frames'])


def verify(file, count):
    # Decode, including all frames after any keyframe, before publishing.
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(file),'-f','null','-'], check=True)
    stream = json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-show_streams',
                        '-select_streams','v:0',str(file)]))['streams'][0]
    assert int(stream['nb_frames']) == count and stream['avg_frame_rate'] == '30/1'


def time(f):
    t = (100*f+15)//30
    return f'{t//360000}:{t//6000%60:02}:{t//100%60:02}.{t%100:02}'


def reel(rows):
    subtitle = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 752
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T,Microsoft YaHei,31,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
Style: S,Microsoft YaHei,23,&H00E3EB9A,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,6,0,0,0,1
Style: N,Microsoft YaHei,25,&H00F4EFEB,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    start = 0
    for n, row in enumerate(rows, 1):
        end = start + row['frames']
        for sty, x, y, label in [
                ('T',32,29,f"{n:02}    {row['title']}"),
                ('S',1248,29,f"{row['group']}    /    原舞参考    {n:02} · {len(rows)}"),
                ('N',640,724,row['detail'])]:
            subtitle += f'Dialogue: 0,{time(start)},{time(end)},{sty},,0,0,0,,{{\\pos({x},{y})}}{label}\n'
        start = end
    (WORK/'dance.ass').write_text(subtitle, encoding='utf-8-sig')
    inputs = []
    for view in ['v','s']:
        fn = WORK/(view+'.txt')
        fn.write_text(''.join(f"file '{(MEDIA/(view+r['key']+'.mp4')).as_posix()}'\n" for r in rows),encoding='utf8')
        inputs.extend(['-f','concat','-safe','0','-i',fn.name])
    sp.run(['ffmpeg','-nostdin','-y','-loglevel','error',*inputs,'-filter_complex',
            '[0:v]setpts=N/30/TB[a];[1:v]setpts=N/30/TB[b];[a][b]hstack,pad=1280:752:0:56:0x192239,drawbox=x=639:y=56:w=2:h=640:c=0xbfc8d7:t=fill,ass=dance.ass',
            '-an','-r','30','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',str(REEL)], cwd=WORK, check=True)
    verify(REEL, start)


def webpage(rows):
    thumbs = {}
    for row in rows:
        key = row['key']
        src = WORK/'renders'/('v'+key)/('frame%d.jpg'%row['peak'])
        jpg = sp.check_output(['ffmpeg','-v','error','-i',str(src),'-vf','crop=476:476:82:0,scale=144:144',
                               '-frames:v','1','-q:v','3','-f','mjpeg','-'])
        thumbs[key] = 'data:image/jpeg;base64,'+b64encode(jpg).decode()
    pack = json.dumps(dict(rows=rows, thumbs=thumbs), ensure_ascii=False).replace('</','<\\/')
    page = (HERE/'index.html').read_text(encoding='utf8').replace('__CATALOG__', pack)
    (LIBRARY/'动作审片.html').write_text(page,encoding='utf8')


def main():
    MEDIA.mkdir(exist_ok=True, parents=True)
    REFS.mkdir(exist_ok=True, parents=True)
    rows = READ(WORK/'cuts.json')
    for n, row in enumerate(rows, 1):
        key = row['key']
        src = WORK/'clips'/(key+'.vmd')
        assert DIGEST(src) == row['hash'] and DIGEST(ROOT/'assets'/row['path']) == row['sourceHash']
        file = REFS/f"{n:02} {row['title']}.vmd"
        shutil.copyfile(src, file)
        row.update(number=n, src='审片素材/v'+key+'.mp4', alt='审片素材/s'+key+'.mp4',
                   file=file.relative_to(LIBRARY).as_posix(), fps=30, endExclusive=row['start']+row['frames'],
                   type='原舞截取 · 本地动作参考')
    SAVE(MEDIA/'片单.json',rows)
    if '--html' not in sys.argv:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(encode, [(r, v) for r in rows for v in ['v','s']]))
        reel(rows)
        print('Decoded and verified all previews and reel', flush=True)
    if (HERE/'index.html').exists():
        webpage(rows)
    shutil.copyfile(HERE/'说明.txt', LIBRARY/'说明.txt')
    print(LIBRARY)


if __name__ == '__main__':
    main()
