from prepare import *
if __name__=='__main__':
    rows=load(MEDIA/'片单.json')
    for row,peak in zip(rows,[384,459,367]):
        src=WORK/'renders'/('final'+str(row['id']))/f'frame{peak}.jpg'
        jpg=sp.check_output(['ffmpeg','-v','error','-i',str(src),'-vf','crop=512:410:128:55,scale=360:-1','-frames:v','1','-q:v','3','-f','mjpeg','-'])
        row['thumb']='data:image/jpeg;base64,'+base64.b64encode(jpg).decode()
    data=json.dumps(rows,ensure_ascii=False).replace('</','<\\/')
    html=(HERE/'index.html').read_text(encoding='utf8').replace('__DATA__',data).replace('__APP__',(HERE/'app.js').read_text(encoding='utf8'))
    (LIB/'动作审片.html').write_text(html,encoding='utf8')
    print('Published',len(html))
