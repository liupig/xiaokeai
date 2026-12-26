from prepare import *
import base64
if __name__=='__main__':
    old=load(LIBRARY.parent/'舞蹈动作取样-11/审片素材/片单.json')
    rows=load(WORK/'approved.json')
    for c in rows:
        ref=old[c['ref']-1]
        c.update(source=ref['source'],refFrames=ref['frames'])
    save(MEDIA/'片单.json',rows)
    decisions=load(HERE/'decisions.json')
    assert {i+1 for i,c in enumerate(decisions)if c[0]=='底模'}=={c['ref'] for c in rows}
    for c in rows:
        src=WORK/'renders'/('final'+str(c['slot']))/f"frame{c['peak']}.jpg"
        jpg=sp.check_output(['ffmpeg','-v','error','-i',str(src),'-vf','crop=450:450:95:5,scale=132:132','-frames:v','1','-q:v','3','-f','mjpeg','-'])
        c['thumb']='data:image/jpeg;base64,'+base64.b64encode(jpg).decode()
    glb=base64.b64encode((LIBRARY/'动作人台.glb').read_bytes()).decode()
    data=json.dumps(dict(rows=rows,decisions=decisions,glb=glb),ensure_ascii=False).replace('</','<\\/')
    app=(WORK/'app.js').read_text(encoding='utf8').replace('</script','<\\/script')
    page=(HERE/'index.html').read_text(encoding='utf8').replace('__DATA__',data).replace('__APP__',app)
    (LIBRARY/'动作审片.html').write_text(page,encoding='utf8')
    shutil.copyfile(HERE.parent/'originals/revision12/motifs.json',LIBRARY/'动作参数.json')
    shutil.copyfile(HERE.parents[1]/'frontend/node_modules/three/LICENSE',MEDIA/'Three-LICENSE.txt')
    reason=[f"{i:02}  {old[i-1]['title']}  ·  {kind}  ·  {title}\n{why}" for i,(kind,title,why) in enumerate(decisions,1)]
    (LIBRARY/'原舞16段取舍.txt').write_text('\n\n'.join(reason),encoding='utf-8-sig')
    print('Published', len(page), 'characters')
