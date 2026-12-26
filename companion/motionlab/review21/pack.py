"""Assemble the V21 comparison from the three measured playback takes."""
import shutil, base64
from samples import *
from measure import summary

def export():
    previous=OUT.parent/'极乐净土对齐-20'
    c=json.loads((previous/'审片素材/片单.json').read_bytes())[0]
    src={'default':HERE.parents[1]/'assets/motions/gokuraku-jodo.vmd',
         'v20':previous/c['file'],'v23':WORK/'clips/23.vmd'}
    names=['右手首','左手首','右足首','左足首','右人指先','左人指先','右親指先','左親指先','右つま先','左つま先','右中指先','左中指先','右薬指先','左薬指先','右小指先','左小指先']
    tracks={}
    hashes={}
    for id,tag in zip(('library','rough','001'),src):
        p,_,w,digest=load(tag)
        if hashlib.sha256(src[tag].read_bytes()).hexdigest()!=digest:
            raise ValueError('Trace does not match file '+tag)
        hashes[tag]=digest
        data=np.stack([p[k] for k in names],1)
        if data.shape!=(c['frames']+1,len(names),3) or not np.isfinite(data).all() or abs(data).max()>32:
            raise ValueError('Invalid positions '+tag)
        # Two unit quaternions per sample allow a hand-fixed view in addition
        # to stage-space paths. Rounding is only used for drawing, never fitting.
        turns=np.column_stack([w[s+'手首'].as_quat() for s in sides])
        packed=np.column_stack([data.reshape(len(data),-1)*1000,turns*30000])
        tracks[id]=base64.b64encode(np.rint(packed).astype('<i2').tobytes()).decode()
    measures=summary(list(src))
    media=OUT/'审片素材'
    media.mkdir(exist_ok=True,parents=True)
    (OUT/'舞蹈VMD').mkdir(exist_ok=True)
    c.update(label='关节精修',file='舞蹈VMD/极乐净土·V21.vmd',hash=hashes['v23'],
             cues=[[0,'开场合手','right'],[4.23,'翻腕收指','right'],[10.4,'蝴蝶步','feet','side'],[32.8,'换重心','feet'],
                   [74.87,'左手外翻','left'],[100.17,'食指点出','right'],[165.1,'面前指向','right'],[199.83,'脚尖落地','feet','side']],
             metrics={'before':measures['v20'],'after':measures['v23']},
             note='看 01:40 的右手，V20 五指摊开，V21 收起后三指，只伸出食指。切到蝴蝶步，侧看脚跟抬起和脚尖着地。')
    shutil.copyfile(src['v23'],OUT/c['file'])
    shutil.copyfile(HERE/'style.json',media/'手指联动与关节范围.json')
    text=json.dumps([c],ensure_ascii=False,separators=(',',':'))
    (media/'片单.json').write_text(text,encoding='utf8')
    report={'fps':30,'samples':len(data),'jointOrder':names,
            'notes':['数组依次为均值、95 分位和最大值，Min 项为最小值与对应秒数。',
                     '手腕、膝盖、脚踝、脚尖和食指尖按腰部相对位置计算，单位为厘米。掌向与脚掌朝向按世界坐标旋转差计算，单位为度。',
                     'shape 为消除手腕位置和朝向后五指指尖的平均距离差，单位为厘米。gripPct 为四指第二关节平均弯曲超过 48° 的手帧占比。',
                     'tipArc 为脚尖相对脚踝的累计路径长度，按双脚取平均，单位为米。anchored 为默认版支撑期内对应脚掌采样点水平位移，单位为毫米每帧。',
                     '这些数据只反映本曲与指定模型的对齐程度。V21 使用了本曲默认动作的逐帧姿态参考，保留真人翻跳版的身体运动，未附音乐。']}
    for label,key in zip(('默认版','V20','V21'),src):
        report[label]=dict(sha256=hashes[key],**measures[key])
    (media/'三版实测.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    html=(HERE/'index.html').read_text(encoding='utf8').replace('__CATALOG__',text).replace('__TRACKS__',json.dumps(tracks))
    (OUT/'动作审片.html').write_text(html,encoding='utf8')
    (OUT/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review21\\serve21.py"\r\n')
    print('done',len(html),hashes)
    for key in ('wrist','elbow','knee','ankle','toe','palm','shape','anchored','gripPct','tipArc'):
        print(key,*[m[key] for m in measures.values()])
if __name__=='__main__':export()
