"""Local-only Blender renderer; the browser receives rendered pixels of the open scene."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse,parse_qs
from functools import lru_cache
import math,sys,bpy
from mathutils import Vector

root=Path(__file__).resolve().parent
ref=Path(sys.argv[sys.argv.index('--')+1])
sc=bpy.context.scene;cam=sc.camera;rig=bpy.data.objects['小可爱 · 原始骨架']
world=sc.world
grey=bpy.data.materials.new('灰模检查');grey.diffuse_color=(.52,.52,.54,1)
grey.use_nodes=True;grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.48,.48,.50,1)
spans={'full':(.918,1.98),'head':(1.674,.43),'body':(1.29,.84),'dress':(1.103,.73),'shoes':(.108,.34)}
scene_path=Path(bpy.data.filepath);scene_stamp=scene_path.stat().st_mtime_ns
review_root=scene_path.parent if (scene_path.parent/'对照').is_dir() else root
outfit_page=scene_path.parent/'outfit.html'
if outfit_page.is_file():spans['atelier']=((975-346)*.0019,430*.0019)
comparison_files={'eyes','face','profile','fringe','hair','chest','sleeve','apron','skirt','shoes','full','side'}
def synchronize():
    global sc,cam,rig,grey,scene_stamp
    current=scene_path.stat().st_mtime_ns
    if current==scene_stamp:return
    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    sc=bpy.context.scene;cam=sc.camera;rig=bpy.data.objects['小可爱 · 原始骨架']
    grey=bpy.data.materials.new('灰模检查');grey.use_nodes=True
    grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.48,.48,.50,1)
    render.cache_clear();scene_stamp=current
@lru_cache(maxsize=40)
def render(angle,zone,clay,tail):
    a=math.radians(angle);level,span=spans[zone]
    if outfit_page.is_file() and not clay:
        saved={('atelier',0,1):'front',('atelier',90,0):'profile',('atelier',180,1):'back',('full',0,1):'full'}.get((zone,angle,tail))
        if saved:
            still=scene_path.parent/(saved+'.png')
            if still.is_file() and still.stat().st_mtime_ns>=scene_stamp:return still.read_bytes()
    y=(.15 if zone=='full' else .0456 if zone=='atelier' else .045)*abs(math.sin(a))
    target=Vector((0,y,level));cam.location=target+Vector((4*math.sin(a),-4*math.cos(a),.14 if zone=='full' and (review_root!=root or outfit_page.is_file()) else 0))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=span;rig['尾姿']=float(tail);rig.update_tag()
    bpy.context.view_layer.material_override=grey if clay else None
    sc.frame_set(sc.frame_current);bpy.context.view_layer.update()
    sc.render.resolution_x=720 if zone=='atelier' else 660;sc.render.resolution_y=720 if zone=='atelier' else 860;sc.render.resolution_percentage=100
    sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=True
    sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    targetfile=root.parent/'work/tmp'/('maid-review-frame-'+scene_path.parent.name+'.png')
    sc.render.filepath=str(targetfile);bpy.ops.render.render(write_still=True)
    return targetfile.read_bytes()

class Handler(BaseHTTPRequestHandler):
    def send(self,typ,data):
        self.send_response(200);self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-cache')
        self.end_headers()
        try:self.wfile.write(data)
        except (ConnectionResetError,BrokenPipeError,ConnectionAbortedError):pass
    def do_GET(self):
        url=urlparse(self.path)
        if outfit_page.is_file() and url.path in ('/','/interactive'):return self.send('text/html; charset=utf-8',outfit_page.read_bytes())
        if url.path=='/':return self.send('text/html; charset=utf-8',(review_root/'review.html').read_bytes())
        if url.path=='/interactive':return self.send('text/html; charset=utf-8',(root/'review.html').read_bytes())
        if url.path in {'/compare/'+k+'.jpg' for k in comparison_files}:
            path=review_root/'对照'/url.path.rsplit('/',1)[1]
            if path.is_file():return self.send('image/jpeg',path.read_bytes())
            return self.send_error(404)
        if url.path=='/ref.png':return self.send('image/png',ref.read_bytes())
        if url.path=='/view':
            synchronize()
            q=parse_qs(url.query)
            try:
                angle=int(q.get('a',['0'])[0])%360;zone=q.get('z',['full'])[0]
                clay=q.get('m',['color'])[0]=='clay';tail=int(q.get('t',['1'])[0])
                if zone not in spans or tail not in (0,1):raise ValueError()
            except (TypeError,ValueError):return self.send_error(400)
            return self.send('image/png',render(angle,zone,clay,tail))
        return self.send_error(404)
port=int(sys.argv[sys.argv.index('--')+2]) if len(sys.argv)>sys.argv.index('--')+2 else 8773
class PreviewHTTPServer(HTTPServer):
    def get_request(self):
        conn,address=super().get_request()
        # Chromium can preconnect and leave that connection idle. Blender must
        # render on its main thread, so bound the wait for the request line.
        conn.settimeout(3)
        return conn,address

server=PreviewHTTPServer(('127.0.0.1',port),Handler)
print('READY http://127.0.0.1:%d/'%port,flush=True)
server.serve_forever()
