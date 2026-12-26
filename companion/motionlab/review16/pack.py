"""Catalog, joint overlays and portable VMDs. Does not modify the application library."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter, maximum_filter1d
from pathlib import Path
import base64,hashlib,json,shutil,zipfile,sys,subprocess
from video import WD,HERE,LIB
def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def clip(k):
    d=WD/str(k)
    cfg=json.loads((d/'config.json').read_bytes())
    m,=json.loads((d/'index.json').read_bytes())
    src=WD/'clips'/f'{k}.vmd'
    assert m['sha256']==hashlib.sha256(src.read_bytes()).hexdigest()
    dest=f'舞蹈VMD/{k:02d}·{cfg["title"]}.vmd'
    shutil.copyfile(src,LIB/dest)
    source='https://www.bilibili.com/video/'+cfg['bv']+'/'
    if cfg.get('page',1)>1:source+='?p='+str(cfg['page'])
    return dict(key=f'{k:03d}',id=k,title=cfg['title'],artist=cfg['artist'],author=cfg['author'],
        label=cfg['label'],group='热门舞蹈翻跳',hash=m['sha256'],frames=m['frames'],fps=30,
        src=f'审片素材/{k:03d}.mp4',file=dest,source=source,offset=m['start']/30,
        cues=cfg['cues'],note=cfg['note'],year=cfg['year'],hot=cfg['hot'])
def track(c):
    d=WD/str(c['id'])
    data=np.load(d/'rt.npy')
    inds=[0,*range(5,23),*range(91,133)]
    xy=data[:,inds,:2]
    xy=gaussian_filter1d(median_filter(xy,size=(3,1,1),mode='nearest'),.66,axis=0,mode='nearest')
    # Stabilize pan and frame each source without changing its screen direction.
    center=xy[:,7:9].mean(1)
    floor=xy[:,11:13,1].max(1)
    first=round(c["offset"]*15)
    if first:
        center[:first]=center[first]
        floor[:first]=floor[first]
    mid=gaussian_filter1d(center[:,0],13,mode='nearest')
    mid=.80*mid+.20*np.median(mid)
    last=min(len(xy),first+(c['frames']+1)//2)
    # Frame the actual performance, excluding any titles before or after it.
    # Keep the scale fixed except when the dancer approaches the camera.
    length=np.percentile((floor-xy[:,0,1])[first:last],80)
    y0=np.median(floor[first:last])-.55*length
    offset=np.column_stack([mid,np.full(len(xy),y0)])
    xy=(xy-offset[:,None,:])*(748/max(.12,length))
    xy[:first]=xy[first]
    xy[last:]=xy[last-1]
    radius=np.max(abs(xy),axis=(1,2))
    radius=np.maximum(radius,np.max(abs(xy[:,0]),axis=1)+80)
    padded=maximum_filter1d(radius,61,mode='nearest')
    shrink=gaussian_filter1d(np.minimum(1,531/np.maximum(1,padded)),8,mode='nearest')
    xy=xy*shrink[:,None,None]+[930,543]
    # Same 30 Hz time base as the VMD. The raw 15 Hz observations are kept
    # separate from the rig corrections so the overlay remains independent.
    t=(np.arange(c['frames'])+round(c['offset']*30))*.5
    f=np.minimum(np.floor(t).astype(int),len(xy)-1)
    z=xy[f]+(t-f)[:,None,None]*(xy[np.minimum(f+1,len(xy)-1)]-xy[f])
    canvas=z+[-330,57]
    assert np.isfinite(canvas).all() and canvas.min()>=12 and canvas.max()<=1188,c['title']
    return base64.b64encode(np.rint(z*2).astype('<i2').tobytes()).decode()
def report(catalog):
    out=[]
    for c in catalog:
        d=WD/str(c['id'])
        data=json.loads((WD/'renders'/('render'+str(c['id']))/'facts.json').read_bytes())
        assert c['hash']==data['hash']==(d/'video.hash').read_text()
        a=np.array(data['trace']).reshape(-1,28,3)[:c['frames']]
        assert np.isfinite(a).all() and len(a)==c['frames']
        def low(x,y):
            return round(float(1000*np.min(np.linalg.norm(a[:,x,None]-a[:,None,y],axis=-1))),1)
        def when(x,y):
            gap=np.linalg.norm(a[:,x,None]-a[:,None,y],axis=-1).min(axis=(1,2))
            return round(float(np.argmin(gap))/30,3)
        out.append({'舞目':c['title'],'帧数':len(a),'秒数':round(len(a)/30,3),'SHA256':c['hash'],
          '双膝（毫米）':low([24],[25]),'两脚（毫米）':low([4,10],[5,11]),'手腕（毫米）':low([2],[3]),
          '最接近时刻（秒）':{'双膝':when([24],[25]),'两脚':when([4,10],[5,11]),'手腕':when([2],[3])}})
    dump(LIB/'实机检查.json',{'说明':'小可爱实机每帧测量的骨点最小距离，用于寻找相撞风险。骨点不能代表服装、头发、指尖或皮肤表面。','数据':out})
def previous():
    # Read-only imports from the two previous screenings. No shared writable records.
    rows=[]
    overlays=[]
    for version in (15,14):
        old=LIB.parent/f'热门舞蹈复现-{version}'
        meta=json.loads((old/'审片素材/片单.json').read_bytes())
        html=(old/'动作审片.html').read_text(encoding='utf8')
        if version==15:
            overlays.extend(json.JSONDecoder().raw_decode(html.split('tracks=',1)[1])[0])
        else:
            overlays.append(html.split("atob('",1)[1].split("')",1)[0])
        for item in meta:
            k=len(rows)+1
            c=item.copy()
            if version==14:
                c.update(id=7,key='007',src='审片素材/007.mp4',file='舞蹈VMD/07·琵琶曲·加强版.vmd',
                         artist='、'.join(c['credits']),label='加强版',offset=c['sourceFrames'][0]/30,
                         note='沿用第 14 版的单人翻跳。保留五处转身和参考视频的左右方向。',
                         cues=[[0,'起势'],[12,'转身'],[18,'转身'],[28,'转身'],[39,'转身'],[57,'转身']])
                c.pop('alt',None)
            assert c['id']==k
            for key in ('file','src'):
                origin=old/item[key]
                dst=LIB/c[key]
                if not dst.exists() or dst.stat().st_size!=origin.stat().st_size:
                    shutil.copyfile(origin,dst)
                assert hashlib.sha256(dst.read_bytes()).digest()==hashlib.sha256(origin.read_bytes()).digest()
            assert hashlib.sha256((LIB/c['file']).read_bytes()).hexdigest()==c['hash']
            rows.append(c)
    assert len(rows)==len(overlays)==7
    return rows,overlays

def archive(filename,cat):
    pack=LIB/filename
    with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        z.writestr('片单.json',json.dumps(cat,ensure_ascii=False,indent=2))
        for name in ['来源与适配.txt','实机检查.json',*(c['file'] for c in cat)]:
            z.write(LIB/name,name)
    with zipfile.ZipFile(pack) as z:
        assert z.testzip() is None
        for c in cat:assert hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash']
    print('verified',filename,sum(c['frames'] for c in cat),'frames',pack.stat().st_size)

def publish():
    for folder in ['舞蹈VMD','审片素材']:(LIB/folder).mkdir(parents=True,exist_ok=True)
    old,overlays=previous()
    new=[clip(k) for k in range(8,16)]
    cat=old+new
    overlays.extend(track(c) for c in new)
    for c,encoded in zip(cat,overlays,strict=True):
        assert len(base64.b64decode(encoded))==c['frames']*244,c['title']
        assert c['cues'][0][0]==0 and max(q[0] for q in c['cues'])<c['frames']/30
    dump(LIB/'审片素材/片单.json',cat)
    lines=['小可爱 16　历年热门舞蹈翻跳审片','',
      '本批按 2018 到 2025 年的流行时间选舞，每年一支。年份指流行时间，不能当成发行时间或平台排名。',
      '流行参考用于选题。另列出实际跟踪的真人示范及起止时间。视频发布者与编舞者可能不同。',
      '按小可爱深蓝鲸女仆·灵动呆毛 PMX 骨架适配。仅供内部翻跳审片和研究，未取得原创编舞权属或商用授权。',
      '画面以每秒 15 次进行关节检测，按 30 fps 求解和检查。单机位深度、遮挡、手指朝向及剪辑间隙存在推断。',
      '保留所选示范的画面方向。镜面版可能与编舞者自身左右相反。未打包原片、音乐或角色模型。实机检查覆盖本次新增的 8 支。','']
    for c in new+old:
        if c['id']==1:lines+=['以下为往期保留舞目，仅收录在全部 15 支包中。','']
        lines += [f"{c['id']:02d}  {c['title']}  ·  {c['artist']}  ·  {c['label']}  ·  {c['frames']/30:.2f} 秒"]
        if 'year' in c:lines.append(f"{c['year']} 年流行参考  {c['hot']}")
        lines+=[f"动作参考  {c['author']}  {c['source']}  {c['offset']:.2f}–{c['offset']+c['frames']/30:.2f} 秒",c['note'],'']
    (LIB/'来源与适配.txt').write_text('\n'.join(lines),encoding='utf8')
    page=(HERE/'index.html').read_text(encoding='utf8').replace('__CATALOG__',json.dumps(cat,ensure_ascii=False)).replace('__TRACKS__',json.dumps(overlays))
    (LIB/'动作审片.html').write_text(page,encoding='utf8')
    if '--draft' in sys.argv:return
    for c in cat:
        stream,=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(LIB/c['src'])]))['streams']
        assert stream['codec_type']=='video' and stream['avg_frame_rate']=='30/1' and int(stream['nb_frames'])==c['frames']
    report(new)
    archive('历年新增-8支.zip',new)
    archive('历年热门舞蹈-16.zip',cat)
if __name__=='__main__':publish()
