"""Build the local review and two independent archives from validated stage traces."""
from bones import *
from zipfile import ZipFile, ZIP_DEFLATED
import sys, shutil, tempfile, subprocess, base64

focus=[
 '看换镜前后重心是否连贯，约 65 秒处的离画动作仍有推断。',
 '看猫爪起落时手腕的收势和手指依次松开。',
 '看单膝起身时的膝盖方向和重心。',
 '看背身起势后两次快转，留意手腕和肩膀的先后关系。',
 '看手臂交叉时两手的距离，以及从定格转回摆动的节奏。',
 '重点复核 19–26、74–86、132–144 秒及尾声。屏风和长裙遮挡较多，折扇动作按徒手适配。',
 '看 47–50 秒指圈和 57 秒转身收脚。转动到侧面可以检查手臂离身体的距离。',
 '看大幅左右摇摆时，手臂和指尖能否顺着身体带出去。',
 '看侧行和尾段转身时脚踝的落点。',
 '看开头两秒和靠近镜边的挥手动作。镜中重叠处手型有推断。',
 '看俯身回弹时头颈的跟随，以及手臂回收的力度。',
 '看换脚时的支撑和转腕收势。宽裤遮住的脚步有推断。',
 '左右滑步保留脚的横移。看下蹲、抬脚和换边时膝盖的方向。',
 '转到背面检查背手距离，再看滑步和结束手势。',
 '看摆胯、抬膝和手势切换时重心是否顺畅。']
notes="""小可爱 · V17 精修翻跳 | 15 支 | 30 fps

适配深蓝鲸女仆·灵动呆毛 PMX。保留 V16 每段原来的时长、镜面方向和起止点。
按动作调节躯干、肩肘、手腕和指尖的跟随，用腿部反解稳定落脚，区别滑步、转身和支撑。
参考资料均来自 V16。单机位看不到的深度、身体背面、手指和遮挡段包含估计。
以下动作属于翻跳适配，精修不能确立原编舞权属或商用许可。独立于系统默认和原创动作库。
未附原视频、音乐或模型。节奏检测以画面动作为依据，无法确认音乐拍点。
检查覆盖每支舞全长的关节轨迹，物理效果另作抽看。骨点距离不能排除皮肤、衣物和头发穿插。
请特别复核《一折暗香来》的道具遮挡和尾声。详细来源和原始选段附后。

"""
glossary={
 'angles':'V17 按骨骼组给出逐帧局部旋转最大角度（度）、骨名和帧号，用于筛查突然扭转。固定姿势除外，动态旋转按两帧间的曲线采样。',
 'weak / peakChecks':'弱相关窗口的起止帧和相关性，以及相对 V16 速度峰值偏移超过两帧的位置。时间从第 0 帧开始，属于复核提示。',
 'base / polished':'同一角色、同一舞台播放器的 V16 与 V17。按 30 fps 取样，末尾增加一个端点供差分。位移按舞台 1 单位等于 1 米换算。',
 'wrist / foot / knee / fingers':'腕、踝、膝、指尖的逐帧位移向量变化量的第 95 百分位，毫米。指尖以腕为原点。数值变小也可能代表力度减弱，需要结合幅度和画面判断。',
 'drift / drift95':'相同候选支撑帧内脚踝水平位移的均值和第 95 百分位，毫米/帧。V16 脚踝前后两帧均低于 0.123 米且速度小于 0.16 米/秒，含可能有意的小幅移动。',
 'armRange / stepRange':'肩至腕、腰至脚踝的空间距离第 95 百分位，毫米。反映伸展程度。',
 'gap / at':'最小骨点间距（毫米）及从 0 开始的帧号。依次为两腕、两膝、左右踝与足尖、手与头。属于复核提示。',
 'timing':'与原片二维腕踝相对速度对照，lag 为 ±6 帧搜索范围内全片最佳偏移，corr 为对应相关性。每 45 帧检查 90 帧窗口，uncertain 为相关性不高于 0.48 的窗口数，local90 为其他窗口绝对偏移的第 90 百分位，worst 为最低相关窗口中心秒数。relative 使用 V16 作基准。',
 'peaks / within1 / within2':'V16 四肢相对速度曲线的显著局部峰数及 V17 在前后 5 帧内最高点相差至多 1 或 2 帧的次数。与音频无关。'}
def dump(v):
    return json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)
def write(name,s):
    (LIB/name).write_text(s, encoding='utf8')
def build():
    (LIB/'审片素材').mkdir(exist_ok=True,parents=True)
    (LIB/'舞蹈VMD').mkdir(exist_ok=True)
    report=json.loads((WD/'quality.json').read_bytes())
    assert len(report)==len(catalog)==len(focus)==15
    review=[]
    for c,q,n in zip(catalog,report,focus):
        i=c['id']
        src=WD/'clips'/f'{i}.vmd'
        assert q['id']==i and q['frames']==c['frames'] and hashlib.sha256(src.read_bytes()).hexdigest()==q['hash']
        name='舞蹈VMD/'+f"{i:02d}·{c['title'].replace(' ','')}·精修.vmd"
        shutil.copyfile(src,LIB/name)
        review.append(dict(c,file=name,focus=n,baseHash=c['hash'],hash=q['hash'],qa=q))
    write('审片素材/片单.json',dump(review))
    write('精修检查.json',dump({'说明':glossary,'数据':report}))
    write('来源与适配.txt',notes+(BASE/'来源与适配.txt').read_text('utf8'))
    s=(BASE/'动作审片.html').read_text('utf8')
    tracks=json.JSONDecoder().raw_decode(s.split('tracks=',1)[1])[0]
    assert len(tracks)==len(review)
    for t,c in zip(tracks,review):
        assert len(base64.b64decode(t))==c['frames']*244
    page=(HERE/'index.html').read_text('utf8').replace('__CATALOG__',json.dumps(review,ensure_ascii=False)).replace('__TRACKS__',json.dumps(tracks))
    write('动作审片.html',page)
    (LIB/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review17\\serve17.py"\r\n')
    if '--page' in sys.argv:return
    with ZipFile(LIB/'舞蹈精修-17.zip','w',ZIP_DEFLATED,compresslevel=4) as z:
        for c in review:z.write(LIB/c['file'],c['file'])
        for name in ['来源与适配.txt','精修检查.json']:z.write(LIB/name,name)
    with ZipFile(LIB/'舞蹈精修-17.zip') as z:
        for c in review:assert hashlib.sha256(z.read(c['file'])).hexdigest()==c['hash']
    with ZipFile(LIB/'动作工程-17.zip','w',ZIP_DEFLATED,compresslevel=4) as z:
        code=(HERE/'bones.py').read_text('utf8').replace("WD=HERE.parent/'out/v17'","WD=HERE").replace("BASE=HERE.parents[1]/'artifacts/历年热门舞蹈-16'","BASE=HERE/'input'")
        z.writestr('bones.py',code)
        for name in ['skeleton.json','polish.py','contact.py']:z.write(HERE/name,name)
        for name in ['来源与适配.txt','精修检查.json']:z.write(LIB/name,name)
        z.write(BASE/'审片素材/片单.json','input/审片素材/片单.json')
        for c in catalog:z.write(BASE/c['file'],'input/'+c['file'])
        import scipy
        z.writestr('requirements.txt',f'numpy=={np.__version__}\nscipy=={scipy.__version__}\n')
        z.writestr('重建说明.txt',f"""使用 Python {sys.version.split()[0]}。解压到新目录，在该目录执行
python -m pip install -r requirements.txt
python polish.py
结果在 clips/1.vmd 至 clips/15.vmd。单独处理第 7 支可用 python polish.py 7。
input 保留 V16 动作和片单。可编辑 polish.py 的 profiles 调整每支舞的躯干跟随、伸展、末端跟随和落脚强度。
skeleton.json 是精修需要的骨骼数据。检查文件记录本次实机测量，重新生成动作不会同步更新测量结果。
工程只重建 VMD，无需视频、模型或网络服务。请保留来源与适配说明。""")
    print('Published',LIB,flush=True)
def rebuild():
    with tempfile.TemporaryDirectory(dir=WD) as tmp:
        with ZipFile(LIB/'动作工程-17.zip') as z:z.extractall(tmp)
        subprocess.run([sys.executable,'-X','utf8','polish.py'],cwd=tmp,check=True)
        for c in json.loads((LIB/'审片素材/片单.json').read_bytes()):
            assert hashlib.sha256((Path(tmp)/'clips'/f"{c['id']}.vmd").read_bytes()).hexdigest()==c['hash']
        print('15/15 rebuilt with identical digests')
if __name__=='__main__':
    if '--rebuild' in sys.argv:rebuild()
    else:build()
