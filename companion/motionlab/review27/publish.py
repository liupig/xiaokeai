"""Publish one verified review file. No writes to older galleries or mark files."""
import studio as st
from knees import *
from verify import verify
import zipfile
DIR=Path(__file__).resolve().parent
def dump(file,content):
    file.write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding='utf8')
def publish():
    verify(22)
    qa=DIR27/'qa'
    view=DEST/'审片素材';tracks=view/'轨迹'
    for d in (tracks,DEST/'舞蹈VMD'):d.mkdir(parents=True,exist_ok=True)
    result=read(qa/'22.json');replay=read(qa/'pmx22.json')
    sections=read(qa/'stance.json')
    c=dict(st.catalog[21])
    c.pop('turnAt',None)
    c.update(batch=27,fromVersion=26,oldId=22,previous=C['old'].relative_to(DEST.parent).as_posix(),
        file='舞蹈VMD/22·科目三·V27.vmd',hash=result['hash'],reviewAt=next(x.start for x in holds if x.mode=='pulse'),
        label='户外完整版',zoomView=[.282,.766,.375,.336],sections=sections,
        metrics={k:result[k] for k in ('before','after')},
        note='137 秒看双膝开合，139 秒看宽站移重心。点「侧看脚尖」检查提踵。鞋底着地点按参考画面估计，换步和腾空时保留移动。',
        cues=[[0,'从头播放','all','front']]+[[h.start,h.title,'feet','front'] for h in holds])
    src=DIR27/'clips/22.vmd'
    assert sha(src)==replay['hash']==c['hash'] and sha(C['old'])==result['old']
    shutil.copyfile(src,DEST/c['file'])
    for prefix in ('','old'):
        q,p,_=decode_take(C,not prefix)
        z,w=frames(q,p)
        a=np.fromfile(DIR27/f'tracks/{prefix}022.bin',dtype='<i2').reshape(-1,56)
        knees=np.rint(np.column_stack([z[s+'ひざ'] for s in sides])*1000).astype('<i2')
        np.column_stack([a[:,:48],knees,a[:,48:]]).astype('<i2').tofile(tracks/f'{prefix}022.bin')
    shutil.copyfile(prior/'审片素材/轨迹/source022.bin',tracks/'source022.bin')
    dump(view/'片单.json',[c])
    dump(view/'全曲实测.json',dict(check=result,playback=replay,sections=sections))
    html=(DIR/'index.html').read_text('utf8').replace('__CATALOG__',json.dumps([c],ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
    (DEST/'动作审片.html').write_text(html,'utf8')
    (DEST/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review27\\serve27.py"\r\n')
    notes='科目三 · 摆膝精修 V27 · 155.2 秒 · 30 fps\n'+c['author']+'　'+c['source']+'\n'+c['note']+'\n本包仅含无声 VMD 和说明。参考编舞及原片权利归各自权利人，翻跳动作重建不代表取得原编舞版权。\n'
    file=DEST/'科目三膝步精修-27.zip'
    with zipfile.ZipFile(file.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        z.write(DEST/c['file'],c['file']);z.writestr('来源与版本.txt',notes)
    file.with_suffix('.tmp').replace(file)
    with zipfile.ZipFile(file) as z:
        assert len(z.namelist())==2 and hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash']
    print('V27',DEST,c['hash'][:12],len(sections))
if __name__=='__main__':publish()
