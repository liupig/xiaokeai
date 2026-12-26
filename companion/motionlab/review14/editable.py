"""Build an offline editable take and check that it reproduces the reviewed VMD."""
import hashlib, sys, subprocess, tempfile, zipfile
from pathlib import Path
import scipy
from pack import HERE,LIB,WORK,RENDER,write,json,np

def report():
    meta,=json.loads((LIB/'审片素材/片单.json').read_bytes())
    facts=json.loads((RENDER/'facts.json').read_bytes())
    digest=hashlib.sha256((LIB/meta['file']).read_bytes()).hexdigest()
    assert digest==facts['hash']==meta['hash']
    a=np.array(facts['trace']).reshape(-1,len(facts['job']['points']),3)[:1970]
    assert np.isfinite(a).all() and len(a)==1970
    def gap(i,j):return np.linalg.norm(a[:,i]-a[:,j],axis=-1)
    def low(i,j):return round(float(gap(i,j).min())*1000,1)
    result={'舞蹈':meta['title'],'参考':meta['source'],'SHA256':digest,
            '模型':'深蓝鲸女仆·灵动呆毛 PMX','机位':['正面','斜侧面'],'画面':'1080 × 1080 / 30 fps',
            '检查帧数':len(a),'计量说明':'在小可爱运行时按帧采样骨点，最小间距用于排查相撞风险。骨点不代表服装或皮肤表面。',
            '最小距离（毫米）':{'左右膝':low(24,25),'左右脚踝':low(4,5),'左右前脚掌':low(10,11),'左右腕':low(2,3)},
            '双手捏指（原片 54.8 至 56.4 秒）':{k:round(float(gap(i,j)[1440:1488].max())*1000,1)
                  for k,i,j in [('右手指尖最大间距（毫米）',12,14),('左手指尖最大间距（毫米）',13,15)]}}
    write(LIB/'实机检查.json',result)
    return meta

def editable(meta):
    originals=HERE.parent/'originals'
    def read(p):return p.read_text(encoding='utf8')
    with tempfile.TemporaryDirectory(dir=WORK) as temp:
        d=Path(temp)
        def put(name,s):(d/name).write_text(s,encoding='utf8')
        put('rig.py',read(originals/'rig.py').replace('from lower import lower_body','').replace('leg_solver=lower_body','leg_solver=None'))
        put('dance.py',read(originals/'revision13/dance.py').split('def compile_dance(')[0])
        put('motion.py',read(HERE/'motion.py').replace("WD=HERE.parent/'out/v14'","WD=HERE").replace("sys.path[:0]=[str(HERE.parent/'originals'),str(HERE.parent/'originals/revision13')]",""))
        put('arms.py',read(HERE/'arms.py'))
        # Keep just the measurements the reconstruction uses. Remove the face mesh.
        for name in ['rt','room','mp','fit0','fit1']:
            data=np.load(WORK/(name+'.npy'))
            if name=='rt':
                data[:,23:91]=0
                data[:,3:5]=0
            if name=='mp':data[:,:,:4]=0
            np.save(d/(name+'.npy'),data)
        put('重建说明.txt',f'''琵琶曲 · 加强版　翻跳动作工程
本包包含骨架测量、双臂拟合参数、手指与足部修正、导出代码、检查记录及成品 VMD。无视频、音乐或角色文件。
在本目录运行 python arms.py ，生成的动作位于 clips/1.vmd 。原成品保持不变。
验证环境为 Python {sys.version.split()[0]}、NumPy {np.__version__} 和 SciPy {scipy.__version__}，使用缓存拟合参数即可重建。
motion.py 中调整转身、重心及步伐。arms.py 中调整腕部和指尖。以原片时间为基准，起点偏移 6.80 秒。
仅供翻跳研究和内部审片，原片及编舞署名详见来源说明。
''')
        archive=LIB/'琵琶曲·翻跳·可编辑工程.zip'
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in sorted(d.iterdir()):z.write(p,p.name)
            for name in ['来源说明.txt','实机检查.json',meta['file']]:z.write(LIB/name,name)
        with tempfile.TemporaryDirectory(dir=WORK) as unpack:
            with zipfile.ZipFile(archive) as z:
                assert z.testzip() is None
                z.extractall(unpack)
            subprocess.run([sys.executable,'-X','utf8','arms.py'],cwd=unpack,check=True)
            assert (Path(unpack)/'clips/1.vmd').read_bytes()==(LIB/meta['file']).read_bytes()
        print('Standalone VMD matches',archive,archive.stat().st_size)
if __name__=='__main__':editable(report())
