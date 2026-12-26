"""Verify real playback and publish a separate four-motion floor-sitting review."""
from sit import *
from shoe_check import contact
baseline={c["key"]:c for c in read(prior/"审片素材/片单.json")}
def prior_path(k):
    c=baseline[k];path=prior/c["file"]
    assert sha(path)==c["hash"]
    return path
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
        if nm not in changedArms+legs+trunk:
            assert (q[nm]*head[nm].inv()).magnitude().max()<1e-5,nm
    maxTurn=max(np.degrees((q[n][1:]*q[n][:-1].inv()).magnitude()).max() for n in legs+changedArms)
    ankle=max(np.degrees(q[s+'足首'].magnitude()).max() for s in sides)
    gap=min(contact(z,w,s).min()*1000 for s in sides)
    assert gap>50 and maxTurn<9 and ankle<44,(gap,maxTurn,ankle)
    armGap=min(norm(z[s+d+'指先']-z[s+'ひざ']).min()*1000 for d in '中小人' for s in sides)
    def knee_width(x):
        sep=np.abs(x['右ひざ'][:,0]-x['左ひざ'][:,0])*100
        return dict(held=round(float(sep[len(p)//2]),2),peak=round(float(sep.max()),2))
    oldq,oldp,_=bones.decode(1,prior_path(k))
    old=knee_width(positions(oldq,oldp)[0])
    now=knee_width(z)
    assert now['peak']<23 and now['held']<16 and armGap>60,(k,now,armGap)
    hands=[np.stack([z[s+a] for a in ('手首','小指先','中指先','人指先','人指１','小指１')],axis=1) for s in sides]
    apart=norm(hands[0][:,:,None,:]-hands[1][:,None,:,:]).min()*1000
    assert apart>35
    return dict(frames=len(p),hash=f['hash'],sampledMinMm=minima,bothFeetClearanceMm=air(f),
        kneeSpacingFrontCm=dict(v28=old,v29=now),handMarkersGapMm=round(float(apart),2),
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
        name=('并膝交叠坐' if not cloud else '侧坐看云')+(' · 挥手' if reply else '')
        file=f'动作VMD/{k}·{name}·V29.vmd'
        note=('屈膝落座，双膝一起偏向右侧，脚收在身旁。手轻搭在腿上，慢慢抬头看云。' if cloud else '微微俯身，收拢双膝坐下。脚踝前后交叠，双手先后落在膝边。')
        if reply:note+='坐稳后轻轻挥手，手落回膝边再起身。'
        frames=catalog[k]['frames']
        wave=178 if cloud else 151
        cues=[[0,'站立','all','front'],[32,'屈膝','all','side'],[55,'落座','all','side'],[74,'收腿','feet','front'],[100,'坐稳','all','front']]
        if reply:cues.append([wave,'挥手','all','front'])
        elif cloud:cues.append([150,'看云','all','front'])
        cues.extend([[frames-71,'松腿','feet','front'],[frames-43,'起身','all','side']])
        cat.append(dict(key=k,id=k,reply=reply,group='坐姿挥手' if reply else '日常闲置',title=name,frames=frames,file=file,
            hash=sha(clip(k)),wave=wave,cues=[[f/30,*r] for f,*r in cues],note=note))
        shutil.copyfile(clip(k),ART/file)
        shutil.copyfile(prior_path(k),view/f'对照/old{k}.vmd')
        data=np.array(facts(k,'new')['trace']).reshape(frames+1,-1,3)[:,idx,:]
        np.rint(data*1000).astype('<i2').tofile(view/f'轨迹/{k}.bin')
        old_track=prior/f'审片素材/轨迹/{k}.bin'
        assert old_track.stat().st_size==(frames+1)*60
        shutil.copyfile(old_track,view/f'轨迹/old{k}.bin')
        print(k,check)
    dump(view/'片单.json',cat);dump(view/'回放检查.json',checks)
    page=(HERE/'index.html').read_text('utf8').replace('__CATALOG__',json.dumps(cat,ensure_ascii=False,separators=(',',':')))
    (ART/'动作审片.html').write_text(page,'utf8')
    (ART/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review29\\serve29.py"\r\n')
    archive=ART/'日常坐姿精修-29.zip'
    with zipfile.ZipFile(archive.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED) as z:
        for c in cat:z.write(ART/c['file'],c['file'])
        z.writestr('动作说明.txt','日常坐姿精修 V29　·　小可爱 PMX 舞台　·　30 fps\n\n'+'\n'.join(c['key']+'　'+c['title']+'　'+c['note'] for c in cat)+'\n\nS 开头是挥手版。动作按当前角色的比例和鞋底校正，其他模型的接地位置可能不同。')
    archive.with_suffix('.tmp').replace(archive)
    with zipfile.ZipFile(archive) as z:
        assert all(hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash'] for c in cat)
if __name__=='__main__':publish()
