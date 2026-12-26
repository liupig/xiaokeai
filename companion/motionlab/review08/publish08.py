"""Prepare the offline video review, plus a separate archive containing only new motions."""
import base64
from zipfile import ZipFile, ZIP_DEFLATED
import json
import hashlib
import subprocess
from media08 import HERE, WD, LIBRARY, BASE, FILES, MEDIA, read, render

# Sides are marked in screen coordinates for the reviewer, and in the rig's
# own coordinates for the animator. A frontal camera reverses viewer left/right.
LEFT = {83,149,151,196,213}
DUAL = {210,216}


def photo(data):
    return 'data:image/jpeg;base64,'+base64.b64encode(data).decode()


def prepare():
    rows = {r['key']:r for r in read(WD/'build/index.json')}
    clips = read(BASE/'审片素材/片单.json')
    assert len(clips)==21 and set(rows)=={r['key'] for r in clips}
    for clip in clips:
        key = clip['key']
        take = rows[key]
        n = clip['id']
        assert clip['frames'] == take['frames'] and clip['hash'] != take['hash']
        clip.update(hash07=clip['hash'], hash=take['hash'], action='本次调整')
        if clip['floor']:
            clip['titleHint']='膝盖向身前收，一脚折向腿内、另一脚靠前。重心略向后移，手臂从膝盖上方落下。'
        elif clip['small']:
            clip['titleHint']='食指在前，拇指在后，另外三指向掌心收拢。左右以你看画面的方向为准。'
            if n in DUAL:
                clip.update(beforeSide='双手',afterSide='双手')
            else:
                left='画面左 · 角色右手'
                right='画面右 · 角色左手'
                clip.update(beforeSide=right if n in LEFT else left,afterSide=left if n in LEFT else right)
        elif n==215:
            clip['titleHint']='拇指对齐心尖，食指和其他三指沿上方弧线逐层收拢。'
        else:
            clip['titleHint']='两臂举过头顶，让指尖下落、拇指靠近手掌。'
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
        ref += f'<img id="{key}Sample" alt="" hidden src="{photo((WD / ("renders/"+key+"-ref/pose.jpg")).read_bytes())}">'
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
    changes = [('标记复审 07','手型与盘腿 08'),('xiaokeai-review-07','xiaokeai-review-08'),
               ('小可爱 07','小可爱 08'),('-07-','-08-'),
               ('06　原标记版','07　上次试播'),('07　修订版','08　本次修订'),
               ('第六版与第七版','第七版与第八版'),('左侧是你上次标记的版本，右侧是修订版。','左侧为第七版，右侧为第八版。'),
               ('上一次按下标记的位置','06 版的原标记位置'),('上次标记的时刻','06 版的原标记时刻'),
               ('<dialog id="guide">',ref+'<dialog id="guide">'), ('</style>',css+'</style>'),
               ('<button id="expand"','<button id="showRef">默认参考</button><button id="expand"'),
               ("  $('clipId').textContent=m.key;", "  showSides(m); $('clipId').textContent=m.key;"),
               ('void init();',(HERE/'reference.js').read_text(encoding='utf8')+'\nvoid init();')]
    for a,b in changes:
        html=html.replace(a,b)
    assert 'showSides(m);' in html and 'xiaokeai-review-08' in html
    return html


def main():
    clips=prepare()
    FILES.mkdir(parents=True,exist_ok=True)
    (FILES/'片单.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2),encoding='utf8')
    (LIBRARY/'动作审片.html').write_text(page(clips),encoding='utf8')
    cmd=(BASE/'启动审片.cmd').read_text(encoding='ascii').replace(r'review07\serve.py',r'review08\serve08.py')
    assert 'review08' in cmd
    (LIBRARY/'启动审片.cmd').write_text(cmd,encoding='ascii')
    with ZipFile(LIBRARY/'修订动作-08-21段.zip','w',ZIP_DEFLATED) as z:
        for item in read(WD/'build/index.json'):
            source=WD/'build'/item['file']
            raw=source.read_bytes()
            assert hashlib.sha256(raw).hexdigest()==item['hash']
            folder='坐姿挥手' if item['key'].startswith('S') else '主动作'
            z.writestr(f'{folder}/08·{source.name}',raw)
        z.write(FILES/'片单.json','审片索引.json')
    print(LIBRARY)


if __name__=='__main__':
    main()
