"""Create an isolated review room and a VMD-only download. No videos or music in the ZIP."""
from common import *
import re,subprocess,shutil,zipfile
from concurrent.futures import ThreadPoolExecutor
def media(c):
    if not c['source']:return ''
    video=re.search('BV[a-zA-Z0-9]+',c['source'])[0]+'.mp4'
    relative=f"v{c['track']}/ref/{video}"
    src=RUN.parent/relative
    probe=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_entries','stream=codec_type,codec_name','-of','json',str(src)]))
    video=probe['streams']
    if len(video)!=1 or video[0]['codec_type']!='video':raise ValueError(relative)
    if video[0]['codec_name']=='hevc':
        # Chromium may lack a platform HEVC decoder. Keep timestamps and
        # resolution, using a silent, local H.264 proxy for review only.
        dest=RUN/'proxy'/src.name;dest.parent.mkdir(exist_ok=True)
        if not dest.exists() or dest.stat().st_mtime<src.stat().st_mtime:
            tmp=dest.with_suffix('.part.mp4')
            args=['ffmpeg','-loglevel','error','-y','-threads','3','-i',str(src),'-map','0:v:0','-an','-pix_fmt','yuv420p','-fps_mode','passthrough']
            tail=['-movflags','+faststart',str(tmp)]
            if subprocess.call(args+['-c:v','h264_nvenc','-preset','p3','-cq','20']+tail):
                subprocess.run(args+['-c:v','libx264','-threads','3','-crf','20','-preset','veryfast']+tail,check=True)
            tmp.replace(dest)
        relative=dest.relative_to(RUN.parent).as_posix()
    return relative
def build():
    view=DEST/'审片素材'
    files=DEST/'舞蹈VMD'
    files.mkdir(exist_ok=True,parents=True)
    tracks=view/'轨迹';tracks.mkdir(exist_ok=True,parents=True)
    catalog=[];stats=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        refs=list(pool.map(media,items.values()))
    for i,c in items.items():
        check=json.loads((RUN/'qa'/f'{i}.json').read_bytes())
        stats.append(check)
        a={k:c[k] for k in ['id','key','title','frames','source','offset','upper','batch','group']}
        a['artist']=c.get('artist') or '原创短舞'
        a['author']=c.get('author','')
        a['label']=c.get('label') or c.get('style','编舞版')
        a['video']=refs[i-1];a['reverse']=i in (2,6,8)
        a['fps']=30
        a['file']='舞蹈VMD/'+str(i).zfill(2)+'·'+c['title'].replace(' · ','·')+'·V22.vmd'
        a['previous']=c['old'].relative_to(DEST.parent).as_posix()
        a['hash']=check['hash'];a['metrics']={k:check[k] for k in ['before','after']}
        if c.get('warp'):a['warp']=c['warp']
        cues=[[round(t/30,4),label,focus,view] for t,label,focus,view in check['cues']]
        more={1:[[4.23,'翻腕收指','right','front'],[10.4,'蝴蝶步','feet','side'],[100.17,'食指点出','right','front']],3:[[169.43,'低位落步','feet','side']],12:[[4.2,'单膝起身','feet','side']],16:[[48.6,'指尖轮拨','right','front']]}
        cues.extend(more.get(i,[]))
        if c['source']:
            for t,label,*_ in c.get('cues',[]):
                if t<c['frames']/30 and all(abs(t-v[0])>1.55 for v in cues):cues.append([t,label,'all','front'])
        a['cues']=sorted(cues)
        text={1:'可切换默认库、单人翻跳原片和 V21。重点看 01:40 的食指与翻腕。',3:'低位转身时重新计算了落脚高度，重点看 02:49 的鞋底和屈膝。',5:'原片仅拍到上半身。手部跟随原片，腿部沿用站姿并调整支撑。',12:'检查 00:04 单膝动作的后脚落点和起身过渡。',16:'保留原来的轮拨手型，微调腕部过渡。'}
        a['note']=text.get(i,('参考原片关节轨迹。'+c.get('focus','可在局部视图里开启轨迹，逐帧检查手指和脚尖。')) if c['source'] else '保留原创短舞的编排和节拍，调整手指开合、转腕及脚尖起落。')
        src=RUN/'clips'/f'{i}.vmd'
        if hashlib.sha256(src.read_bytes()).hexdigest()!=a['hash'] or hashlib.sha256(c['old'].read_bytes()).hexdigest()!=c['hash']:raise ValueError('Hash '+str(i))
        shutil.copyfile(src,DEST/a['file'])
        catalog.append(a)
    for data in (RUN/'tracks').glob('*.bin'):shutil.copyfile(data,tracks/data.name)
    raw=json.dumps(catalog,ensure_ascii=False,separators=(',',':'))
    (view/'片单.json').write_text(raw,encoding='utf8')
    (view/'全曲实测.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    html=(DIR/'index.html').read_text(encoding='utf8').replace('__CATALOG__',raw)
    (DEST/'动作审片.html').write_text(html,encoding='utf8')
    (DEST/'启动审片.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0..\\.."\r\n"backend\\.venv\\Scripts\\python.exe" -X utf8 "motionlab\\review22\\serve22.py"\r\n')
    target=DEST/'舞蹈关节精修-22.zip'
    with zipfile.ZipFile(target.with_suffix('.tmp'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for c in catalog:z.write(DEST/c['file'],c['file'])
        z.writestr('来源与版本.txt','小可爱 · 舞蹈关节精修 V22\n24 支按翻跳参考重建，3 支为原创短舞。翻跳编舞及原片权利归各自权利人。仅含无声动作，不含模型、原片或歌曲。\n\n'+'\n'.join(c['title']+'　'+(c['source'] or '原创短舞') for c in catalog))
    target.with_suffix('.tmp').replace(target)
    print('packed',len(catalog),sum(c['frames'] for c in catalog),target.stat().st_size)
if __name__=='__main__':build()
