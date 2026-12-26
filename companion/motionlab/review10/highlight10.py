"""Short marked-take comparison reel. Uses the verified, synchronised review renders."""
from media10 import WD, LIBRARY, FILES, read, sources, BASE
import subprocess as sp

# Show both views at identical frames. Only the back close-up hides long hair.
SCENES = [
    ('080', 26, 82, 56, 2, 1, '胸前合心。食指勾出上弧，拇指合成心尖'),
    ('211', 30, 94, 71, 2, 1, '向前递心。手臂伸展时，两边的指尖保持相接'),
    ('209', 27, 117, 76, 2, 1, '头顶大爱心。手腕放松，用弯曲的指节画出中间的凹口'),
    ('214', 46, 106, 81, 2, 1, '留出半颗心，等对方一起完成'),
    ('103', 10, 62, 40, 2, 2, '背面半速。临时隐藏长发，检查双手与裙摆的距离'),
    ('216', 9, 61, 28, 2, 1, '背面近景。双手错开，再从裙摆两边收回'),
    ('216', 14, 109, 84, 0, 1, '正常发型。沿用上次的双手指尖心'),
    ('143', 25, 98, 62, 2, 1, '合掌。手指朝上并拢，避免指节相互穿过')
]


def stamp(k):
    t=(100*k+15)//30
    return f'{t//360000}:{t//6000%60:02}:{t//100%60:02}.{t%100:02}'


def main():
    new = {r['key']:r for r in read(FILES/'片单.json')}
    old = BASE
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
        dirs = sources(new[key])
        assert dirs, key
        section = [f for f in range(a,b) for _ in range(23 if f==hold else slow)]
        end = start + len(section)
        for f in section:
            folders = dirs[view:view+2]
            frames.extend(folder/f'frame{f}.jpg' for folder in folders)
        for style, x, y, text in [('H',670,30,key+'   '+new[key]['title']),('L',344,70,old[key]['ver']+'   修订前'),
                                  ('R',996,70,'10   修订后'),('N',670,767,caption)]:
            ass += f'Dialogue: 0,{stamp(start)},{stamp(end)},{style},,0,0,0,,{{\\pos({x},{y})}}{text}\n'
        start = end
    (WD/'compare.ass').write_text(ass,encoding='utf-8-sig')
    args = ['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','60','-vcodec','mjpeg','-i','pipe:0',
            '-vf','tile=2x1:padding=12:color=0x162036,pad=1340:802:24:92:color=0x162036,ass=compare.ass,format=yuv420p',
            '-c:v','libx264','-crf','16','-preset','veryfast','-threads','6','-movflags','+faststart',
            str(LIBRARY/'双手与背面重点对照-10.mp4')]
    with sp.Popen(args,cwd=WD,stdin=sp.PIPE) as process:
        for frame in frames:
            process.stdin.write(frame.read_bytes())
        process.stdin.close()
        assert process.wait()==0
    print(start,'frames')


if __name__=='__main__':
    main()
