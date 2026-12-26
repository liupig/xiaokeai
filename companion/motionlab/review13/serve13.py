"""Local-only short dance review. Separate catalog, format and writable directory."""
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('screen13',HERE.parent/'review06/serve.py')
room=importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)
room.LIBRARY=HERE.parents[1]/'artifacts/原创短舞-13'
room.PORT=18313
room.FORMAT='xiaokeai-dance-13'
room.TAGS=['步法','手势','重心','节奏','穿模','喜欢','其他']
basic=room.checked

def check_marks(value,clip):
    result=basic(value,clip)
    marks=value.get('marks',[])
    if not isinstance(marks,list) or len(marks)>100:raise ValueError('Too many marks')
    cleaned=[]
    for point in marks:
        if not isinstance(point,dict):raise ValueError('Invalid mark')
        frame,tag,angle,note=(point.get(k) for k in ('frame','tag','angle','note'))
        if type(frame)!=int or not 0<=frame<clip['frames'] or tag not in room.TAGS:raise ValueError('Invalid frame or tag')
        if angle not in ('front','side') or not isinstance(note,str) or len(note)>300:raise ValueError('Invalid note')
        cleaned.append(dict(frame=frame,tag=tag,angle=angle,note=note))
    return {**result,'marks':cleaned}

room.checked=check_marks
class Downloads(room.ScreenRequest):
    def do_GET(self):
        path=room.unquote(room.urlsplit(self.path).path)
        if self.allowed() and path in self.server.files:
            file=self.server.files[path]
            raw=file.read_bytes()
            self.headers_for(200,'application/octet-stream',len(raw))
            self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+room.urllib.request.pathname2url(file.name))
            self.end_headers()
            if self.command!='HEAD':
                try:self.wfile.write(raw)
                except (BrokenPipeError,ConnectionResetError):pass
            return
        super().do_GET()
room.ScreenRequest=Downloads

class DanceRoom(room.ScreeningRoom):
    def __init__(self,port,record_dir):
        super().__init__(port,record_dir)
        self.files={}
        for c in self.catalog.values():
            clip=(room.LIBRARY/c['alt']).resolve()
            vmd=(room.LIBRARY/c['file']).resolve()
            if not clip.is_relative_to((room.LIBRARY/'审片素材').resolve()) or clip.suffix!='.mp4':raise ValueError('Invalid media')
            if not vmd.is_relative_to((room.LIBRARY/'舞蹈VMD').resolve()) or vmd.suffix!='.vmd':raise ValueError('Invalid file')
            self.media['/'+c['alt']]=clip
            self.files['/'+c['file']]=vmd
        self.files['/原创短舞-13-可编辑.zip']=room.LIBRARY/'原创短舞-13-可编辑.zip'
        self.media['/三支短舞·正面连播.mp4']=room.LIBRARY/'三支短舞·正面连播.mp4'

room.ScreeningRoom=DanceRoom
if __name__=='__main__':room.main()
