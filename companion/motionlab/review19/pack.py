"""Build the four full dances and the independent review room."""
from bones import *
import base64,zipfile,shutil
from scipy.ndimage import median_filter

def track(c):
    d=WD/str(c['id'])
    data=np.load(d/'rt.npy')
    if c['id'] in [1,3]:data[:,:,0]*=-1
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
    f=np.minimum(np.floor(t).astype(int),len(xy)-1)
    z=xy[f]+(t-f)[:,None,None]*(xy[np.minimum(f+1,len(xy)-1)]-xy[f])
    canvas=z+[-330,57]
    assert np.isfinite(canvas).all() and canvas.min()>=12 and canvas.max()<=1188,c['title']
    return base64.b64encode(np.rint(z*2).astype('<i2').tobytes()).decode()

meta=[
 ('aespa',2024,'柳智敏位 · 单人版','按下半屏原速示范转正。地板段改为低重心动作，手指与遮挡处由模型补足。',[[0,'起势'],[6,'提膝'],[30.8,'转身'],[67.9,'换向'],[79,'甩头'],[136,'低位段'],[175,'收势']]),
 ('JISOO',2023,'单人翻跳','按固定机位翻跳重建。开场跪姿改为低蹲，近脸手势按模型比例调整。',[[0,'低位开场'],[14,'起身转向'],[35,'转身'],[38,'手势段'],[76,'换向'],[97,'回身'],[135,'收势']]),
 ('NewJeans',2023,'单人翻跳','按镜前主舞者转正，开场压低重心。快速手指开合有推断。',[[0,'低位开场'],[7,'起身'],[19,'上肢组合'],[44,'侧向'],[93,'回转'],[132,'末段'],[150,'收势']]),
 ('ITZY',2020,'单人改编','双人镜头取单人路线，转场处重新衔接重心和步幅。',[[0,'起势'],[8,'肩部组合'],[37,'转身'],[80,'换位'],[139,'低位段'],[147,'背身段'],[169,'回身']])
]

def build():
    cat=[];tracks=[]
    for folder in ('审片素材','舞蹈VMD'):(LIB/folder).mkdir(parents=True,exist_ok=True)
    for k,(artist,year,label,note,cues) in enumerate(meta,1):
        row=catalog[k-1]
        ref=json.loads((WD/'ref'/(row['bv']+'.json')).read_bytes())
        name=row['title']
        path=WD/'clips'/f'{k}.vmd'
        file=f'舞蹈VMD/{k:02d}·{artist} - {name}.vmd'
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        tag='stage'+str(k)+('' if k==2 else 'b')
        audit=json.loads((WD/'renders'/tag/'facts.json').read_bytes())
        assert audit['hash']==sha and len(audit['trace'])==row['frames']+1
        assert np.isfinite(audit['trace']).all()
        c=dict(id=k,key=f'{k:03d}',title=name,artist=artist,year=year,label=label,
               source=ref['url'],author=ref['author'],group='热门舞蹈翻跳',hash=sha,file=file,
               frames=row['frames'],offset=row['offset'],fps=30,cues=cues,note=note)
        shutil.copyfile(path,LIB/file)
        cat.append(c);tracks.append(track(c))
        print(k,name,c['frames'],sha[:10],flush=True)
    text=json.dumps(cat,ensure_ascii=False,indent=2)
    (LIB/'审片素材/片单.json').write_text(text,encoding='utf8')
    html=(HERE/'index.html').read_text(encoding='utf8').replace('__CATALOG__',text).replace('__TRACKS__',json.dumps(tracks))
    (LIB/'动作审片.html').write_text(html,encoding='utf8')
    (LIB/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review19\\serve19.py"\r\n')
    with zipfile.ZipFile(LIB/'热门舞蹈成片-19.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        z.writestr('片单.json',text)
        z.writestr('参考来源.txt','全曲翻跳动作，未附音乐。编舞与原视频权利归相应权利人。单人转制，遮挡处、手型及低位动作有适配。\\n'.replace('\\n','\n')+'\n'.join(f"{c['artist']} · {c['title']}　{c['author']}　{c['source']}" for c in cat))
        for c in cat:z.write(LIB/c['file'],c['file'])
if __name__=='__main__':build()
