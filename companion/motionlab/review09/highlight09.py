"""Short marked-take comparison reel. Uses the verified, synchronised review renders."""
from media09 import WD, LIBRARY, FILES, read, sources, BASE
import subprocess as sp

# In/out, hold, source pair, slowdown factor, label
SCENES = [
    ('264', 30, 82, 69, 2, 2, '半速看收脚。右边的鞋尖顺着小腿斜向落地，脚踝保持原来的宽度'),
    ('264', 213, 278, 236, 2, 2, '半速看起身。脚踝展开后，鞋底逐渐放平'),
    ('124', 27, 101, 92, 0, 1, '全景看坐下时两只脚的落点'),
    ('083', 33, 83, 57, 2, 1, '手指交叉的位置下移，两个指尖都露出来'),
    ('084', 41, 91, 62, 2, 1, '换另一只手，看拇指和食指的前后关系'),
    ('210', 22, 100, 62, 0, 1, '双手靠近脸颊，指尖停在发饰下方')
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
    for key, a, b, hold, view, slow, caption in SCENES:
        dirs = sources(new[key], old[key])
        assert dirs, key
        section = [f for f in range(a,b) for _ in range(23 if f==hold else slow)]
        end = start + len(section)
        for f in section:
            folders = dirs[view:view+2]
            frames.extend(folder/f'frame{f}.jpg' for folder in folders)
        for style, x, y, text in [('H',670,30,key+'   '+new[key]['title']),('L',344,70,'08   上次试播'),
                                  ('R',996,70,'09   本次修订'),('N',670,767,caption)]:
            ass += f'Dialogue: 0,{stamp(start)},{stamp(end)},{style},,0,0,0,,{{\\pos({x},{y})}}{text}\n'
        start = end
    (WD/'compare.ass').write_text(ass,encoding='utf-8-sig')
    args = ['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','60','-vcodec','mjpeg','-i','pipe:0',
            '-vf','tile=2x1:padding=12:color=0x162036,pad=1340:802:24:92:color=0x162036,ass=compare.ass,format=yuv420p',
            '-c:v','libx264','-crf','16','-preset','veryfast','-threads','6','-movflags','+faststart',
            str(LIBRARY/'指尖与脚踝对照-09.mp4')]
    with sp.Popen(args,cwd=WD,stdin=sp.PIPE) as process:
        for frame in frames:
            process.stdin.write(frame.read_bytes())
        process.stdin.close()
        assert process.wait()==0
    print(start,'frames')


if __name__=='__main__':
    main()
