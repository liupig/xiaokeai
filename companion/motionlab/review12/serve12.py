"""Serve the independent motion base and read-only reference previews on loopback."""
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('screen12',HERE.parent/'review06/serve.py')
room=importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)
room.LIBRARY=HERE.parents[1]/'artifacts/动作参考底模-12'
room.PORT=18312
room.FORMAT='xiaokeai-basis-12'
room.TAGS=['可用','要调整']

class Downloads(room.ScreenRequest):
    def do_GET(self):
        if self.allowed() and self.path in self.server.downloads:
            file=self.server.downloads[self.path]
            raw=file.read_bytes()
            self.headers_for(200,'application/octet-stream',len(raw))
            self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+room.urllib.request.pathname2url(file.name))
            self.end_headers()
            if self.command!='HEAD': self.wfile.write(raw)
            return
        super().do_GET()

room.ScreenRequest=Downloads

class BasisRoom(room.ScreeningRoom):
    def __init__(self, port, record_dir):
        super().__init__(port,record_dir)
        self.downloads={'/form.glb':room.LIBRARY/'动作人台.glb'}
        for c in self.catalog.values():
            vmd=(room.LIBRARY/c['file']).resolve()
            if not vmd.is_relative_to((room.LIBRARY/'基础动作VMD').resolve()) or vmd.suffix!='.vmd':
                raise ValueError('Invalid motion')
            self.downloads['/base/'+c['key']+'.vmd']=vmd
            idx=c['ref']
            if not isinstance(idx,int) or not 1<=idx<=16: raise ValueError('Invalid reference')
            self.media[f'/ref/{idx}.mp4']=room.LIBRARY.parent/'舞蹈动作取样-11/审片素材'/f'v{idx+100}.mp4'

room.ScreeningRoom=BasisRoom
if __name__=='__main__':room.main()
