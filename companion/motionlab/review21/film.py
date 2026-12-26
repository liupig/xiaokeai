"""Three independently tracked close-ups on a shared 30 Hz dance clock."""
from samples import *
import subprocess as sp
sections=[[0,82,0,"右中指１",5.4,"开场 · 双手收拢"],[117,105,0,"右中指１",5.85,"翻腕 · 握拳再展开"],[282,111,0.86,"右足首",3.32,"蝴蝶步 · 脚踝与脚尖"],[2978,64,0.43,"右中指１",5.56,"手型 · 食指单独伸出"],[4914,94,0.43,"右中指１",4.56,"面前手势 · 指向与转腕"],[5940,90,0.81,"左足首",3.16,"落步 · 脚掌触地"]]
def assemble(sample=23):
    OUT.mkdir(exist_ok=True,parents=True)
    parts=[]
    for i,(start,length,a,bone,zoom,title) in enumerate(sections):
        args=['ffmpeg','-loglevel','error','-nostdin','-y']
        for num,name in [(0,'default'),(20,'v20'),(sample,'v'+str(sample))]:
            folder=WORK/'renders'/f'cut{i}_{num}'
            assert json.loads((folder/'facts.json').read_bytes())['hash']==load(name)[3]
            assert len(list(folder.glob('frame*.jpg')))==length
            args+=['-threads','2','-framerate','15','-i',str(folder/'frame%d.jpg')]
        filters=';'.join(f'[{j}:v]scale=480:480:flags=lanczos,setsar=1[c{j}]' for j in range(3))
        filters+=';[c0][c1][c2]hstack=inputs=3,pad=1440:604:0:60:color=0xf6f8fd'
        for k,(name,col) in enumerate([('默认版','0x23324a'),('V20  ·  调整前','0x526079'),('V21  ·  关节精修','0x4240a5')]):
            filters+=f",drawtext=fontfile=msyhbd.ttc:text='{name}':fontsize=23:x={k*480+240}-tw/2:y=16:fontcolor={col}"
        filters+=",drawbox=x=478:y=0:w=4:h=540:color=white:t=fill,drawbox=x=958:y=0:w=4:h=540:color=white:t=fill"
        filters+=f",drawtext=fontfile=msyhbd.ttc:text='0{i+1}   /   06     {title}':fontsize=23:x=32:y=556:fontcolor=0x242952"
        filters+=",drawtext=fontfile=msyh.ttc:text='极乐净土    ·    0.5 倍速':x=w-tw-32:y=557:fontsize=21:fontcolor=0x59627c,format=yuv420p[v]"
        dest=WORK/f'panel{i}.mp4'
        sp.run(args+['-filter_complex',filters,'-map','[v]','-an','-c:v','libx264','-threads','6','-crf','16','-preset','fast',str(dest)],cwd='C:/Windows/Fonts',check=True)
        parts.append(dest)
    (WORK/'cuts.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts))
    dest=OUT/'极乐净土·手脚关节三版慢放.mp4'
    sp.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',str(WORK/'cuts.txt'),'-an','-c:v','copy','-movflags','+faststart',str(dest)],check=True)
    streams=json.loads(sp.check_output(['ffprobe','-loglevel','error','-show_entries','stream=width,height,duration,nb_frames,codec_type','-of','json',str(dest)]))['streams']
    assert len(streams)==1 and int(streams[0]['nb_frames'])==sum(c[1] for c in sections)
    print(streams)
if __name__=='__main__':assemble()
