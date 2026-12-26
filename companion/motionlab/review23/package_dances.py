"""Publish only the V23 retargeted motions, source credits, metrics and local reviewer."""
import json,subprocess,shutil,zipfile,hashlib
import numpy as np
from pathlib import Path
DIR=Path(__file__).resolve().parent
RUN=DIR.parent/'out/v23'
DEST=DIR.parents[1]/'artifacts/全曲舞蹈精修-23'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def dump(path,doc):path.write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
def source_info(c):
    video=f"v{c.get('pool',20)}/ref/{c['bv']}.mp4"
    src=RUN.parent/video
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,duration','-of','json',str(src)]))['streams']
    assert len(probe)==1 and probe[0]['codec_type']=='video' and probe[0]['codec_name']=='h264'
    ref=json.loads(src.with_suffix('.json').read_bytes())
    assert ref['bv']==c['bv']
    return video,ref,float(probe[0]['duration'])
style={
 1:('国风','独舞 · 徒手改编','开场双膝落地，随后跨出右脚，左膝支撑再起身。原片手持团扇，模型保留手腕路线，没有扇子。长裙和近景遮挡处的腿部为推断。'),
 2:('中国风爵士','镜面练习 · 领舞','参考镜子中间的白衣领舞。前景有遮挡，换位处做了衔接。可切换全景查看队形。'),
 3:('国风','群舞转单人 · 徒手改编','按中心领舞位置串联多人段落，保留扇舞的开合与绕腕。换位处有过渡，手中没有扇子。'),
 4:('甜系流行','原速单人示范','选用第 1 集的原速示范，保留整段侧身、摆臂和收尾。检查面前的小手势、转身和交叉步。'),
 5:('中国风爵士','镜面练习 · 领舞','取镜子中间的白衣舞者。开场背身，转向镜头后展开手臂。镜中手部较小，部分指形为推断。'),
 6:('国风','长廊独舞 · 表演段','跳过开头的空镜。约 00:34 至 00:49 原片切到近景，保留可见上半身，双脚和重心按身体走势补做。'),
 7:('古典舞','群舞转单人 · 表演段','从练习室舞段开始，省去外景和片尾。跟随前排领舞位置，在切镜和叠化处重新衔接，近景下的脚步为推断。')
}
zoom={2:[.868,.425,.54,.67],3:[.894,.547,.60,.73],5:[.89,.51,.51,.58]}
more={
 1:[(.73,'双膝落地'),(5.52,'右脚前跨'),(8.6,'单膝支撑'),(11.33,'起身'),(137.12,'俯身回转')],
 2:[(9.75,'转身'),(37.54,'队形变化'),(51.21,'交叉过渡'),(117.2,'换位')],
 3:[(12.28,'领舞衔接'),(38.53,'侧移换位'),(171.4,'转身衔接'),(220.13,'收势')],
 4:[(7.83,'侧身手势'),(64.9,'抬腿'),(95.6,'转身'),(195,'双臂上举')],
 5:[(9.33,'回身'),(47.95,'转向背面'),(57.93,'回正')],
 6:[(7.1,'转身'),(33.83,'近景开始'),(48.9,'恢复全身'),(56.9,'抬脚')],
 7:[(5.37,'切入近景'),(31.92,'镜头衔接'),(53.42,'叠化换位'),(62.65,'领舞衔接')]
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
        assert check['after']['finger']<check['before']['finger']
        stats.append(check)
        artist,label,note=style[i]
        a=dict(id=i,key=f'{i:03}',title=c['title'],frames=check['frames'],source=ref['url'],offset=rt['start']/30,upper=False,batch=23,group='翻跳重建',artist=artist,label=label,author=ref['author'],video=video,fps=30,reverse=False,note=note,zoomView=zoom.get(i))
        a['file']=f"舞蹈VMD/{i:02}·{c['title']}·V23.vmd"
        old=early/f'{i}.vmd'
        a['previous']=old.relative_to(DEST.parent).as_posix()
        a['hash']=check['hash'];a['metrics']={k:check[k] for k in ['before','after']}
        cues=[[round(t/30,4),label,focus,view] for t,label,focus,view in check['cues']]
        for t,label in more[i]:cues.append([t,label,'all','side' if i==1 and t<12 else 'front'])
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
        row.update(state='已出动作',review='待审片',version=23,reference=a['source'],scope=a['label'],seconds=round(a['frames']/30,3),reviewUrl=f'http://127.0.0.1:18323/?v=23&id={i}')
    assert len(progress)==130 and sum(p['state']=='已出动作' for p in progress)==16
    dump(view/'片单.json',catalog);dump(view/'全曲实测.json',stats);dump(view/'制作进度.json',progress)
    raw=json.dumps(catalog,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=(DIR/'index.html').read_text(encoding='utf8').replace('__CATALOG__',raw)
    (DEST/'动作审片.html').write_text(html,encoding='utf8')
    (DEST/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review23\\serve23.py"\r\n')
    target=DEST/'全曲舞蹈精修-23.zip'
    with zipfile.ZipFile(target.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for c in catalog:z.write(DEST/c['file'],c['file'])
        z.writestr('来源与版本.txt','小可爱 · 热门舞蹈 V23 · 7 支翻跳重建（待审片）\n参考编舞及原片权利归各自权利人。此包仅含无声 VMD 和说明。群舞按领舞位置串联，扇舞改为徒手，遮挡和近景处有补做动作。\n\n'+'\n\n'.join(c['title']+'　'+c['label']+'　'+str(round(c['frames']/30,2))+' 秒\n'+c['author']+'　'+c['source']+'\n'+c['note'] for c in catalog))
    target.with_suffix('.tmp').replace(target)
    with zipfile.ZipFile(target) as z:
        assert len(z.namelist())==8
        for c in catalog:assert hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash']
    print('packed',len(catalog),sum(c['frames'] for c in catalog),target.stat().st_size)
if __name__=='__main__':build()
