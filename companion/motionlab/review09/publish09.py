"""Prepare the offline video review, plus a separate archive containing only new motions."""
import base64
from zipfile import ZipFile, ZIP_DEFLATED
import json
import hashlib
import subprocess
from media09 import HERE, WD, LIBRARY, BASE, FILES, MEDIA, read, render

def photo(data):
    return 'data:image/jpeg;base64,'+base64.b64encode(data).decode()


def prepare():
    rows = {r['key']:r for r in read(WD/'build/index.json')}
    clips = [c for c in read(BASE/'审片素材/片单.json') if c['key'] in rows]
    assert len(clips)==19 and set(rows)=={r['key'] for r in clips}
    # Use the supplied 08 review snapshot when rebuilding this edition.
    # The old room's live records are independent from all new feedback.
    marks = read(WD/'marks08.json')['entries'] if (WD/'marks08.json').exists() else {'264':dict(flagged=True,atSec=8.89)}
    for clip in clips:
        key = clip['key']
        take = rows[key]
        assert clip['frames'] == take['frames'] and clip['hash'] != take['hash']
        mark = marks.get(key,{})
        clip.update(hash08=clip['hash'], hash=take['hash'], action='本次调整',
                    at08=mark['atSec'] if mark.get('flagged') else None)
        if clip['floor']:
            clip['titleHint']='从侧面看右脚踝。脚尖跟随小腿向前斜放，起身时脚掌逐渐放平。切到全景可以看双脚的位置。'
        else:
            clip['beforeSide']=clip['afterSide']
            clip['titleHint']='降低拇指和食指的交叉点，露出两侧指尖。看定格检查手型，切到全景看手和脸的距离。'
    clips.sort(key=lambda c: c['at08'] is None)
    return clips


def page(clips):
    for clip in clips:
        src=WD / ('renders/b-'+clip['key']) / 'pose.jpg'
        thumb=subprocess.check_output(['ffmpeg','-v','error','-i',str(src),'-vf','scale=146:146',
                                      '-f','image2pipe','-vcodec','mjpeg','-q:v','3','pipe:1'])
        clip['poster']=photo(thumb)
    html = render(clips)
    ref = """<dialog id="refDialog">
        <div class="dialog-title"><h2 id="refTitle"></h2><button id="hideRef" class="icon-btn" aria-label="关闭参考">✕</button></div>
        <img id="refFrame" alt="本机默认动作在当前模型上的实播画面"><p id="refCaption"></p>
        </dialog>"""
    for key in ['heart','floor']:
        ref += f'<img id="{key}Sample" alt="" hidden src="{photo((WD.parent / "v8" / ("renders/"+key+"-ref/pose.jpg")).read_bytes())}">'
    css = """
    #refDialog{border:none;border-radius:20px;padding:20px;width:min(530px,94vw);margin:auto;color:var(--ink)}
    #refDialog::backdrop{background:rgba(16,20,48,.45)}
    #refFrame{width:100%;max-height:58dvh;object-fit:contain;border-radius:12px;margin:.8rem auto;display:block}
    #refCaption{line-height:1.7;font-size:.92rem;color:var(--muted);margin:0}
    #refTitle{font-size:1.09rem}#hideRef{font-size:17px}
    #showRef{position:absolute;bottom:12px;left:calc(50% + 16px);background:#ffffffdc;color:#493dc3;
      border-radius:9px;padding:7px 11px;font-size:.84rem;z-index:1}
    .viewer:has(#marker:not([hidden])) :is(#showRef,.details){bottom:32px}
    .take-label{font-size:clamp(11px,1.6cqw,14px)}
    @media(max-width:720px){#showRef{font-size:.78rem;left:calc(50% + 8px);padding:6px 8px;bottom:6px}
      .take-label{padding:4px 5px}.stage #expand{width:26px;right:6px}}
    """
    changes = [('标记复审 07','指尖与脚踝 09'),('xiaokeai-review-07','xiaokeai-review-09'),
               ('小可爱 07','小可爱 09'),('-07-','-09-'),
               ('06　原标记版','08　上次试播'),('07　修订版','09　本次修订'),
               ('第六版与第七版','第八版与第九版'),('左侧是你上次标记的版本，右侧是修订版。','左侧为第八版，右侧为第九版。'),
               ('暂停并定位到第六版标记时间','暂停并定位到标记时间'),
               ('点击“原标记”回到上次标记的时刻','点击带版本号的标记回到对应时刻'),
               ("'原标记 '+m.at06.toFixed(3)", "(m.at08!=null?'08 标记 ':'06 标记 ')+(m.at08??m.at06).toFixed(2)"),
               ('jump(active.at06)', 'jump(active.at08??active.at06)'),
               ('18 个主动作和 3 个坐姿备选','16 个主动作和 3 个坐姿备选'),
               ('max="21"','max="19"'),('>21</span>','>19</span>'),
               ('<button data-group="双手心" aria-pressed="false">双手心</button>',''),
               ('<dialog id="guide">',ref+'<dialog id="guide">'), ('</style>',css+'</style>'),
               ('<button id="expand"','<button id="showRef">默认参考</button><button id="expand"'),
               ("  $('clipId').textContent=m.key;", "  showSides(m); $('clipId').textContent=m.key;"),
               ('void init();',(HERE/'reference.js').read_text(encoding='utf8')+'\nvoid init();')]
    for a,b in changes:
        html=html.replace(a,b)
    assert 'showSides(m);' in html and 'xiaokeai-review-09' in html
    return html


def main():
    clips=prepare()
    FILES.mkdir(parents=True,exist_ok=True)
    (FILES/'片单.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2),encoding='utf8')
    (LIBRARY/'动作审片.html').write_text(page(clips),encoding='utf8')
    cmd=(BASE/'启动审片.cmd').read_text(encoding='ascii').replace(r'review08\serve08.py',r'review09\serve09.py')
    assert 'review09' in cmd
    (LIBRARY/'启动审片.cmd').write_text(cmd,encoding='ascii')
    with ZipFile(LIBRARY/'修订动作-09-19段.zip','w',ZIP_DEFLATED) as z:
        for item in read(WD/'build/index.json'):
            source=WD/'build'/item['file']
            raw=source.read_bytes()
            assert hashlib.sha256(raw).hexdigest()==item['hash']
            folder='坐姿挥手' if item['key'].startswith('S') else '主动作'
            z.writestr(f'{folder}/09·{source.name}',raw)
        z.write(FILES/'片单.json','审片索引.json')
    print(LIBRARY)


if __name__=='__main__':
    main()
