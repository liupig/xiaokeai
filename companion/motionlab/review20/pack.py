"""Build the dance comparison and the independent review room."""
from bones import *
import base64,zipfile,shutil
from scipy.ndimage import median_filter

def track(c):
    d=WD/str(c['take'])
    data=np.load(d/'rt.npy')
    if c['take']==3:data[:,:,0]*=-1
    if c['take']==4:
        data[:79]=data[79]
        data[3294:]=data[3293]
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
    shrink=np.minimum(shrink,532/np.maximum(1,radius))
    xy=xy*shrink[:,None,None]+[930,543]
    # Same 30 Hz time base as the VMD. The raw 15 Hz observations are kept
    # separate from the rig corrections so the overlay remains independent.
    t=(np.arange(c['frames'])+round(c['offset']*30))*.5
    if 'warp' in c:t=(np.array(c['warp'])[:-1]+round(c['offset']*30))*.5
    f=np.minimum(np.floor(t).astype(int),len(xy)-1)
    z=xy[f]+(t-f)[:,None,None]*(xy[np.minimum(f+1,len(xy)-1)]-xy[f])
    canvas=z+[-330,57]
    assert np.isfinite(canvas).all() and canvas.min()>=12 and canvas.max()<=1188,c['title']
    return base64.b64encode(np.rint(z*2).astype('<i2').tobytes()).decode()


from refine import report
from align import baseline
meta=[
 (4,9,'GARNiDELiA','单人版 · 默认库对齐','左侧可切换默认版和初版。右侧按真人翻跳重建，参考默认版校准了转向、落点和节奏。两侧共用机位和时钟。',[[0,'开场展臂'],[9.6,'交叉步'],[23.8,'转身'],[32.2,'换脚'],[41.1,'交叠'],[52,'弹跳'],[96.6,'蝴蝶步'],[135,'背身段'],[180,'回转'],[197,'低位'],[211,'收势']]),
 (3,3,'GARNiDELiA','单人版 · 镜前跟跳','选取示范画面靠近镜头的舞者，转为正面机位。镜中倒影和局部遮挡会影响深度推断。',[[0,'开场'],[13,'转身'],[47,'手势段'],[75,'步法'],[120,'中段'],[167,'回身'],[208,'尾段']]),
 (2,2,'国风','水袖舞 · 单人改编','按水袖舞的身体和手臂路线改编。原片长裙遮住了双脚，部分步法和袖口动作由模型补足。',[[0,'起势'],[22,'回身'],[45,'展臂'],[75,'换位'],[114,'中段'],[148,'末段']]),
 (5,5,'日系舞','单人翻跳','保留背身开场和转身亮相。已截去片尾混剪。',[[0,'背身'],[8.8,'转身'],[23,'手势段'],[40.5,'回旋'],[66.2,'转身'],[79,'收势']]),
 (6,6,'手势舞','半身示范 · 站姿适配','原视频只拍到上半身。保留手臂、头部和手势，另配稳定站姿。',[[0,'起势'],[19,'第一段'],[45,'展开'],[71,'第二段'],[101,'手势段'],[125,'收势']])
]
def audit(tag,file):
    record=json.loads((WD/'renders'/tag/'facts.json').read_bytes())
    assert hashlib.sha256(file.read_bytes()).hexdigest()==record['hash'],file
    xyz=np.array(record['trace']).reshape(-1,28,3)
    assert np.isfinite(xyz).all()
    return xyz

def build():
    cat=[];tracks=[]
    for folder in ('审片素材','舞蹈VMD'):(LIB/folder).mkdir(parents=True,exist_ok=True)
    basefile=HERE.parents[1]/'assets/motions/gokuraku-jodo.vmd'
    b=audit('default',basefile)
    raw=WD/'clips/4.vmd'
    before=audit('stage4raw',raw)
    shutil.copyfile(raw,LIB/'审片素材/极乐净土·初版.vmd')
    for k,(take,num,artist,label,note,cues) in enumerate(meta,1):
        row=catalog[take-1]
        ref=json.loads((WD/'ref'/(row['bv']+'.json')).read_bytes())
        name=row['title']
        path=WD/'clips'/f'{num}.vmd'
        file=f'舞蹈VMD/{k:02d}·{name}.vmd'
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        z=audit('stage'+str(num),path)
        assert len(z)==row['frames']+1
        c=dict(id=k,take=take,key=f'{k:03d}',title=name,artist=artist,label=label,upper=take==6,
               source=ref['url'],author=ref['author'],group='热门舞蹈翻跳',hash=sha,file=file,
               frames=row['frames'],offset=row['offset'],fps=30,cues=cues,note=note)
        if k==1:
            assert len(b)==len(before)==len(z)==6543
            c['metrics']={'before':report(before,b),'after':report(z,b)}
            print(c['metrics'])
            c['warp']=np.load(WD/'4/clock.npy').round(3).tolist()
        shutil.copyfile(path,LIB/file)
        cat.append(c);tracks.append(track(c))
        print(k,name,c['frames'],sha[:10],flush=True)
    candidates=json.loads((HERE.parent/'review18/catalog.json').read_bytes())['list']
    previous=json.loads((LIB.parent/'热门舞蹈成片-19/审片素材/片单.json').read_bytes())
    pages={x['title']:(ver,x) for ver,rows in ((19,previous),(20,cat)) for x in rows}
    queue=[]
    for item in candidates:
        record=dict(key=item['key'],title=item['name'],category=item['cat'],references=[s['url'] for s in item['sources']])
        if item['name'] in pages:
            version,c=pages[item['name']]
            record.update(state='已出动作',sha256=c['hash'],url=f"http://127.0.0.1:183{version}/?v={version}&id={c['id']}",used=c['source'])
        else:record.update(state='待制作')
        queue.append(record)
    assert len(set(x['title'] for x in queue))==len(queue)
    (LIB/'审片素材/制作进度.json').write_text(json.dumps(queue,ensure_ascii=False,indent=2),encoding='utf8')
    print('completed',sum('sha256' in item for item in queue),'/',len(queue))
    text=json.dumps(cat,ensure_ascii=False,indent=2)
    (LIB/'审片素材/片单.json').write_text(text,encoding='utf8')
    html=(HERE/'index.html').read_text(encoding='utf8').replace('__CATALOG__',text).replace('__TRACKS__',json.dumps(tracks))
    (LIB/'动作审片.html').write_text(html,encoding='utf8')
    (LIB/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review20\\serve20.py"\r\n')
    with zipfile.ZipFile(LIB/'热舞动作-20.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        z.writestr('片单.json',text)
        z.writestr('参考来源.txt','翻跳动作，未附音乐。编舞与原视频权利归相应权利人。《极乐净土》参考本地默认版做动作和时间校准，其他为单人转制，遮挡处、手型及低位动作有适配。\\n'.replace('\\n','\n')+'\n'.join(f"{c['artist']} · {c['title']}　{c['author']}　{c['source']}" for c in cat))
        for c in cat:z.write(LIB/c['file'],c['file'])
if __name__=='__main__':build()
