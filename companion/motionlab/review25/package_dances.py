"""Publish only our motion files and attribution. Never copy source films, audio or models."""
from studio import DIR25 as RUN,REF,catalog as inputs,state,sha as digest
import json,shutil,zipfile,hashlib,subprocess
import numpy as np
from pathlib import Path
DIR=Path(__file__).resolve().parent
DEST=state.DEST
def dump(path,doc):path.write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
def read(path):return json.loads(path.read_bytes())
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

# Source crop centres are in displayed (already aligned) image coordinates.
regions={
 1:([.45,.49,1,.89],'左侧示范','原片并排显示两个版本，以左侧为准。片尾字幕没有可用骨架，动作按默认库节奏收尾。'),
 2:([.37,.52,.98,.72],'右侧示范 · 左右已对齐','取原画面右侧近景的背面示范。画面已翻转一次，避开左侧演出小窗。'),
 6:([.347,.675,.66,.367],'下方示范 · 左右已对齐','原画面下方有舞者和镜中倒影，取靠前的背面舞者。已对齐左右，忽略上方群舞窗口。'),
 8:([.754,.5,1,.73],'前景舞者 · 左右已对齐','跟随靠近镜头的背面舞者，忽略镜内倒影，画面已对齐左右。'),
 9:([.89,.51,.98,.84],'按剪辑分段跟踪','双人段在 48.7–81.9 秒和 114.63–129.63 秒跟左侧，171.63 秒后跟右侧。切镜衔接处按前后姿态补间。'),
 14:([.75,.45,.78,.56],'镜内正面','取镜内正面，忽略右侧背影和左下角小窗。注意手臂交叉和手指的收放。'),
 18:([.184,.505,.70,.36],'镜内正面','取原画面左侧镜内正面。镜边挥手和转身遮挡处的手指有推断。'),
 19:([.90,.5,.95,.76],'前景舞者','跟踪前景舞者，忽略左侧镜像。手与倒影重合时，指形和前后位置有推断。'),
 20:([.868,.54,.75,.62],'黄衣领舞','取中间的黄衣领舞。队形聚拢时被遮住的手指有推断，两次俯身按模型活动范围收小。'),
 21:([.38,.50,.63,.341],'镜内正面','跟踪画面右侧的镜内正面，宽裤遮住的脚步有推断。'),
 23:([.135,.698,.526,.26],'左下方镜内正面','取左下镜内全身，忽略上方近景及右侧背影。30.6–32.5 秒双手从两侧绕到后腰，滑步后再收回。'),
 24:([.206,.50,.69,.347],'镜内正面','以镜内正面为准。注意侧摆、换手和抬膝时手肘与身体的距离。')
}
def bundle(file,entries,title):
    notes=title+'\n仅含无声 VMD 和来源说明。参考编舞与原片权利归各自权利人，翻跳重建不代表持有原编舞版权。遮挡、近景及不可见关节含推断。检测使用本次审片角色的静态上衣轮廓，发丝和布料的动态效果需按实际模型复查。\n'
    with zipfile.ZipFile(file.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for library,a in entries:
            z.write(library/a['file'],a['file'])
            notes+='\n'+a['file']+'　'+a['label']+'　'+str(round(a['frames']/30,2))+' 秒\n'+(a.get('author') or '')+'　'+(a.get('source') or '原创短舞')+'\n'+a['note']+'\n'
        z.writestr('来源与版本.txt',notes)
    file.with_suffix('.tmp').replace(file)
    with zipfile.ZipFile(file) as z:
        assert len(set(z.namelist()))==len(entries)+1
        for _,a in entries:assert hashlib.sha256(z.read(a['file'])).hexdigest()==a['hash']
def build():
    view=DEST/'审片素材';tracks=view/'轨迹';files=DEST/'舞蹈VMD'
    for p in (files,tracks):p.mkdir(exist_ok=True,parents=True)
    catalog=[];stats=[]
    for item in inputs:
        a=dict(item);i=a['id'];qa=RUN/'qa'
        check=read(qa/f'{i}.json')
        check['pmx']=verify_pmx(i,check)
        space=read(qa/f'space{i}.json')
        assert space['base']==check['old']==item['hash']==digest(REF/item['file'])
        assert space['sha']==check['hash']==digest(RUN/f'clips/{i}.vmd')
        assert space['after']['contactFrames']==0 and max(space['speed'].values())<16,(i,space)
        assert check['after']['under']==check['after']['clip']==0,(i,check['after'])
        assert check['frames']==item['frames'] and check['torsoMax']<1e-5
        check['clearance']=space
        for k in ['before','after']:check[k].update(space[k])
        a['file']=f"舞蹈VMD/{i:02}·{a['title']}·V25.vmd"
        a['previous']=(REF/item['file']).relative_to(DEST.parent).as_posix()
        a['hash']=check['hash'];a['metrics']={k:check[k] for k in ['before','after']}
        a['batch']=25
        if i in regions:
            a['zoomView'],a['leadLabel'],a['note']=regions[i]
        if i==1:a['label']='跟随左侧 · 默认库对齐'
        if i==6:a['label']='下半屏示范 · 领舞位'
        if i==9:a['label']='分段跟踪 · 单人改编'
        samples=read(qa/f'shots{i}.json')
        check['sampleTimes']=[round(f/30,3) for f,_,_ in samples]
        a['reviewAt']=round(samples[0][0]/30,4)
        cues=[v for v in a['cues'] if v[0]*30<a['frames']]
        for f,title,angle in samples[:3]:
            if not space['before']['handFrames'] and title!='前臂避让':continue
            cues.append([round(f/30,4),title,'chest','side'])
        if i==23:cues.extend([[30.05,'绕向后腰','chest','side'],[31.46,'背手滑步','chest','side'],[32.68,'收手','chest','side']])
        if i==9:cues.extend([[48.9,'双人 · 左侧','all','front'],[114.9,'双人 · 左侧','all','front'],[171.9,'双人 · 右侧','all','front']])
        if not space['before']['handFrames']:a['reviewAt']=round(samples[2][0]/30,4)
        a['cues']=sorted(cues)
        shutil.copyfile(RUN/f'clips/{i}.vmd',DEST/a['file'])
        for prefix in ('','old'):
            track=RUN/'tracks'/f'{prefix}{i:03}.bin'
            assert track.stat().st_size==(check['frames']+1)*112
            shutil.copyfile(track,tracks/track.name)
        if item['video']:
            data=read(qa/f'source{i}.json')
            assert data['screen']['sha']==digest(RUN.parent/item['video'])
            assert len(data['screen']['samples'])==24
            check['tracking']=data
            track=RUN/'tracks'/f'source{i:03}.bin'
            assert track.stat().st_size==(check['frames']+1)*390
            shutil.copyfile(track,tracks/track.name)
        stats.append(check);catalog.append(a)
    assert len(catalog)==27
    dump(view/'片单.json',catalog);dump(view/'全曲实测.json',stats)
    raw=json.dumps(catalog,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=(DIR/'index.html').read_text(encoding='utf8').replace('__CATALOG__',raw)
    (DEST/'动作审片.html').write_text(html,encoding='utf8')
    (DEST/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review25\\serve25.py"\r\n')
    batch=[(DEST,a) for a in catalog]
    bundle(DEST/'舞蹈避让精修-25.zip',batch,'V25 · 24 支翻跳重建和 3 支原创短舞')
    old=DEST.parent/'舞蹈避让精修-24'
    prior=read(old/'审片素材/片单.json')
    assert len(prior)==7 and len(set(a['title'] for a in prior+catalog))==34
    assert all(not row['after']['contactFrames'] for row in read(old/'审片素材/全曲实测.json'))
    bundle(DEST/'舞蹈合集-34支.zip',batch+[(old,a) for a in prior],'小可爱舞蹈合集 · V25 的 27 支和 V24 的 7 支')
    print('verified',len(catalog),sum(c['frames'] for c in catalog),'frames')
if __name__=='__main__':build()
