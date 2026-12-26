"""Verify real playback and publish a separate four-motion floor-sitting review."""
from shoe_check import *
import zipfile
def facts(k,kind):
    i=sample(k,kind)
    f=read(WORK/f'renders/v{i}/facts.json')
    assert sha(clip(k,kind))==f['hash']
    assert len(f['trace'])==catalog[k]['frames']+1
    return f
def report(k):
    q,p,_=readmotion(k)
    z,w=positions(q,p)
    f=facts(k,'new')
    joint=np.array(f['angles']).reshape(len(p),len(legs),4)
    trace=np.array(f['trace']).reshape(len(p),len(landmarks),3)
    # The extra end sample begins the player's blend back to idle.
    # Compare it separately. It is outside the half-open movie interval.
    diffs=norm(trace-np.stack([z[nm] for nm in landmarks],1))*1000
    posErr=diffs[:-1].max()
    blendError=diffs[-1].max()
    assert blendError<8 and diffs[-1,[landmarks.index(n) for n in legs]].max()<.5
    err=max(float(np.degrees((q[nm]*R.from_quat(joint[:,j]).inv()).magnitude()).max()) for j,nm in enumerate(legs))
    assert posErr<1. and err<.1,(k,posErr,err)
    rows=f['floors']
    assert len(rows)==len(p) and len(p)==catalog[k]['frames']+1
    minima={x:round(min(row[x] for row in rows)*1000,3) for x in rows[0]}
    assert all(x in minima and minima[x]>=0 for x in ['legs','hand右','hand左','tail','shoe右','shoe左']),minima
    def air(data):return round(max(min(x['shoe右'],x['shoe左']) for x in data['floors'])*1000,3)
    assert air(f)<7
    assert np.allclose(p[0],p[-1],atol=1e-5) and all((r[0].inv()*r[-1]).magnitude()<.001 for r in q.values())
    head,_,_=readmotion(k,'review')
    for nm in head:
        if nm not in changedArms+legs:
            assert (q[nm]*head[nm].inv()).magnitude().max()<1e-5,nm
    maxTurn=max(np.degrees((q[n][1:]*q[n][:-1].inv()).magnitude()).max() for n in legs+changedArms)
    ankle=max(np.degrees(q[s+'足首'].magnitude()).max() for s in sides)
    gap=min(contact(z,w,s).min()*1000 for s in sides)
    assert gap>50 and maxTurn<9 and ankle<44,(gap,maxTurn,ankle)
    armGap=min(norm(z[s+d+'指先']-z[s+'ひざ']).min()*1000 for d in '中小人' for s in sides)
    return dict(frames=len(p),hash=f['hash'],sampledMinMm=minima,bothFeetClearanceMm=air(f),
        originalClearanceMm=None if k.startswith('S') else air(facts(k,'shipped')),
        shoeToOtherShinAxisMm=round(float(gap),2),maxTurnDegPerFrame=round(float(maxTurn),3),
        fingerToKneeMm=round(float(armGap),2),ankleMax=round(float(ankle),3),
        endBlendMm=round(float(blendError),4),maxMarkerErrorMm=round(float(posErr),4),maxRotationErrorDeg=round(err,5))
def publish():
    cat=[];checks={}
    view=ART/'审片素材'
    for folder in (view/'对照',view/'轨迹',ART/'动作VMD'):folder.mkdir(parents=True,exist_ok=True)
    idx=[landmarks.index(s+n) for n in ['手首','足首','人指先','中指先','ひざ'] for s in sides]
    for k in keys:
        check=report(k)
        checks[k]=check
        reply=k.startswith('S')
        cloud=k.endswith('264')
        name=('盘腿坐下' if not cloud else '坐在地上看云')+(' · 挥手' if reply else '')
        file=f'动作VMD/{k}·{name}·V28.vmd'
        note='先屈膝，右脚留在原地承重。坐稳后折起右腿，'+('左膝留高，手搭在膝上，抬头看云。' if cloud else '再收左腿，两手轻放在腿上。')
        if reply:note+='挥手时保持坐姿，放下手再起身。'
        frames=catalog[k]['frames']
        wave=178 if cloud else 151
        cues=[[0,'站立','all','front'],[32,'屈膝','all','side'],[55,'落座','all','side'],[74,'收腿','feet','front'],[100,'坐稳','all','front']]
        if reply:cues.append([wave,'挥手','all','front'])
        elif cloud:cues.append([150,'看云','all','front'])
        cues.extend([[frames-71,'松腿','feet','front'],[frames-43,'起身','all','side']])
        cat.append(dict(key=k,id=k,reply=reply,group='坐姿挥手' if reply else '日常闲置',title=name,frames=frames,file=file,
            hash=sha(clip(k)),wave=wave,cues=[[f/30,*r] for f,*r in cues],note=note))
        for prefix,kind in [('','new'),('review','review'),('old','shipped')]:
            if reply and prefix=='old':continue
            path=clip(k,kind)
            if prefix:assert sha(path)==sha(original(k) if prefix=='review' else shipped(k))
            shutil.copyfile(path,view/f'对照/{prefix}{k}.vmd' if prefix else ART/file)
            data=np.array(facts(k,kind)['trace']).reshape(frames+1,-1,3)[:,idx,:]
            np.rint(data*1000).astype('<i2').tofile(view/f'轨迹/{prefix}{k}.bin')
        print(k,check)
    dump(view/'片单.json',cat);dump(view/'回放检查.json',checks)
    page=(REPO/'index.html').read_text('utf8').replace('__CATALOG__',json.dumps(cat,ensure_ascii=False,separators=(',',':')))
    (ART/'动作审片.html').write_text(page,'utf8')
    (ART/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review28\\serve28.py"\r\n')
    archive=ART/'日常坐地精修-28.zip'
    with zipfile.ZipFile(archive.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for c in cat:z.write(ART/c['file'],c['file'])
        z.writestr('动作说明.txt','日常坐地精修 V28　·　小可爱 PMX 舞台　·　30 fps\n\n'+'\n'.join(c['key']+'　'+c['title']+'　'+c['note'] for c in cat)+'\n\nS 开头是挥手版。动作按当前角色的比例和鞋底校正，其他模型的接地位置可能不同。')
    archive.with_suffix('.tmp').replace(archive)
    with zipfile.ZipFile(archive) as z:
        assert all(hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash'] for c in cat)
if __name__=='__main__':publish()
