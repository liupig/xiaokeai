"""Review only. The previous rooms, their feedback and the live library are read-only."""
import base64, hashlib, json, subprocess
from zipfile import ZipFile, ZIP_DEFLATED
from media10 import HERE, WD, FILES, LIBRARY, BASE, read, render, WORK

ORDER='080 209 211 103 216 143 198 214 154 243 052 082 085 148 197 217 S197 S198 136 158 191 236 057 061 067 069 070 076 079 081 098 099 104 107 108 111 134 145 150 152 156 157 167 168 170 204 206 212 213 227 240 242 250 256'.split()
ORDER.append('S195')
BACK=set('057 061 067 069 070 076 079 081 098 099 103 104 107 108 111 134 145 150 152 154 156 157 167 168 170 204 206 212 213 216 227 240 242 243 250 256'.split())
PALMS=set('052 136 143 158 191 236'.split())
START={'080':28,'209':42,'211':32,'082':28,'085':70,'148':32,'197':99,
       '198':58,'S197':99,'S198':58,'214':45,'217':77}
LABELS={
    '209':'抬肘后让前臂围出两侧弧线，手指在发顶上方弯下相接，减小手腕侧折。',
    '211':'指尖和拇指先在胸前合拢，再一起向前递出，手臂伸展时继续保持心形。',
    '214':'保留邀请对方补另一半的停顿，把张开的手掌收成半颗心。',
    '198':'先用一只手画出半心，再让食指和拇指分别接上另一半。',
    '197':'跟着对方的节拍举起手，手指轻弯，拇指和食指勾出半心。'
}


def catalog():
    rows={r['key']:r for r in read(WD/'build/index.json')}
    assert len(rows)==len(ORDER)==55 and set(rows)==set(ORDER)
    clips=[]
    for k in ORDER:
        old=BASE[k]
        group='背手' if k in BACK else '合掌' if k in PALMS else '双手比心'
        if k=='S195':
            group='坐姿备选'
            hint='保留猜手和挥手，放缓左手落回膝边时的转向。'
        elif k in BACK:
            hint='背面近景隐藏了长发，方便检查手指和裙摆。手先绕开裙摆再收向背后。全景保留正常发型。'
        elif k in PALMS:
            hint='让掌心相对、四指顺着手掌并拢，避免两边指尖互相穿过。'
        else:
            hint=LABELS.get(k.lstrip('S'),'两手在胸前合成一颗心。食指弯出上弧，拇指相接形成下方的尖角。')
        # The renderer saved the actual poster frame with each job.
        spec=read(WD/'renders'/('a-'+k)/'facts.json')['job']
        f=next(int(i)for i,v in spec['shots'].items()if 'pose' in v)
        start=START.get(k, max(0,f-28) if k in PALMS else 0)
        if k=='S195':
            start=194
        if k=='S197':
            hint+=' 挥手后放缓右手落回膝边的速度。'
        clips.append(dict(key=k,id=old['id'],title=old['title'],family=old['family'],frames=old['frames'],
                          group=group,heart=group=='双手比心',back=k in BACK,peak=f,begin=start,
                          action='本次调整',titleHint=hint,ver=old['ver'],prior=old['hash'],
                          hash=rows[k]['hash'],src=f'逐段对照/{k}.mp4'))
    return clips


def photo(file,side=None):
    raw=file.read_bytes() if not side else subprocess.check_output(
        ['ffmpeg','-v','error','-i',str(file),'-vf',f'scale={side}:{side}',
         '-f','image2pipe','-vcodec','mjpeg','-q:v','3','pipe:1'])
    return 'data:image/jpeg;base64,'+base64.b64encode(raw).decode('ascii')


def page(clips):
    rows=[]
    for c in clips:
        d=WD/'renders'/('b-'+c['key'])
        r=dict(c,poster=photo(d/'pose.jpg',146))
        if c['back']:
            r['natural']=photo(d/'rear.jpg',456)
        rows.append(r)
    html=render(rows)
    size=str(len(clips))
    changes=[
        ('标记复审 07','全库复查 10'),('小可爱 07','小可爱 10'),('xiaokeai-review-07','xiaokeai-review-10'),('-07-','-10-'),
        ('06　原标记版','修订前'),('07　修订版','10　修订后'),
        ('第六版与第七版对照视频','本次复查的对照视频'),
        ('左侧是你上次标记的版本，右侧是修订版。','全库共 283 段，这里只列出调整过的 55 段。左边是各段上次试播，右边是本次修订。'),
        ('点击“原标记”回到上次标记的时刻','点击“看过渡”从动作准备阶段播放'),
        ('18 个主动作和 3 个坐姿备选','52 个主动作和 3 个坐姿备选'),
        ('max="21"',f'max="{size}"'),('>21</span>',f'>{size}</span>'),
        ('<button id="at06" title="暂停并定位到第六版标记时间"></button>',
         '<button id="approach" title="从动作准备阶段开始播放">看过渡</button>'),
        ("  $('at06').textContent='原标记 '+m.at06.toFixed(3)+' s';",'  setupTake(m);'),
        ("$('at06').onclick=()=>{video.pause();jump(active.at06);};","$('approach').onclick=()=>{jump(active.begin/30);start();};"),
        ('data-group="盘腿" aria-pressed="false">盘腿','data-group="双手比心" aria-pressed="false">双手比心'),
        ('data-group="指尖心" aria-pressed="false">指尖心','data-group="背手" aria-pressed="false">背手'),
        ('data-group="双手心" aria-pressed="false">双手心','data-group="合掌" aria-pressed="false">合掌'),
        ("  if(group==='盘腿')return m.floor;","  if(group===m.group)return true;"),
        ("  if(group==='指尖心')return m.small;",""),('return m.id===209||m.id===215;','return false;'),
        ('<button id="expand"','<button id="natural" hidden>背面原发型</button><button id="expand"'),
        ('<dialog id="guide">','<dialog id="rearShot"><button id="closeRear">关闭</button><strong>背面定格 · 正常发型</strong><img alt="修订后保留长发的背面" id="rearImage"></dialog><dialog id="guide">'),
        ('</style>','''#natural{position:absolute;left:calc(50% + 14px);bottom:12px;background:#fffffff0;color:#4836bf;font-size:.84rem;padding:7px 10px;border-radius:9px;z-index:1}
        .viewer:has(#marker:not([hidden])) #natural{bottom:32px}
        #rearShot{margin:auto;border:none;padding:18px;border-radius:16px;width:min(96vw,516px)}
        #rearShot img{width:100%;display:block;border-radius:12px;margin-top:14px}
        #rearShot::backdrop{background:#10133466}#closeRear{float:right;color:#493dc3}
        .take-label{font-size:clamp(11px,1.48cqw,14px)}
        @media(max-width:720px){#natural{font-size:12px;bottom:6px;left:calc(50% + 7px)}.take-label{padding:4px 6px}}
        </style>'''),
        ('void init();',(HERE/'take.js').read_text(encoding='utf8')+'\nvoid init();')]
    for a,b in changes:
        assert a in html,a
        html=html.replace(a,b)
    return html


def pack(clips):
    changed={r['key']:r for r in read(WD/'build/index.json')}
    for selections,filename in [(ORDER,'仅修订-55段.zip'),(list(BASE),'原创动作全库-283段.zip')]:
        index=[]
        with ZipFile(LIBRARY/filename,'w',ZIP_DEFLATED) as z:
            for k in selections:
                c=BASE[k];item=changed.get(k)
                path=WD/'build'/item['file'] if item else WORK/c['path']
                data=path.read_bytes()
                digest=hashlib.sha256(data).hexdigest()
                assert digest==(item or c)['hash']
                v='10' if item else c['ver']
                name=('坐姿备选/' if k.startswith('S') else '主动作/')+v+'·'+path.name
                z.writestr(name,data)
                index.append(dict(key=k,title=c['title'],file=name,version=v,frames=c['frames'],hash=digest))
            z.writestr('动作索引.json',json.dumps(index,ensure_ascii=False,indent=2))
            if len(selections)==len(ORDER):
                z.writestr('修订说明.json',json.dumps(clips,ensure_ascii=False,indent=2))


def main():
    clips=catalog()
    FILES.mkdir(parents=True,exist_ok=True)
    (FILES/'片单.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2),encoding='utf8')
    (LIBRARY/'动作审片.html').write_text(page(clips),encoding='utf8')
    src=LIBRARY.parent/'指尖和脚踝复审-09/启动审片.cmd'
    cmd=src.read_text(encoding='ascii').replace(r'review09\serve09.py',r'review10\serve10.py')
    assert 'review10' in cmd
    (LIBRARY/'启动审片.cmd').write_text(cmd,encoding='ascii')
    pack(clips)
    print(LIBRARY)


if __name__=='__main__':
    main()
