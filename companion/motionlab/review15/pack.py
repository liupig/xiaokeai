"""Catalog, joint overlays and portable VMDs. Does not modify the application library."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from pathlib import Path
import base64,hashlib,json,shutil,zipfile,sys
from video import WD,HERE,LIB
TITLES=['It’s Me','做我的猫','Magnetic','恋爱告急','ICONIC HEART','一折暗香来']
CUES=[
 [(0,'起势'),(8.6,'抬膝'),(12.8,'第一次转身'),(32.7,'双手交叠'),(42.9,'转身'),(64.8,'切镜衔接'),(101.7,'转身'),(122.6,'尾段')],
 [(0,'起势'),(2.8,'叠腕'),(5.9,'抬膝'),(8.6,'举手'),(12.1,'侧步'),(14.5,'斜向伸展'),(18.4,'收势')],
 [(0,'单膝起势'),(4.2,'起身'),(22.6,'手势'),(39,'交叉步'),(52.3,'换步'),(80.3,'侧身'),(117,'切镜衔接'),(131.5,'双手交叠'),(154,'收势')],
 [(0,'背身起势'),(3.3,'转向正面'),(23.8,'叠腕'),(72,'旋转'),(88.5,'背身段'),(112.9,'侧身'),(153,'旋转'),(179.1,'收势')],
 [(0,'起势'),(6.4,'屈膝'),(10.2,'侧身'),(21.3,'转背'),(44.5,'旋转'),(91.6,'手势'),(142.3,'换向'),(180.5,'连续转身')],
 [(0,'背身起势'),(18.5,'屏风段'),(26,'转身'),(36.5,'展臂'),(59,'交叉步'),(73,'屏风段'),(85,'快段'),(104.4,'旋转'),(131.8,'收势')]]
NOTES=[
 '单人综合位。原片约 65 秒处舞者离开画面再切镜，衔接部分由前后姿势补足。',
 'Cuckoo 编舞的完整挑战段，约 22 秒。保留参考视频的镜面方向，未扩写到整首歌曲。',
 '全曲单人翻跳。保留单膝起身，去掉片尾宣传页。换装切镜处做了平滑过渡。',
 '选取视频第 2 分 P 的固定机位，保留开场背身和两次快速旋转。',
 '选取教学开始的整段示范。跟踪镜中正面人像，按反射画面保留方向，去掉后面的口令教学。',
 '徒手适配版。原舞使用折扇和屏风。长裙、屏风遮住的步伐和前后景别变化较多，约 19–26、74–86、132–144 秒为主要推断段。']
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
        cues=CUES[k-1],note=NOTES[k-1])
def track(c):
    d=WD/str(c['id'])
    data=np.load(d/'rt.npy')
    inds=[0,*range(5,23),*range(91,133)]
    xy=data[:,inds,:2]
    xy=gaussian_filter1d(median_filter(xy,size=(3,1,1),mode='nearest'),.66,axis=0,mode='nearest')
    # Stabilize pan and frame each source without changing its screen direction.
    center=xy[:,7:9].mean(1)
    floor=xy[:,11:13,1].max(1)
    mid=gaussian_filter1d(center[:,0],13,mode='nearest')
    mid=.80*mid+.20*np.median(mid)
    length=np.percentile(floor-xy[:,0,1],80)
    y0=np.median(floor)-.48*length
    offset=np.column_stack([mid,np.full(len(xy),y0)])
    xy=(xy-offset[:,None,:])*min(1580,885/max(.45,length))+[930,543]
    # Same 30 Hz time base as the VMD. The raw 15 Hz observations are kept
    # separate from the rig corrections so the overlay remains independent.
    t=(np.arange(c['frames'])+round(c['offset']*30))*.5
    f=np.minimum(np.floor(t).astype(int),len(xy)-1)
    z=xy[f]+(t-f)[:,None,None]*(xy[np.minimum(f+1,len(xy)-1)]-xy[f])
    return base64.b64encode(np.rint(z*2).astype('<i2').tobytes()).decode()
def report(catalog):
    out=[]
    for c in catalog:
        d=WD/str(c['id'])
        data=json.loads((WD/'renders'/('polish3' if c['id']==3 else 'render'+str(c['id']))/'facts.json').read_bytes())
        assert c['hash']==data['hash']==(d/'video.hash').read_text()
        a=np.array(data['trace']).reshape(-1,28,3)[:c['frames']]
        assert np.isfinite(a).all() and len(a)==c['frames']
        def low(x,y):
            return round(float(1000*np.min(np.linalg.norm(a[:,x,None]-a[:,None,y],axis=-1))),1)
        out.append({'舞目':c['title'],'帧数':len(a),'秒数':round(len(a)/30,3),'SHA256':c['hash'],
          '双膝（毫米）':low([24],[25]),'两脚（毫米）':low([4,10],[5,11]),'手腕（毫米）':low([2],[3])})
    dump(LIB/'实机检查.json',{'说明':'小可爱实机每帧测量的骨点最小距离，用于寻找相撞风险。骨点不能代表服装、头发、指尖或皮肤表面。','数据':out})
def publish():
    for folder in ['舞蹈VMD','审片素材']:(LIB/folder).mkdir(parents=True,exist_ok=True)
    cat=[clip(k) for k in range(1,7)]
    dump(LIB/'审片素材/片单.json',cat)
    lines=['小可爱 15　热门舞蹈翻跳审片','',
      '逐段对照公开翻跳，按小可爱深蓝鲸女仆·灵动呆毛 PMX 骨架适配。仅供内部翻跳审片和研究，未取得原创编舞权属或商用授权。',
      '画面以每秒 15 次进行关节检测，按 30 fps 求解和检查。单机位深度、遮挡、手指朝向及剪辑间隙存在推断。审片骨架用于检查时点和方向。',
      '保留实际参考视频中的左右方向。镜面版可能与原编舞者自身左右相反。不含原片、音乐或角色模型。','']
    for c in cat:
        lines += [f"{c['id']:02d}  {c['title']}  ·  {c['artist']}  ·  {c['frames']/30:.2f} 秒",c['author']+'  '+c['source'],c['note'],'']
    (LIB/'来源与适配.txt').write_text('\n'.join(lines),encoding='utf8')
    page=(HERE/'index.html').read_text(encoding='utf8').replace('__CATALOG__',json.dumps(cat,ensure_ascii=False)).replace('__TRACKS__',json.dumps([track(c) for c in cat]))
    (LIB/'动作审片.html').write_text(page,encoding='utf8')
    if '--draft' in sys.argv:return
    report(cat)
    pack=LIB/'热门舞蹈复现-15.zip'
    with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in ['来源与适配.txt','实机检查.json','审片素材/片单.json',*(c['file'] for c in cat)]:
            z.write(LIB/name,name)
    with zipfile.ZipFile(pack) as z:
        assert z.testzip() is None
        for c in cat:assert hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash']
    print('verified',sum(c['frames'] for c in cat),'frames, archive',pack.stat().st_size)
if __name__=='__main__':publish()
