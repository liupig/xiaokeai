"""Short marked-take comparison reel. Uses the verified, synchronised review renders."""
from media08 import WD, LIBRARY, FILES, read, sources, BASE
import subprocess as sp

SCENES = [
    ('083', 31, 85, '画面左侧送心，角色用右手'),
    ('084', 40, 89, '画面右侧送心，角色用左手'),
    ('081', 13, 66, '食指在前、拇指在后，三指向掌心收拢'),
    ('124', 26, 195, '膝盖抬起，一脚内收，另一脚自然落在身前'),
    ('S124', 110, 211, '手从膝盖内侧抬起，挥手后回到小腿旁'),
    ('215', 44, 114, '双手在胸前合拢，拇指相接')
]


def stamp(k):
    t=(100*k+15)//30
    return f'{t//360000}:{t//6000%60:02}:{t//100%60:02}.{t%100:02}'


def main():
    new = {r['key']:r for r in read(FILES/'片单.json')}
    old = {r['key']:r for r in read(BASE/'审片素材/片单.json')}
    ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1340
PlayResY: 802
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: H,Microsoft YaHei,35,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
Style: L,Microsoft YaHei,24,&H00E9D9CD,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
Style: R,Microsoft YaHei,24,&H00E4F491,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
Style: N,Microsoft YaHei,27,&H00F9F6F2,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    start = 0
    frames = []
    for key, a, b, caption in SCENES:
        dirs = sources(new[key], old[key])
        assert dirs, key
        hold = 156 if key=='S124' else new[key]['peak']
        section = list(range(a, hold))+[hold]*28+list(range(hold+1, b))
        end = start + len(section)
        for f in section:
            folders = dirs[:2] if key=='S199' and f>145 else dirs[2:]
            frames.extend(folder/f'frame{f}.jpg' for folder in folders)
        for style, x, y, text in [('H',670,30,key+'   '+new[key]['title']),('L',344,70,'07   上次试播'),
                                  ('R',996,70,'08   本次修订'),('N',670,767,caption)]:
            ass += f'Dialogue: 0,{stamp(start)},{stamp(end)},{style},,0,0,0,,{{\\pos({x},{y})}}{text}\n'
        start = end
    (WD/'compare.ass').write_text(ass,encoding='utf-8-sig')
    args = ['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','60','-vcodec','mjpeg','-i','pipe:0',
            '-vf','tile=2x1:padding=12:color=0x162036,pad=1340:802:24:92:color=0x162036,ass=compare.ass,format=yuv420p',
            '-c:v','libx264','-crf','16','-preset','veryfast','-threads','6','-movflags','+faststart',
            str(LIBRARY/'手势与坐姿对照-08.mp4')]
    with sp.Popen(args,cwd=WD,stdin=sp.PIPE) as process:
        for frame in frames:
            process.stdin.write(frame.read_bytes())
        process.stdin.close()
        assert process.wait()==0
    print(start,'frames')


if __name__=='__main__':
    main()
