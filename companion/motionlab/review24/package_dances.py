"""Publish only the V24 retargeted motions, source credits, metrics and local reviewer."""
import json,subprocess,shutil,zipfile,hashlib
import numpy as np
from pathlib import Path
DIR=Path(__file__).resolve().parent
RUN=DIR.parent/'out/v24'
DEST=DIR.parents[1]/'artifacts/舞蹈避让精修-24'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def dump(path,doc):path.write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
def source_info(c):
    video=f"v{c.get('pool',20)}/ref/{c['bv']}.mp4"
    src=RUN.parent/video
    from guard import confirm
    sources=json.loads((DIR/'sources.json').read_bytes())
    index=next(k for k,v in sources.items() if c==v)
    confirm(c,src,RUN/'screen.json',index)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,duration','-of','json',str(src)]))['streams']
    assert len(probe)==1 and probe[0]['codec_type']=='video' and probe[0]['codec_name']=='h264'
    ref=json.loads(src.with_suffix('.json').read_bytes())
    assert ref['bv']==c['bv']
    return video,ref,float(probe[0]['duration'])
style={
 1:('国风','独舞 · 徒手改编','沿用 V23 的独舞和跪姿。原片有团扇，模型为徒手。重点看起身、转腕及两臂交叉时的衣袖。'),
 2:('中国风爵士','单人舞段 · 约 61 秒','换用单人示范，去掉镜墙前的群舞。此版为截取的舞段，比 V23 短。近景未拍全的脚部按重心补做。'),
 3:('国风','单人定机位 · 徒手改编','改用第 2 集单人固定机位，从开场到收尾跟随同一人。保留右膝跪地和绕腕路线，手中没有扇子。'),
 4:('甜系流行','单人示范 · 已还原左右','原片标有“已镜面”。在提取骨架之前统一翻转一次，左侧视频也按校正后的方向播放。'),
 5:('中国风爵士','单人全身 · 背手复核','换用单人全身示范。开场与中段是背身动作，已单独核对左右手和手掌绕向后腰的路径。'),
 6:('国风','长廊独舞 · 表演段','沿用 V23 的独舞与脚步。约 00:34 至 00:49 为近景，脚步按身体走势补做。重点看切入近景前的手臂。'),
 7:('古典舞','单人独舞 · 表演段','换用黑色背景的单人独舞，去掉群舞换位与叠化。长裙遮挡或脚未入镜时，脚步依照可见腿部与重心推断。')
}
zoom={}
more={
 1:[(.73,'双膝落地'),(8.6,'单膝支撑'),(11.33,'起身'),(105.2,'回身')],
 2:[(9.75,'转身'),(38.85,'回身')],
 3:[(4.3,'开场跪姿'),(13.35,'起身'),(63.1,'背身转腕'),(146,'单膝支撑')],
 4:[(8.1,'抬手'),(83.7,'交叉'),(90.9,'收臂')],
 5:[(6,'手绕后腰'),(9.1,'转正'),(49.6,'背手'),(57.1,'回身')],
 6:[(32.25,'过渡'),(33.83,'近景开始'),(48.9,'恢复全身')],
 7:[(7.37,'手臂展开'),(35.35,'抬腕'),(57.4,'背身')]
}
def verify_pmx(j,r):
    path=RUN/'renders'/f'v{j}'/'facts.json'
    f=json.loads(path.read_bytes())
    assert f['hash']==r['hash'],('Stale preview',j)
    planned=np.fromfile(RUN/'tracks'/f'{j:03}.bin',dtype='<i2').reshape(-1,56)[:,:48]/1000
    actual=np.array(f['trace'])
    assert planned.shape==actual.shape==(r['frames']+1,48)
    dist=np.linalg.norm((planned-actual).reshape(-1,3),axis=-1)*1000
    assert np.isfinite(dist).all() and dist.max()<2.
    return {'samples':len(actual),'maxMm':round(float(dist.max()),4),'p95Mm':round(float(np.percentile(dist,95)),4)}
def build():
    view=DEST/'审片素材'
    files=DEST/'舞蹈VMD'
    early=view/'初版'
    tracks=view/'轨迹'
    for p in (files,early,tracks):p.mkdir(exist_ok=True,parents=True)
    catalog=[];stats=[]
    source=json.loads((DIR/'sources.json').read_bytes())
    progress=json.loads((DEST.parent/'极乐净土对齐-20/审片素材/制作进度.json').read_bytes())
    for i in range(1,8):
        j=i+27
        c=source[str(i)]
        rt=json.loads((RUN/str(i)/'index.json').read_bytes())[0]
        check=json.loads((RUN/'qa'/f'{j}.json').read_bytes())
        check['pmx']=verify_pmx(j,check)
        check['id']=i
        video,ref,duration=source_info(c)
        assert check['frames']==rt['frames'] and rt['stop']/30<duration+.01
        assert check['after']['under']==check['after']['clip']==0
        assert c.get('solo') and not c.get('follow') and not c.get('bottom')
        assert ref['page']==c.get('page',1)
        if c.get('unmirror'):assert ref.get('normalized')=='unmirrored once before inference'
        space=json.loads((RUN/'qa'/f'space{i}.json').read_bytes())
        assert space['sha']==check['hash'] and space['base']==check['old']
        assert space['after']['contactFrames']==0 and max(space['speed'].values())<16.
        check['clearance']=space
        for k in ['before','after']:check[k].update(space[k])
        stats.append(check)
        artist,label,note=style[i]
        a=dict(id=i,key=f'{i:03}',title=c['title'],frames=check['frames'],source=ref['url'],offset=rt['start']/30,upper=False,batch=24,group='翻跳重建',artist=artist,label=label,author=ref['author'],video=video,fps=30,reverse=False,note=note,zoomView=zoom.get(i))
        a['file']=f"舞蹈VMD/{i:02}·{c['title']}·V24.vmd"
        old=early/f'{i}.vmd'
        a['previous']=old.relative_to(DEST.parent).as_posix()
        a['hash']=check['hash'];a['metrics']={k:check[k] for k in ['before','after']}
        cues=[[round(t/30,4),label,focus,view] for t,label,focus,view in check['cues']]
        samples=json.loads((RUN/'qa'/f'shots{i}.json').read_bytes())
        check['sampleTimes']=[round(f/30,3) for f,_,_ in samples]
        a['reviewAt']=round(samples[0][0]/30,4)
        for f,title,angle in samples[:3]:cues.append([round(f/30,4),title,'chest','side'])
        for t,label in more[i]:cues.append([t,label,'chest' if label in ('手绕后腰','背手','交叉','收臂') else 'all','side' if i==1 and t<12 else 'front'])
        assert max(v[0] for v in cues)<=a['frames']/30
        a['cues']=sorted(cues)
        src=RUN/'clips'/f'{j}.vmd'
        baseline=RUN/'polished'/f'{i}.vmd'
        assert digest(src)==a['hash'] and digest(baseline)==check['old']
        shutil.copyfile(src,DEST/a['file']);shutil.copyfile(baseline,old)
        for prefix in ('','old'):
            track=RUN/'tracks'/f'{prefix}{j:03}.bin'
            assert track.stat().st_size==(check['frames']+1)*112
            shutil.copyfile(track,tracks/f'{prefix}{i:03}.bin')
        # Store measured screen coordinates for the optional source skeleton.
        data=np.load(RUN/str(i)/'tracked.npy')[:,list(range(23))+list(range(91,133))].copy()
        assert data.shape==(rt['frames']+1,65,3) and np.isfinite(data).all()
        t=rt['start']/30+np.arange(len(data))/30
        cfg=json.loads((DIR/'takes.json').read_bytes())[str(i)]
        for l,r in cfg.get('conceal',[]):data[(t>=l)&(t<=r),13:23,2]=0
        for l,r in cfg.get('bridge',[]):data[(t>=l)&(t<=r),:,2]=0
        data[:,:,2][(data[:,:,1]>.998)|(data[:,:,1]<0)]=0
        np.clip(np.round(data*[10000,10000,100]),-32767,32767).astype('<i2').tofile(tracks/f'source{i:03}.bin')
        catalog.append(a)
        row,=[p for p in progress if p['title']==c['title']]
        row.update(state='已出动作',review='待审片',version=24,reference=a['source'],scope=a['label'],seconds=round(a['frames']/30,3),reviewUrl=f'http://127.0.0.1:18324/?v=24&id={i}')
    assert len(progress)==130 and sum(p['state']=='已出动作' for p in progress)==16
    dump(view/'片单.json',catalog);dump(view/'全曲实测.json',stats);dump(view/'制作进度.json',progress)
    raw=json.dumps(catalog,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=(DIR/'index.html').read_text(encoding='utf8').replace('__CATALOG__',raw)
    (DEST/'动作审片.html').write_text(html,encoding='utf8')
    (DEST/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review24\\serve24.py"\r\n')
    target=DEST/'舞蹈避让精修-24.zip'
    with zipfile.ZipFile(target.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for c in catalog:z.write(DEST/c['file'],c['file'])
        z.writestr('来源与版本.txt','小可爱 · 热门舞蹈 V24 · 7 支翻跳重建（待审片）\n参考编舞及原片权利归各自权利人。此包仅含无声 VMD 和说明。采用单人演示。扇舞改为徒手，遮挡和近景处有补做动作。与 V23 不同的参考视频会带来编排、时长和左右方向变化。\n\n'+'\n\n'.join(c['title']+'　'+c['label']+'　'+str(round(c['frames']/30,2))+' 秒\n'+c['author']+'　'+c['source']+'\n'+c['note'] for c in catalog))
    target.with_suffix('.tmp').replace(target)
    with zipfile.ZipFile(target) as z:
        assert len(z.namelist())==8
        for c in catalog:assert hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash']
    print('packed',len(catalog),sum(c['frames'] for c in catalog),target.stat().st_size)
if __name__=='__main__':build()
