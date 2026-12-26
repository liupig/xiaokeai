"""Local-only full performance review. Separate catalog, format and writable directory."""
from pathlib import Path
import importlib.util, mimetypes

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('screen28',HERE.parent/'review06/serve.py')
room=importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)
room.LIBRARY=HERE.parents[1]/'artifacts/日常坐地精修-28'
room.PORT=18328
room.FORMAT='xiaokeai-floor-28'
room.TAGS=['落座','滑脚','脚踝','膝盖','手部','起身','重心','僵硬','穿模','喜欢','其他']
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
        item=dict(frame=frame,tag=tag,angle=angle,note=note)
        focus=point.get('focus','all')
        mode=point.get('mode','film')
        if focus not in ('right','left','all','feet','chest') or mode not in ('rough','library','solo'):
            raise ValueError('Invalid view')
        item.update(focus=focus,mode=mode,paths=point.get('paths') is True,relative=point.get('relative') is True)
        if 'camera' in point:
            values=point['camera']
            if not isinstance(values,list) or len(values)!=6 or not all(type(x) in (float,int) and -60<x<60 for x in values):
                raise ValueError('Invalid orbit')
            item['camera']=values
        cleaned.append(item)
    return {**result,'marks':cleaned}

room.checked=check_marks
class Downloads(room.ScreenRequest):
    def do_GET(self):
        path=room.unquote(room.urlsplit(self.path).path)
        if self.allowed() and path in self.server.statics:
            file=self.server.statics[path]
            mime={'.wasm':'application/wasm','.js':'text/javascript','.pmx':'application/octet-stream'}.get(file.suffix,mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
            raw=file.read_bytes()
            self.headers_for(200,mime,len(raw))
            self.end_headers()
            if self.command!='HEAD':
                try:self.wfile.write(raw)
                except (BrokenPipeError,ConnectionResetError):pass
            return
        if self.allowed() and path in self.server.files:
            file=self.server.files[path]
            self.headers_for(200,'application/octet-stream',file.stat().st_size)
            self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+room.urllib.request.pathname2url(file.name))
            self.end_headers()
            if self.command!='HEAD':
                try:
                    import shutil
                    with file.open('rb') as stream:shutil.copyfileobj(stream,self.wfile,length=1024*256)
                except (BrokenPipeError,ConnectionResetError):pass
            return
        super().do_GET()
room.ScreenRequest=Downloads

class FloorRoom(room.ScreeningRoom):
    def load(self):
        doc=super().load()
        if doc.get('current') not in self.catalog:doc['current']='124'
        return doc

    def __init__(self,port,record_dir):
        self.catalog = {c['key']: c for c in room.json.loads((room.LIBRARY/'审片素材/片单.json').read_bytes())}
        self.media = {}
        self.record = record_dir/'动作审核.json'
        self.lock = room.threading.Lock()
        self.health = {'service':room.FORMAT}
        room.ThreadingHTTPServer.__init__(self,(room.HOST,port),Downloads)
        self.address=f'http://{room.HOST}:{self.server_port}'
        self.files={}
        self.statics={}
        self.statics['/assets/motions/idle-breathing.xkmotion']=HERE.parents[1]/'assets/motions/idle-breathing.xkmotion'
        for c in self.catalog.values():
            vmd=(room.LIBRARY/c['file']).resolve()
            if not vmd.is_relative_to((room.LIBRARY/'动作VMD').resolve()) or vmd.suffix!='.vmd':raise ValueError('Invalid file')
            self.files['/'+c['file']]=vmd
            self.statics[f"/motions/{c['key']}.vmd"]=vmd
        for c in self.catalog.values():
            for prefix in ('old','review'):
                if prefix=='old' and c['reply']:continue
                folder=(room.LIBRARY/'审片素材'/'对照').resolve()
                path=(folder/(prefix+c['key']+'.vmd')).resolve()
                if not path.is_relative_to(folder) or not path.is_file():raise ValueError('Missing baseline')
                self.statics[f"/motions/{prefix}{c['key']}.vmd"]=path
        for track in (room.LIBRARY/'审片素材/轨迹').glob('*.bin'):
            self.statics['/tracks/'+track.name]=track
        self.files['/bundle.zip']=room.LIBRARY/'日常坐地精修-28.zip'
        dist=HERE.parent/'out/v16/viewer'
        for asset in dist.rglob('*.js'):
            self.statics['/'+asset.relative_to(dist).as_posix()]=asset
        model=HERE.parents[1]/'assets/models/深蓝鲸女仆·灵动呆毛-PMX'
        for asset in model.rglob('*'):
            if asset.resolve().is_relative_to(model.resolve()) and asset.suffix in {'.json','.png','.bin','.pmx'}:
                self.statics['/assets/models/'+asset.relative_to(model.parent).as_posix()]=asset
        for name in ['ammo.wasm.js','ammo.wasm.wasm']:
            self.statics['/libs/'+name]=HERE.parents[1]/'frontend/public/libs'/name


room.ScreeningRoom=FloorRoom
if __name__=='__main__':room.main()
