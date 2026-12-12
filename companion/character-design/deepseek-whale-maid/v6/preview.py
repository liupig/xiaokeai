from pathlib import Path
import sys,io,math,json
from functools import lru_cache
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from foundation import show,frame,rig,scene
root=Path(bpy.data.filepath).resolve().parent
has_portrait=(root/'portrait.py').is_file()
layers=('base','dressed','source-base','source-dressed') if '发布原脸0' in scene else ('base','dressed')
has_groom='发丝总数' in scene
if has_groom:layers+=('old-base','old-dressed')
zones=('full','head','bust') if has_groom else ('full','head') if has_portrait else ('full',)
has_tailoring='上衣裁片数' in scene
if has_tailoring:
    layers+=('prior-dressed','prior-base')
    zones+=('upper',)
if has_portrait:
    sys.path.insert(0,str(root))
    from portrait import render as portrait_render

angles=(0,42,90,150,180)
def still(mode,angle,zone='full'):
    layer=mode+'-'+zone if has_portrait else mode
    return root/(layer+'-'+str(angle)+'.png')

def real(mode,angle,file,zone='full'):
    if has_portrait:return portrait_render(mode,angle,zone,file,24 if zone=='head' else 16)
    show(mode)
    rig['尾姿']=float(angle not in (90,270));rig.update_tag()
    scene.frame_set(scene.frame_current)
    frame(angle,file,16)

def pixels(mode,angle,zone):
    f=still(mode,angle,zone)
    if f.is_file() and f.stat().st_mtime_ns>=Path(bpy.data.filepath).stat().st_mtime_ns:return f.read_bytes()
    return live_pixels(mode,angle,zone)

@lru_cache(maxsize=32)
def live_pixels(mode,angle,zone):
    f=root.parent/'work/tmp/foundation-live.png'
    real(mode,angle,f,zone)
    return f.read_bytes()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url=urlparse(self.path);params=parse_qs(url.query)
        if url.path in ('/','/interactive'):
            mime='text/html; charset=utf-8';data=(root/'preview.html').read_bytes()
        elif has_tailoring and url.path in ('/upper-front.jpg','/upper-side.jpg'):
            design='上衣设定侧面.jpg' if url.path=='/upper-side.jpg' else '上衣设定正面.jpg'
            mime='image/jpeg';data=(root/design).read_bytes()
        elif has_groom and url.path=='/breeze.webp':
            movie=root/'发丝微风.webp'
            if not movie.is_file():return self.send_error(404)
            mime='image/webp';data=movie.read_bytes()
        elif has_portrait and url.path in ('/design.jpg','/previous.png'):
            previous=url.path=='/previous.png'
            data=(root/('上一版正脸.png' if previous else '设定脸部.jpg')).read_bytes()
            mime='image/png' if previous else 'image/jpeg'
        elif url.path=='/view':
            mode=params.get('layer',['base'])[0]
            try:angle=int(params.get('angle',['0'])[0])%360
            except ValueError:return self.send_error(400)
            zone=params.get('zone',['full'])[0]
            if mode not in layers or zone not in zones:return self.send_error(400)
            mime='image/png';data=pixels(mode,angle,zone)
        else:return self.send_error(404)
        self.send_response(200);self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-cache');self.send_header('Content-Length',str(len(data)));self.end_headers()
        try:self.wfile.write(data)
        except (ConnectionError,TimeoutError):pass

class LocalServer(HTTPServer):
    def get_request(self):
        conn,addr=super().get_request();conn.settimeout(3);return conn,addr

if '--frames' in sys.argv:
    for mode in ('base','dressed'):
        for angle in angles:real(mode,angle,still(mode,angle))
else:
    print('READY',flush=True)
    LocalServer(('127.0.0.1',int(sys.argv[-1])),Handler).serve_forever()
