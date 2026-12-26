"""Publish only our motion files and attribution. Never copy source films, audio or models."""
from studio import DIR26 as RUN,catalog as inputs,state,sha as digest
import json,shutil,zipfile,hashlib,subprocess
import numpy as np
from pathlib import Path
DIR=Path(__file__).resolve().parent
DEST=state.DEST
def dump(path,doc):path.write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
def read(path):return json.loads(path.read_bytes())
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
    qa=RUN/'qa';view=DEST/'审片素材';tracks=view/'轨迹';files=DEST/'舞蹈VMD'
    for p in (files,tracks):p.mkdir(exist_ok=True,parents=True)
    catalog=[];stats=[]
    for i,item in enumerate(inputs,1):
        a=dict(item);c=state.items[i];previous=c['old']
        check=read(qa/f'{i}.json');report=read(qa/f'arm{i}.json')
        playback=read(qa/f'pmx{i}.json')
        path=RUN/f'clips/{i}.vmd'
        assert report['sha']==check['hash']==digest(path)==playback['hash'],i
        assert report['base']==check['old']==item['hash']==digest(previous),i
        assert check['after']['clip']==check['after']['under']==report['clearance']['contactFrames']==0,i
        assert check['before']['plant']==check['after']['plant'] and check['torsoMax']<1e-5
        assert playback['samples']==item['frames']+1
        assert playback['runtime']['a24']<165 and playback['runtime']['a45']<180 and playback['runtime']['p18']<180,i
        assert check['frames']==item['frames']
        check['pmx']=playback
        check['arm']=report
        check['before'].update(report['before'],contactFrames=item['metrics']['after']['contactFrames'],handFrames=item['metrics']['after']['handFrames'])
        check['after'].update(report['after'],**report['clearance'])
        a.update(id=i,key=f'{i:03}',fromVersion=c['version'],oldId=item['id'],changed=report['touched'],batch=26)
        a['file']=f"舞蹈VMD/{i:02}·{a['title']}·V26.vmd"
        a['previous']=previous.relative_to(DEST.parent).as_posix()
        a['hash']=check['hash'];a['metrics']={k:check[k] for k in ['before','after']}
        a['turnAt']=round(report['shots'][0][0]/30,4)
        if i==31:a['leadLabel']='单人示范 · 左右已对齐'
        cue=[list(z) for z in item['cues'] if z[0]*30<item['frames']]
        for f,label,side in report['shots'][:4]:
            cue.append([round(f/30,4),side+label,'all','front'])
        a['cues']=sorted(cue)
        a['note']=('点「慢放转臂」以半速对比双臂。' if a['changed'] else '转臂检查通过，本支沿用上版动作文件。')+a['note']
        shutil.copyfile(path,DEST/a['file'])
        for prefix in ('','old'):
            track=RUN/'tracks'/f'{prefix}{i:03}.bin'
            assert track.stat().st_size==(check['frames']+1)*112
            shutil.copyfile(track,tracks/track.name)
        if item.get('video'):
            track=c['lib']/'审片素材/轨迹'/('source'+c['local']+'.bin')
            assert track.stat().st_size==(check['frames']+1)*390
            shutil.copyfile(track,tracks/f'source{i:03}.bin')
        stats.append(check);catalog.append(a)
    assert len(catalog)==len(set(a['title'] for a in catalog))==34
    dump(view/'片单.json',catalog);dump(view/'全曲实测.json',stats)
    raw=json.dumps(catalog,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    html=(DIR/'index.html').read_text(encoding='utf8').replace('__CATALOG__',raw)
    (DEST/'动作审片.html').write_text(html,encoding='utf8')
    (DEST/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review26\\serve26.py"\r\n')
    batch=[(DEST,a) for a in catalog]
    bundle(DEST/'舞蹈转臂精修-26.zip',batch,'V26 · 31 支翻跳重建和 3 支原创短舞')
    print('verified',len(catalog),sum(c['frames'] for c in catalog),sum(c['changed'] for c in catalog),'modified')
if __name__=='__main__':build()
