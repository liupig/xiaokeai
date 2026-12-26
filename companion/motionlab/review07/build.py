"""Build a separate 07 screening room and a review-only VMD archive."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

from encode import HERE, WD, BASE, LIBRARY, FILES, MEDIA, read

ROOM = HERE.parent / 'review06'
ORDER = '124 081 215 209 264 083 084 149 150 151 152 196 199 210 212 213 216 218 S124 S199 S264'.split()
PEAKS = {124: 111, 264: 127, 84: 62, 196: 132, 199: 111, 209: 76, 215: 89,
         216: 84, 212: 55, 213: 95, 210: 62}
HEADER = """<div class="takebar">
  <div class="take-title"><span id="clipId"></span><h2 id="clipTitle"></h2><span hidden id="clipType"></span><span hidden id="trial"></span></div>
  <div class="compare-tools">
    <button id="at06" title="暂停并定位到第六版标记时间"></button>
    <button id="pose" title="暂停并放大动作成形的瞬间">看定格</button>
    <div class="view-switch" role="group" aria-label="切换景别">
      <button id="wide" aria-pressed="false">全景</button>
      <button id="detail" aria-pressed="true">近景</button>
    </div>
  </div>
</div>
<div class="stage" id="stage">
  <div class="pair detail" id="pair">
    <video id="screen" playsinline muted preload="auto" disablepictureinpicture aria-label="同步对照，点击播放或暂停"></video>
  </div>
  <span class="take-label">06　原标记版</span><span class="take-label new">07　修订版</span>
  """


def catalog():
    flags = read(BASE/'审片记录/动作审核.json')['entries']
    old = {r['key']:r for r in read(BASE/'审片素材/片单.json')}
    new = {r['key']:r for r in read(WD/'build/index.json')}
    assert set(ORDER) == set(new) and len(ORDER) == 21
    clips = []
    for key in ORDER:
        prev, item = old[key], new[key]
        assert flags[key]['flagged'] and flags[key]['hash'] == prev['hash'] != item['hash']
        n = prev['id']
        floor = n in (124,264)
        hint = {
            209: '抬高腕部，让双手沿弧线向内下方合拢，留出心形凹口。',
            215: '剪刀手合拢后，食指围出上弧，拇指收成心尖。'
        }.get(n, '双膝向前弯曲，两只脚前后错开，手掌绕开膝盖再收回。' if floor else
              '拇指和食指交叉，另外三指分开弯曲。手臂放下前先松开指尖。')
        if key=='S199':
            hint = '第二次举起指尖心后再松开手指，接着挥手回应。'
        clip = {k:prev[k] for k in ('key','id','group','family','title')}
        if key[0]=='S':
            clip['title'] += ' · 挥手'
        clip.update(frames=item['frames'], peak=PEAKS.get(n,prev['peak']), floor=floor, heart=not floor,
                    small=not floor and n not in (209,215), titleHint=hint, action='修订说明',
                    at06=flags[key]['atSec'], hash=item['hash'], hash06=prev['hash'], src=f'逐段对照/{key}.mp4')
        clips.append(clip)
    return clips


def read_text(path):
    return path.read_text(encoding='utf8')


def render(clips):
    template = read_text(ROOM/'index.html')
    template = template[:template.index('<div class="stage"')] + HEADER + template[template.index('<button id="expand"'):]
    template = (template.replace('小可爱 06','标记复审 07').replace('283','21')
                .replace('编排说明','改了哪里').replace('第六版预览视频','第六版与第七版对照视频')
                .replace('264 个主动作和 19 个坐姿备选','18 个主动作和 3 个坐姿备选')
                .replace('点击播放可按列表顺序看完一轮。','左侧是你上次标记的版本，右侧是修订版。切换全景和近景时，播放位置保持不变。点击“原标记”回到上次标记的时刻，点击“看定格”查看关键姿势。')
                .replace('data-group="对话" aria-pressed="false">对话','data-group="盘腿" aria-pressed="false">盘腿')
                .replace('data-group="闲置" aria-pressed="false">闲置','data-group="指尖心" aria-pressed="false">指尖心')
                .replace('data-group="比心" aria-pressed="false">比心','data-group="双手心" aria-pressed="false">双手心'))
    script = read_text(ROOM/'review.js').replace('-06','-07').replace('小可爱 06','小可爱 07')
    script = script.replace("let startId='001'", "let startId=clips[0].key")
    script = script.replace("  if(group==='比心' ? (!m.heart||m.group==='坐姿备选') : group!=='全部'&&group!==m.group)return false;",
                            "  if(!groupMatches(m))return false;")
    script = script.replace("  video.poster=m.poster;", "  $('at06').textContent='原标记 '+m.at06.toFixed(3)+' s';")
    script = script.replace("  $('elapsed').textContent=fmt(t);", "  $('elapsed').textContent=primed?'预览':fmt(t);")
    script = script.replace("void init();",read_text(HERE/'compare.js')+"\nvoid init();")
    assert 'if(!groupMatches(m))' in script and 'viewDetail(true)' in script
    style = read_text(ROOM/'style.css') + '\n' + read_text(HERE/'compare.css')
    payload = json.dumps(clips,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    return template.replace('/*APP_STYLE*/',style).replace('/*APP_SCRIPT*/',script).replace('__CLIPS__',payload)


def main():
    FILES.mkdir(parents=True,exist_ok=True)
    clips=catalog()
    (FILES/'片单.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2),encoding='utf8')
    for clip in clips:
        key=clip['key']
        image = WD / f"renders/b-{key}/pose.jpg"
        jpeg = subprocess.check_output(['ffmpeg','-v','error','-i',str(image),'-vf','scale=146:146',
                                        '-f','image2pipe','-vcodec','mjpeg','-q:v','3','pipe:1'])
        clip['poster']='data:image/jpeg;base64,'+base64.b64encode(jpeg).decode()
    (LIBRARY/'动作审片.html').write_text(render(clips),encoding='utf8')
    cmd = read_text(BASE/'启动审片.cmd').replace('review06','review07')
    assert 'review07' in cmd
    (LIBRARY/'启动审片.cmd').write_text(cmd,encoding='ascii')
    with ZipFile(LIBRARY/'标记动作-07-21段.zip','w',compression=ZIP_DEFLATED) as z:
        for item in read(WD/'build/index.json'):
            raw=(WD/'build'/item['file']).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==item['hash']
            vmd=Path(item['file'])
            folder='坐姿挥手' if item['key'].startswith('S') else '主动作'
            z.writestr(f'{folder}/07·{vmd.name}',raw)
        z.write(FILES/'片单.json','审片索引.json')
    print('Built',LIBRARY)


if __name__ == '__main__':
    main()
